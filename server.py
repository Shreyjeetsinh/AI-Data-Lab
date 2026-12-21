"""Private, single-node deployment. Only the sample profile accepts anonymous loopback requests."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
import base64
import binascii
from collections import defaultdict,deque
import csv
import json
from pathlib import Path
from urllib.parse import urlparse
import re
import secrets
import subprocess
import sys
import time
import threading
import logging

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse,JSONResponse,PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from catalog import handlers,tools

ROOT=Path(__file__).resolve().parent
private=os.getenv("PROFILE","local")=="private"
users=json.loads(os.getenv("ACCOUNTS_JSON","{}"))
if os.getenv("PROFILE","local") not in {"private","local"}:
    raise RuntimeError("Choose local or private profile.")
if private and (not users or not os.getenv('PUBLIC_ORIGIN','').startswith('https://') or
                any(len(v['password'])<20 or not re.fullmatch(r'[A-Za-z0-9_-]{1,60}',v['customer']) for v in users.values())):
    raise RuntimeError("Private mode needs an HTTPS origin and credentials for each customer.")
if not private and (os.getenv('ORDERS_URL') or os.getenv('CHAT_KEY')):
    raise RuntimeError("External services require private mode.")
if private:
    origin_config=urlparse(os.environ['PUBLIC_ORIGIN'])
    if not origin_config.hostname or origin_config.path or origin_config.username or origin_config.query or origin_config.fragment:
        raise RuntimeError("PUBLIC_ORIGIN needs a bare HTTPS origin with no trailing slash.")
    if bool(os.getenv('ORDERS_KEY')) != bool(os.getenv('ORDERS_URL')):
        raise RuntimeError("Set both order credentials or neither.")
    if bool(os.getenv('CHAT_KEY')) != bool(os.getenv('CHAT_MODEL')):
        raise RuntimeError("Set both chat credentials or neither.")
    if os.getenv('CHAT_KEY') and not 1<=int(os.getenv('CHAT_CALLS_PER_DAY','0'))<=100000:
        raise RuntimeError("Configure a positive daily request ceiling.")
    for field in ('ORDERS_URL','CHAT_URL'):
        if os.getenv(field):
            endpoint=urlparse(os.environ[field])
            if endpoint.scheme!='https' or not endpoint.hostname or endpoint.username or endpoint.query or endpoint.fragment:
                raise RuntimeError("Provider endpoints must be HTTPS URLs without credentials, queries or fragments.")
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
app.mount('/static',StaticFiles(directory=ROOT/'web'),name='static')
limits=defaultdict(deque)
slots=threading.BoundedSemaphore(4)
log=logging.getLogger('uvicorn.error')


def allow(key,n):
    now=time.monotonic()
    q=limits[key]
    while q and q[0]<now-60:
        q.popleft()
    if len(q)>=n:
        return False
    q.append(now)
    return True


def error(message,code=422):
    return JSONResponse({'error':message},status_code=code)


def auth(header):
    try:
        scheme,b64=header.split(' ',1)
        if scheme.lower()!='basic':
            return None
        name,pw=base64.b64decode(b64,validate=True).decode().split(':',1)
        user=users.get(name)
        if secrets.compare_digest((user or {}).get('password','x'*32).encode(),pw.encode()) and user:
            return name
    except (ValueError,UnicodeError,binascii.Error):
        pass
    return None


@app.middleware("http")
async def guard(request:Request,call_next):
    if request.url.path=='/healthz':
        return JSONResponse({'ok':True})
    if private:
        if not allow("all",600):
            return error("Please wait a minute.",429)
        name=auth(request.headers.get('authorization',''))
        if not name:
            return PlainTextResponse("Sign in",401,headers={'WWW-Authenticate':'Basic realm="Private lab"'})
        request.state.customer=users[name]['customer']
        origin=os.environ['PUBLIC_ORIGIN']
    else:
        if request.client.host not in ('127.0.0.1','::1','testclient') or request.url.hostname not in ('127.0.0.1','localhost','::1','testserver'):
            return error("Local mode only.",403)
        name='local'
        origin=str(request.base_url).rstrip('/')
        request.state.customer='sample-1'
    if request.method=='POST':
        if request.headers.get('origin',origin)!=origin or request.headers.get('x-lab')!='1':
            return error("Request origin rejected.",403)
        if not allow("user:"+name,100):
            return error("Too many requests. Wait one minute.",429)
        try:
            size=int(request.headers.get('content-length','-1'))
        except ValueError:
            size=-1
        if not 0<=size<=2000000:
            return error("Limit requests to 2 MB.",413)
    response=await call_next(request)
    response.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
        'Content-Security-Policy':"default-src 'self'; media-src 'self' blob:; img-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'",
        'Referrer-Policy':'no-referrer','Permissions-Policy':'camera=(), microphone=(), geolocation=()',
        'X-Robots-Tag':'noindex, nofollow'})
    return response


@app.get("/")
def home():
    return FileResponse(ROOT/'web/index.html')


@app.get("/api/tools")
def definitions():
    specs=[dict(v) for v in tools.values()]
    if os.getenv("ORDERS_URL"):
        specs[3]['fields']=[("order","Order number","text",""),("message","Message","area","")]
    return dict(tools=specs,chat=bool(os.getenv("CHAT_KEY") and os.getenv("CHAT_MODEL")),
                orders=bool(os.getenv("ORDERS_URL")),private=private)


def process(key,raw,customer):
    if key=='pdf':
        if not raw.startswith(b'%PDF-'):
            return error("Choose a PDF document.")
        p=subprocess.run([sys.executable,str(ROOT/'extract.py')],input=raw,
            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=7)
        if p.returncode:
            return error("Use a readable, unencrypted PDF of up to 50 pages and 120,000 characters. Scans need OCR.")
        return {"text":p.stdout.decode()}
    if key not in handlers:
        return error("Unknown project.",404)
    try:
        d=json.loads(raw)
        if not isinstance(d,dict) or not isinstance(d.get('model',False),bool):
            return error("Send an input object.")
        for field,_,typ,_ in tools[key]['fields']:
            if typ!='video' and (field not in d or (typ!='number' and not isinstance(d[field],str))):
                return error("Check field "+field)
        d['_customer']=customer
        result=handlers[key](d)
        return JSONResponse(result)
    except httpx.HTTPError:
        return error("Connected service unavailable. Check the current order status before retrying a return.",502)
    except (ValueError,csv.Error,TypeError,KeyError,IndexError,OverflowError) as exc:
        msg=str(exc) if type(exc) is ValueError and len(str(exc))<160 else "Check input format and field limits."
        return error(msg)


@app.post("/api/{key}")
async def run(key:str,request:Request):
    if not slots.acquire(blocking=False):
        return error("All workers are busy. Try again shortly.",429)
    try:
        raw=await request.body()
        if len(raw)>2000000:
            return error("Input too large.",413)
        return await run_in_threadpool(process,key,raw,request.state.customer)
    except subprocess.TimeoutExpired:
        return error("Document processing timed out.",408)
    except Exception as exc:
        log.error("Processing failed (%s)",type(exc).__name__)
        return error("Unable to process input. Check the connection and retry.",500)
    finally:
        slots.release()


@app.exception_handler(404)
async def missing(request,exc):
    return PlainTextResponse('Page not found. Open / to return to the project list.',404)

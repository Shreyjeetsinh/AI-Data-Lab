"""Model-assisted, server-authorized order lookup and return requests."""
import os
import re
import secrets
import hashlib
import time
import httpx
from . import provider
from .common import require, report

SAMPLE = {"A1042":("sample-1","Field notebook","Delivered",True),
          "A1043":("sample-1","Canvas folio","In transit",False),
          "A2011":("sample-2","Pencil case","Delivered",True)}


def remote(customer,order,submit=False):
    base = os.environ['ORDERS_URL'].rstrip('/')
    token = os.getenv('ORDERS_KEY')
    require(base.startswith('https://') and token,"Order service is not configured.")
    url = f"{base}/customers/{customer}/orders/{order}"
    headers = {"Authorization":"Bearer "+token}
    if submit:
        headers['Idempotency-Key']=hashlib.sha256((customer+':'+order).encode()).hexdigest()
        res = httpx.post(url+'/returns',json={},headers=headers,timeout=10)
    else:
        res = httpx.get(url,headers=headers,timeout=10)
    if res.status_code in (403,404):
        raise ValueError("Order unavailable for this customer.")
    res.raise_for_status()
    data = res.json()
    require(data['customer_id']==customer and data['order_id']==order,"Order verification failed.")
    if submit:
        require(data.get("return_id"),"No return reference received. Check the order before retrying.")
    return data


def lookup(customer,order,live):
    if live:
        return remote(customer,order)
    row = SAMPLE.get(order)
    require(row and row[0]==customer,"Order unavailable for this customer.")
    with provider.database() as db:
        db.execute("CREATE TABLE IF NOT EXISTS returns(customer TEXT,ref TEXT,receipt TEXT,PRIMARY KEY(customer,ref))")
        prev=db.execute("SELECT receipt FROM returns WHERE customer=? AND ref=?",(customer,order)).fetchone()
    return dict(product=row[1],status=row[2],eligible=row[3],return_id=prev[0] if prev else None)


def intent(message,model):
    if re.search(r'human|agent|complaint|angry|manager|escalate',message,re.I):
        return 'handoff'
    if model:
        tag = provider.ask("Classify the message. Return exactly one word: status, return, handoff or help.",message).lower()
        return tag if tag in ('status','return','handoff','help') else 'help'
    if re.search(r'return|refund|send back',message,re.I):
        return 'return'
    return 'status' if re.search(r'where|track|status|order|deliv|ship',message,re.I) else 'help'


def run(d):
    customer,order = d['_customer'],d['order'].strip().upper()
    live = bool(os.getenv("ORDERS_URL"))
    require(re.fullmatch(r'[a-zA-Z0-9_-]{1,60}',customer),"No customer linked to this login.")
    require(re.fullmatch(r'[A-Z0-9_-]{1,40}',order),"Enter an order number.")
    require(1<=len(d['message'].strip())<=450,"Enter a short support question.")
    confirm = d.get('confirm')
    action = "return" if confirm else intent(d['message'],d.get('model'))
    mode = "Connected" if live else "Sample store"
    if action=='handoff':
        return report("Human review requested","No ticket was sent. Share this summary with your support team.",{"Store":mode},
                      body=f"Order {order}\n"+d['message'])
    if action=='help':
        return report("How can I help?","Ask where your order is or request a return. A return needs a second confirmation.",{"Store":mode})
    record = lookup(customer,order,live)
    meta = {"Order":order,"Status":record["status"],"Store":mode}
    if record.get("return_id"):
        return report("Return already requested","The existing reference is shown below.",meta,body=str(record["return_id"]))
    if action=='status':
        return report(record["product"],"You can request a return for eligible delivered items.",meta)
    require(record.get("eligible") is True,"This order is not eligible for a return.")
    with provider.database() as db:
        db.execute("CREATE TABLE IF NOT EXISTS confirmations(id TEXT PRIMARY KEY,customer TEXT,ref TEXT,expires INTEGER,mode TEXT)")
        db.execute("DELETE FROM confirmations WHERE expires<=?",(time.time(),))
        if not confirm:
            code=secrets.token_urlsafe(24)
            db.execute("INSERT INTO confirmations VALUES (?,?,?,?,?)",(code,customer,order,time.time()+300,mode))
            return report("Confirm return of "+record["product"],"This submits a return request. No refund is issued here. Confirmation expires in five minutes.",meta,confirm=code)
        row=db.execute("DELETE FROM confirmations WHERE id=? AND customer=? AND ref=? AND mode=?",(confirm,customer,order,mode))
        require(row.rowcount==1,"Confirmation expired or invalid. Request the return again.")
        if not live:
            db.execute("INSERT OR IGNORE INTO returns VALUES (?,?,?)",(customer,order,'RET-'+secrets.token_hex(5).upper()))
    result = remote(customer,order,True) if live else lookup(customer,order,False)
    return report("Return requested","Save this reference for follow-up.",meta,body=str(result['return_id']))

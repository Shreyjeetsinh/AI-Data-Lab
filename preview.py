"""Render a portable, read-only review artifact from fresh local sample runs."""
import os
import tempfile
import json
from pathlib import Path
from base64 import b64encode

def build(destination):
    if os.getenv('ORDERS_URL') or os.getenv('CHAT_KEY') or os.getenv("PROFILE","local")!='local':
        raise SystemExit("Build previews in a clean local environment.")
    import server
    from catalog import tools,defaults
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['STATE_DB']=tmp+'/preview.sqlite3'
        data={'tools':[{k:v for k,v in t.items() if k!='fields'} for t in tools.values()],'results':{}}
        for key in tools:
            result=server.process(key,json.dumps(defaults(key)).encode(),'sample-1')
            if result.status_code!=200:
                raise ValueError(key)
            data['results'][key]=json.loads(result.body)
    root=Path(__file__).parent/'web'
    icon='data:image/svg+xml;base64,'+b64encode((root/'mark.svg').read_bytes()).decode()
    html=(root/'index.html').read_text().replace('/static/mark.svg',icon)
    html=html.replace('<link rel="stylesheet" href="/static/style.css">','<style>'+(root/'style.css').read_text()+'</style>')
    html=html.replace('<script defer src="/static/app.js"></script>','')
    data_js=json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')
    html=html.replace('</body>','<script>window.snapshot='+data_js+';</script><script>'+(root/'app.js').read_text()+'</script></body>')
    Path(destination).write_text(html)

if __name__=='__main__':
    import sys
    build(sys.argv[1])

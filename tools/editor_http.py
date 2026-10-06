#!/usr/bin/env python3
"""Small localhost-only client for the open Defold editor's advertised HTTP API."""
import argparse,json,urllib.request,urllib.error
from pathlib import Path

def request(base,path,method='GET',timeout=30):
    # Refuse redirects: compile/run must stay on the discovered loopback editor.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None
    req=urllib.request.Request(base+path,method=method,data=b'' if method=='POST' else None)
    try:
        with urllib.request.build_opener(NoRedirect).open(req,timeout=timeout) as r:
            status=r.status; payload=r.read(1024*1024+1)
    except urllib.error.HTTPError as e:
        status=e.code;payload=e.read(1024*1024+1)
    if len(payload)>1024*1024: raise RuntimeError('Editor response exceeds 1 MiB')
    try: result=json.loads(payload)
    except (ValueError,UnicodeError): raise RuntimeError('Editor returned non-JSON HTTP '+str(status))
    if status!=200: raise RuntimeError('Editor HTTP '+str(status)+': '+json.dumps(result)[:3000])
    return result

def execute(root,command,timeout=120):
    port_file=Path(root)/'.internal/editor.port'
    if not port_file.exists(): raise RuntimeError('No open editor found (.internal/editor.port absent). Use ./tools/defold build/run for Bob instead.')
    port=int(port_file.read_text().strip())
    if not 1<=port<=65535: raise RuntimeError('Invalid editor port')
    base='http://127.0.0.1:'+str(port)
    schema=request(base,'/openapi.json',timeout=min(timeout,15))
    paths=schema.get('paths',{})
    if command=='inspect': return {'editor':base,'commands':[p for p in paths if p.startswith('/command/')]}
    path='/command/'+command
    if 'post' not in paths.get(path,{}): raise RuntimeError('The running editor does not advertise POST '+path+'; inspect its /openapi.json before proceeding.')
    result=request(base,path,'POST',timeout)
    if result.get('success') is not True: raise RuntimeError('Editor command did not report success: '+json.dumps(result)[:3000])
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['inspect','compile','run']);p.add_argument('--project',default='.');p.add_argument('--timeout',type=float,default=120);a=p.parse_args()
    if not 1<=a.timeout<=600: p.error('timeout must be 1..600')
    try: print(json.dumps(execute(a.project,a.command,a.timeout),indent=2));return 0
    except (OSError,ValueError,RuntimeError) as e: print('EDITOR API: '+str(e));return 1
if __name__=='__main__':raise SystemExit(main())

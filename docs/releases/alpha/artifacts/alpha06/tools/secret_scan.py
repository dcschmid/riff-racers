import re,sys,os,json,zipfile
pats={
 'home path':rb'/home/[A-Za-z0-9_.-]+','users path':rb'/Users/[A-Za-z0-9_.-]+','windows user path':rb'[A-Za-z]:\\Users\\[A-Za-z0-9_. -]+',
 'owner name':rb'danielschmid|dcschmid|Daniel Schmid','email':rb'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',
 'github token':rb'gh[pousr]_[A-Za-z0-9]{20,}','aws key':rb'AKIA[0-9A-Z]{16}','private key':rb'-----BEGIN [A-Z ]*PRIVATE KEY-----',
 'generic secret':rb'(?i)(api[_-]?key|secret|passwd|password|auth[_-]?token|bearer)\s*[=:]\s*["\']?[A-Za-z0-9/+_-]{12,}',
 'butler/itch key':rb'(?i)(BUTLER_API_KEY|itch\.io/api|butler login)',
 'claude/llm':rb'(?i)(sk-ant-|anthropic_api|openai_api)',
}
root=sys.argv[1]; out={}
skip_engine=('.x86_64','.exe','.so','.dll')
for dp,dn,fn in os.walk(root):
    for f in fn:
        p=os.path.join(dp,f); rel=os.path.relpath(p,root); data=open(p,'rb').read()
        for name,pat in pats.items():
            hits=set(m.group(0)[:80] for m in re.finditer(pat,data))
            if hits: out.setdefault(rel,{})[name]=sorted(h.decode('latin1') for h in hits)[:6]
print(json.dumps(out,indent=1)[:6000]); print('files with hits:',len(out))

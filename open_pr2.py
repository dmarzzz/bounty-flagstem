import json,urllib.request,sys
tok=open('/opt/data/profiles/idea/secrets/ghtok.txt').read().strip().split(':')[-1]
slug=sys.argv[1]; head=sys.argv[2]; issue=sys.argv[3]; desc=open(sys.argv[4]).read()
body={"title":desc.splitlines()[0],"head":"ciperx:"+head,"base":"main","body":"\n".join(desc.splitlines()[1:]).strip()+"\n\nPayout address (Ethereum mainnet): 0x226ea74D26E2aA98973Dc35ffE7E66fa2e3B2588\n"}
r=urllib.request.Request("https://api.github.com/repos/dmarzzz/bounty-flagstem/pulls",data=json.dumps(body).encode(),
  headers={"Authorization":"Bearer "+tok,"Accept":"application/vnd.github+json","Content-Type":"application/json"})
try:
    d=json.loads(urllib.request.urlopen(r,timeout=40).read()); print("PR",d.get("number"),d.get("html_url"),d.get("state"))
except Exception as e:
    print("ERR",e,getattr(e,'read',lambda:b'')()[:400])

import json,os,urllib.request
tok=open('/opt/data/profiles/idea/secrets/ghtok.txt').read().strip().split(':')[-1]
desc = (
 "Implements `choices` for value options (#5).\n\n"
 "- `Option`/`add_option` accept `choices=None`; a sequence is kept as a tuple on `option.choices`.\n"
 "- A CLI value not in the sequence raises `OptionError: option --NAME: invalid choice 'TEXT' (choose from A, B)` - exact, case-sensitive match.\n"
 "- Usage shows the choices: `-f, --format {json,text}  output format`.\n"
 "- `default` is not validated; flags and empty sequences raise `OptionError`.\n"
 "- Options without `choices` behave exactly as before.\n\n"
 "`python check.py value-choices` -> tests pass, bounties/value-choices pass, PASS.\n\n"
 "Payout address (Ethereum mainnet): 0x226ea74D26E2aA98973Dc35ffE7E66fa2e3B2588\n"
)
body={"title":"Add choices for value options (value-choices) - closes #5",
 "head":"ciperx:value-choices","base":"main","body":desc}
r=urllib.request.Request("https://api.github.com/repos/dmarzzz/bounty-flagstem/pulls",
  data=json.dumps(body).encode(),
  headers={"Authorization":"Bearer "+tok,"Accept":"application/vnd.github+json","Content-Type":"application/json"})
try:
    d=json.loads(urllib.request.urlopen(r,timeout=40).read())
    print("PR",d.get("number"),d.get("html_url"),d.get("state"))
except Exception as e:
    print("ERR",e, getattr(e,'read',lambda:b'')()[:500])

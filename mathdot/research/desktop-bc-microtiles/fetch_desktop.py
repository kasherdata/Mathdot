"""Retrieve only public CC0 material files and pinned licensed CPU codec source.
Source downloads are verified before use; no automatically downloaded binary execution.
For ASTC reference, use official pinned Arm release binary after verifying archive hash.
"""
import json,hashlib,urllib.request,zipfile,io,os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
def fetch(url):
 with urllib.request.urlopen(url,timeout=90) as r:return r.read()
def write(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
m=json.loads((here/'public_sources.json').read_text())
assets=sys.argv[1:] or ['wood_floor','fabric_leather_01','rock_04']
for a in assets:
 maps=m['polyhaven'][a];meta={}
 for role,z in maps.items():
  p=here/(a+'-'+role+'.png');b=p.read_bytes() if p.exists() else fetch(z['url'])
  assert hashlib.sha256(b).hexdigest()==z['sha256'] and hashlib.md5(b).hexdigest()==z['md5'] and len(b)==z['size']
  write(p,b);meta[role]={'1k':{'png':z}}
 write(here/(a+'.json'),json.dumps(meta).encode())
C=json.loads((here/'bc7-source.json').read_text())
for n,z in C['files'].items():
 p=here/'vendor-bc7'/n;b=p.read_bytes() if p.exists() else fetch(z['url'])
 assert hashlib.sha1(('blob '+str(len(b))+'\x00').encode()+b).hexdigest()==z['sha']
 write(p,b)
# Optional actual ASTC reference: operator supplies verified release binary in bin/.
# Do not fetch/launch executable automatically. Prior ASTC controls available in pinned receipts.
print('verified public material files and licensed BC7 sources')

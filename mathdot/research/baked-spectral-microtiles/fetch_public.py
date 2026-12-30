"""Fetch public CC0 PNG source fixtures and verify pinned hashes. Does not fetch/execute binaries."""
import json,hashlib,urllib.request
from pathlib import Path
here=Path(__file__).resolve().parent
manifest=json.loads((here/'public_sources.json').read_text())
def download(url):
 with urllib.request.urlopen(url,timeout=60) as r:return r.read()
for asset,maps in manifest['polyhaven'].items():
 meta={}
 for role,item in maps.items():
  p=here/(asset+'-'+role+'.png');b=p.read_bytes() if p.exists() else download(item['url'])
  assert hashlib.sha256(b).hexdigest()==item['sha256']
  assert hashlib.md5(b).hexdigest()==item['md5'] and len(b)==item['size']
  p.write_bytes(b);meta[role]={'1k':{'png':item}}
 (here/(asset+'.json')).write_text(json.dumps(meta))
for name,sha in manifest['toycar']['files'].items():
 p=here/name;b=p.read_bytes() if p.exists() else download(manifest['toycar']['base']+name)
 assert hashlib.sha1(('blob '+str(len(b))+'\x00').encode()+b).hexdigest()==sha
 p.write_bytes(b)

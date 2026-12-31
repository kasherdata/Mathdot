from pathlib import Path
import json,urllib.request,hashlib
root=Path(__file__).parent;out=root/'public';out.mkdir(exist_ok=True)
for name,m in json.loads((root/'sources.json').read_text()).items():
 p=out/(name+'.png')
 if not p.exists():
  q=urllib.request.Request(m['url'],headers={'User-Agent':'Mathdot-public-CC0-normal-fixture'});p.write_bytes(urllib.request.urlopen(q,timeout=60).read())
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==m['sha256'];assert hashlib.md5(b).hexdigest()==m['md5']
 print(name,len(b))

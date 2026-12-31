from pathlib import Path
import urllib.request,json,hashlib
from PIL import Image
ROOT=Path(__file__).parent
assets=['rock_04','wood_floor','brick_wall_001','leather_red_02']
records={}
for a in assets:
 req=urllib.request.Request('https://api.polyhaven.com/files/'+a,headers={'User-Agent':'Mathdot-public-CC0-normal-research'})
 try:
  d=json.load(urllib.request.urlopen(req,timeout=30))
  key=next(k for k in d if 'normal' in k.lower() and ('gl' in k.lower() or 'opengl' in k.lower()))
  f=d[key]['1k']; f=f.get('png',f.get('jpg'))
  p=ROOT/(a+'.png'); q=urllib.request.Request(f['url'],headers={'User-Agent':'Mathdot-public-CC0-normal-research'})
  if not p.exists(): p.write_bytes(urllib.request.urlopen(q,timeout=60).read())
  b=p.read_bytes(); assert hashlib.md5(b).hexdigest()==f['md5']
  records[a]={'url':f['url'],'sha256':hashlib.sha256(b).hexdigest(),'md5':f['md5'],'map':key,'shape':Image.open(p).size,'license':'CC0 https://polyhaven.com/license'}
 except Exception as e: records[a]={'error':str(e)}
(ROOT/'sources.json').write_text(json.dumps(records,indent=2))
print(json.dumps(records,indent=2))

"""Small public CC0 displacement witness, no bulk crawling. Source manifest records API MD5 and SHA256."""
import urllib.request,json,hashlib,sys
from pathlib import Path
from PIL import Image
import numpy as np
P=Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
out={}
for asset in ['wood_floor','rock_04','fabric_leather_01']:
 try:
  req=urllib.request.Request('https://api.polyhaven.com/files/'+asset,headers={'User-Agent':'Mathdot displacement codec research'})
  meta=json.load(urllib.request.urlopen(req,timeout=35))
  keys=[k for k in meta if 'disp' in k.lower() or 'height' in k.lower()]
  if not keys:out[asset]={'refused':'no displacement map','keys':list(meta)};continue
  key=keys[0];f=meta[key]['1k']['png'];url=f['url']
  b=urllib.request.urlopen(url,timeout=60).read();assert hashlib.md5(b).hexdigest()==f['md5']
  path=P/(asset+'-height.png');path.write_bytes(b);a=np.asarray(Image.open(path))
  out[asset]={'api_key':key,'url':url,'md5':f['md5'],'sha256':hashlib.sha256(b).hexdigest(),'size':len(b),'shape':list(a.shape),'dtype':str(a.dtype),'min':int(a.min()),'max':int(a.max()),'unique':int(np.unique(a).size)}
 except Exception as e:out[asset]={'refused':str(e)}
 print(asset,out[asset],flush=True)
 (P/'public-sources.json').write_text(json.dumps(out,indent=2))

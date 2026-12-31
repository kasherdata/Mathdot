from pathlib import Path
import urllib.request,json,hashlib
from PIL import Image
ROOT=Path(__file__).parent
# Official public CC0 Poly Haven API. 2k source, choose PNG (lossless source encoding) when available.
ASSETS=['rock_04','wood_floor','white_plaster_rough_01']
def request(u):return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mathdot-public-CC0-exemplar-material-research'}),timeout=90).read()
def discover():
 out={}
 for a in ASSETS:
  d=json.loads(request('https://api.polyhaven.com/files/'+a));out[a]={}
  for k in ['Diffuse','nor_gl','Rough']:
   f=d[k]['2k'];key='png' if 'png' in f else 'jpg';v=f[key]
   out[a][k]={'url':v['url'],'md5':v['md5'],'size':v['size'],'format':key,'license':'CC0 https://polyhaven.com/license','asset':'https://polyhaven.com/a/'+a}
  print(a,[(k,v['size']) for k,v in out[a].items()],flush=True)
 (ROOT/'sources.json').write_text(json.dumps(out,indent=2))
 return out
def fetch(a,m):
 p=ROOT/'public'/a;p.mkdir(parents=True,exist_ok=True)
 for k,v in m.items():
  f=p/(k+'.'+v['format'])
  if not f.exists():f.write_bytes(request(v['url']))
  b=f.read_bytes();assert hashlib.md5(b).hexdigest()==v['md5'];sha=hashlib.sha256(b).hexdigest()
  assert 'sha256' not in v or v['sha256']==sha;v['sha256']=sha;v['shape']=Image.open(f).size;print(a,k,v['shape'],len(b),flush=True)
 return m
if __name__=='__main__':
 import sys
 p=ROOT/'sources.json';d=json.loads(p.read_text()) if p.exists() else discover()
 if '--discover' not in sys.argv:
  for a,m in d.items():
   if len(sys.argv)==1 or a in sys.argv:
    d[a]=fetch(a,m);p.write_text(json.dumps(d,indent=2))

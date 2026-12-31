from pathlib import Path
import urllib.request,hashlib,json
from PIL import Image
root=Path(__file__).parent
def get(p,u):
 p.parent.mkdir(exist_ok=True)
 if not p.exists():p.write_bytes(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mathdot-public-CC0-BC7-research'}),timeout=90).read())
 return p.read_bytes()
for a,m in json.loads((root/'public-sources.json').read_text()).items():
 p=root/'public'/(a+'.png');b=get(p,m['url']);assert hashlib.md5(b).hexdigest()==m['md5'];assert hashlib.sha256(b).hexdigest()==m['sha256']
 print(a,len(b),Image.open(p).size)
for a,m in json.loads((root/'bc7-source.json').read_text())['files'].items():
 b=get(root/'thirdparty'/a,m['url']);assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==m['sha'];print(a,len(b))

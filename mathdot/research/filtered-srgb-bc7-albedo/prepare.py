from pathlib import Path
import numpy as np,json,hashlib
from PIL import Image
root=Path(__file__).parent
def lin(x):
 x=np.asarray(x,float)/255.;return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def srgb(x):
 x=np.clip(x,0,1);return np.rint(np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)*255).astype(np.uint8)
def chain(a):
 while True:
  yield a
  if len(a)==1:return
  n=len(a)//2;a=srgb(lin(a).reshape(n,2,n,2,3).mean((1,3)))
def rgba(x):return np.concatenate((x,np.full(x.shape[:2]+(1,),255,np.uint8)),axis=-1)
def write(name,a,meta,records):
 p=root/'assets'/name;p.mkdir(parents=True,exist_ok=True)
 b=b''.join(rgba(x).tobytes() for x in chain(a));(p/'source.rgba').write_bytes(b)
 records[name]={'n':len(a),'source_sha256':hashlib.sha256(b).hexdigest(),'source_bytes':len(b),'metadata':meta}
if __name__=="__main__":
 records={}
 for name,m in json.loads((root/'public-sources.json').read_text()).items():
  p=root/'public'/(name+'.png');assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256'];a=np.asarray(Image.open(p).convert('RGB'))
  for tag,(off,n) in {'development':(256,32),'heldout':(768,64)}.items():
   write(name+'-'+tag,a[off:off+n,off:off+n].copy(),{'cc0':m,'crop':[off,off,n,n],'group':tag},records)
 # Controls: high-contrast dark/bright fine chromatic edges and flat dark values, integer 8-bit sRGB.
 y,x=np.mgrid[:32,:32];a=np.zeros((32,32,3),np.uint8);a[:]=np.array([12,20,32]);a[(x+y//3)%8<3]=[235,170,36];a[(2*x-y)%11<2]=[20,65,200]
 write('control-edge',a,{'group':'control','kind':'original high contrast line controls'},records)
 a=np.stack((5+(x*3+y)%38,6+(x+y*2)%26,4+(x*2+y*3)%22),-1).astype(np.uint8)
 write('control-dark',a,{'group':'control','kind':'original dark ramps'},records)
 (root/'manifest.json').write_text(json.dumps(records,indent=2))

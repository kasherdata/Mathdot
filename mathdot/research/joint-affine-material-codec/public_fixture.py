import numpy as np,json,hashlib
from pathlib import Path
from witness import *
from PIL import Image
here=Path(__file__).resolve().parent
files={'ToyCar_basecolor.png':'5b19eb959b4746127593eafd004ec915fd934f44','ToyCar_normal.png':'1e55f7bb6face3bfa07c9a50f6fdcec14277a317','ToyCar_occlusion_roughness_metallic.png':'446e68ee60e4993a5a09816a93db9bba19117a78'}
for p,sha in files.items():
 d=(here/p).read_bytes();assert hashlib.sha1(('blob '+str(len(d))+'\x00').encode()+d).hexdigest()==sha
def lin(v):return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
def srgb(v):return np.where(v<=.0031308,12.92*v,1.055*v**(1/2.4)-.055)
c=np.asarray(Image.open(here/'ToyCar_basecolor.png').convert('RGBA')).astype(float)/255
n=np.asarray(Image.open(here/'ToyCar_normal.png').convert('RGB')).astype(float)/255
r=np.asarray(Image.open(here/'ToyCar_occlusion_roughness_metallic.png').convert('RGB')).astype(float)/255
assert c.shape[:2]==n.shape[:2]==r.shape[:2]
a=np.concatenate((lin(c[:,:,:3]),n[:,:,:2],r[:,:,1:2],c[:,:,3:4]),-1)
def mip_linear(a):
 h,w,c=a.shape
 # no intermediate 8-bit linear rounding; preserve reference sRGB-decoded data
 return a.reshape(h//2,2,w//2,2,c).mean((1,3))
def bc_srgb(a):
 s=a.copy();s[:,:,:3]=srgb(s[:,:,:3]);q,b=bc(s);q[:,:,:3]=lin(q[:,:,:3]);return q,b
def run():
 out={}
 names=['crop-0-0','crop-256-256','crop-512-512','crop-768-768','full-downsample-128']
 fixtures=[a[o:o+128,o:o+128] for o in [0,256,512,768]]
 low=a
 while len(low)>128:low=mip_linear(low)
 fixtures.append(low)
 for name,A in zip(names,fixtures):
  M=[A]
  while len(M[-1])>1:M.append(mip_linear(M[-1]))
  uv=rng.random((4096,2));lod=rng.uniform(0,4,4096);target=trilinear(M,uv,lod)
  methods={'bc-full':[bc_srgb(x) for x in M],'bc-half':[bc_srgb(x) for x in M[1:]],'rank1-16-4':[codec(x,16,1,4) for x in M],'rank2-8-4':[codec(x,8,2,4) for x in M]}
  res={}
  for key,items in methods.items():
   C=[x[0] for x in items];sh=1 if key=='bc-half' else 0
   p=C[0] if not sh else sample(C[0],((np.indices((128,128))[[1,0]].transpose(1,2,0)+.5)/128).reshape(-1,2)).reshape(128,128,7)
   res[key]={'bytes':sum(x[1] for x in items)+(128 if key.startswith('rank') else 0),'point':stats(A,p),'trilinear':stats(target,trilinear(C,uv,np.maximum(lod-sh,0)))}
  out[name]=res;print(name,[(k,v['bytes'],round(v['point']['shaded_rmse'],5),round(v['point']['normal_mean_deg'],2),round(v['point']['rough_rmse'],5)) for k,v in res.items()],flush=True)
 print('RESULTS='+json.dumps(out))
run()

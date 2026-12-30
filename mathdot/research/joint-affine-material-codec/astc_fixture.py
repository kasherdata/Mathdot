import numpy as np,json,subprocess,tempfile
from pathlib import Path
from PIL import Image
from witness import *
here=Path(__file__).resolve().parent
def astc(a,bs):
 h=len(a)
 # 2 hardware ASTC textures; color RGBA & normalXY+roughness packed RGB.
 P=np.rint(np.clip(a,0,1)*255).astype(np.uint8)
 with tempfile.TemporaryDirectory() as td:
  td=Path(td)
  result=[]
  for v in [P[:,:,[0,1,2,6]],P[:,:,[3,4,5]]]:
   Image.fromarray(v).save(td/'in.png')
   p=subprocess.run([str(here/'bin'/'astcenc-sse2'),'-tl',str(td/'in.png'),str(td/'out.png'),f'{bs}x{bs}','-thorough','-j','1','-silent'],capture_output=True,text=True)
   assert p.returncode==0,p.stderr+p.stdout
   result.append(np.asarray(Image.open(td/'out.png').convert('RGBA')).astype(float)/255)
  c,n=result
  return np.concatenate((c[:,:,:3],n[:,:,:3],c[:,:,3:4]),-1),2*16*ceil(h/bs)**2
def run():
 out={}
 for k in ['correlated','wood','weave','stone','leaf','painted-metal','independent']:
  M=chain(make(k));uv=rng.random((4096,2));lod=rng.uniform(0,4,len(uv));target=trilinear(M,uv,lod);res={}
  for bs in [4,6,8]:
   items=[astc(a,bs) for a in M];c=[x[0] for x in items]
   res[f'astc-{bs}x{bs}']={'bytes':sum(x[1] for x in items),'point':stats(M[0],c[0]),'trilinear':stats(target,trilinear(c,uv,lod))}
  out[k]=res;print(k,[(m,v['bytes'],round(v['point']['shaded_rmse'],5),round(v['point']['normal_mean_deg'],3)) for m,v in res.items()],flush=True)
 print('RESULTS='+json.dumps(out))
run()

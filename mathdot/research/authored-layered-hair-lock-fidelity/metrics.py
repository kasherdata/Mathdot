from pathlib import Path
from PIL import Image
import numpy as np,json,sys
root=Path(sys.argv[1])
def load(p):return np.asarray(Image.open(p).convert('RGB'),float)/255
def rms(a,b):return float(np.sqrt(np.mean((a-b)**2)))
for name,items,views,lights in [('output',['molded','cards','curves48'],[0,1],[0,1]),('hero',['molded','cards','matched48'],[2],[0,1]),('polished',['molded','cards','matched48'],[2],[0])]:
 for v in views:
  ref={}
  for l in lights:
   r=root/name/f'reference.v{v}.l{l}.png'
   if not r.exists():continue
   ref[l]=load(r)
   for k in items:
    p=root/name/f'{k}.v{v}.l{l}.png'
    if p.exists():print(json.dumps(dict(batch=name,view=v,light=l,method=k,display_srgb_rms=rms(load(p),ref[l]))))
  if len(ref)==2:
   for k in items:
    a=load(root/name/f'{k}.v{v}.l0.png');b=load(root/name/f'{k}.v{v}.l1.png')
    print(json.dumps(dict(batch=name,view=v,method=k,lighting_change_rms=rms(b-a,ref[1]-ref[0]))))
for v in [0,2]:
 def alpha(k):return np.asarray(Image.open(root/'masks'/f'{k}.v{v}.l0.png').convert('RGBA'),float)[:,:,3]/255
 r=alpha('reference')
 print(json.dumps(dict(batch='actual_coverage',view=v,method='reference',area_px=float(r.sum()),partial_pixels=int(((r>0)&(r<.99)).sum()))))
 for k in ['molded','cards','matched48']:
  a=alpha(k);U=np.maximum(a,r).sum()
  print(json.dumps(dict(batch='actual_coverage',view=v,method=k,area_px=float(a.sum()),area_ratio=float(a.sum()/r.sum()),soft_union_discrepancy=float(np.abs(a-r).sum()/U),alpha_rms=rms(a,r),partial_pixels=int(((a>0)&(a<.99)).sum()))))
p=root/'repeat'/'reference.v2.l0.png'
if p.exists():print(json.dumps(dict(batch='96_sample_reference_noise_floor',method='independent_seed',display_srgb_rms=rms(load(p),load(root/'hero'/'reference.v2.l0.png')))))

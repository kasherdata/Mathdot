"""Independent analysis of actual benchmark frames; no synthetic GPU data."""
import sys,json,statistics,math
from pathlib import Path
from collections import defaultdict
from PIL import Image
import numpy as np
root=Path(sys.argv[1]);groups=defaultdict(list);errors=[];visual={}
def quant(a,p):return float(np.percentile(a,p))
for path in sorted(root.rglob('frames.json')):
 d=json.loads(path.read_text());rows=d.get('rows',[]);g=np.array([r['viewport_gpu_ms'] for r in rows]);valid=len(rows)==d.get('frames') and d.get('gpu_timing_available') and len(g)>=30 and np.isfinite(g).all() and np.mean(g>0)>=.9
 if not valid:
  errors.append({'file':str(path),'reason':'GPU timing unavailable or incomplete'});continue
 key=(d['adapter'],d['driver'],d['method'],str(d['engine']),tuple(d['resolution']),d['case'],d['scene'],bool(d['shadows']),d['instances'])
 row={'tier':d['tier'],'file':str(path),'median_gpu_ms':float(np.median(g[g>0])),'p95_gpu_ms':quant(g[g>0],95),'p99_gpu_ms':quant(g[g>0],99),'median_wall_ms':statistics.median(r['wall_ms'] for r in rows),'median_cpu_ms':statistics.median(r['viewport_cpu_ms'] for r in rows),'visible_median':[statistics.median(r['visible'][i] for r in rows) for i in range(3)],'shadow_median':[statistics.median(r['shadow'][i] for r in rows) for i in range(3)],'phase_gpu_medians':[]}
 for lo in (0.,.25,.5,.75):
  x=[r['viewport_gpu_ms'] for r in rows if lo<=r['phase']<lo+.25 and r['viewport_gpu_ms']>0]
  row['phase_gpu_medians'].append(statistics.median(x) if x else None)
 groups[key].append(row)
 if all((path.parent/(s+'.png')).exists() for s in ['overhead','ordinary','grazing']):
  visual.setdefault(key,{})[d['tier']]=path.parent
result=[]
for key,rows in groups.items():
 q={}
 for tier in sorted(set(r['tier'] for r in rows)):
  a=[r['median_gpu_ms'] for r in rows if r['tier']==tier];q[tier]={'count':len(a),'median_run_median_ms':statistics.median(a),'min_max':(min(a),max(a))}
 delta=None
 if 'native' in q and 'adaptive' in q:delta=100*(q['adaptive']['median_run_median_ms']/max(1e-20,q['native']['median_run_median_ms'])-1)
 # Matched still images compare RGB code differences only, not perceptual or ground-truth equality.
 images={};v=visual.get(key,{})
 if 'full' in v:
  for tier,p in v.items():
   if tier=='full':continue
   m={}
   for s in ['overhead','ordinary','grazing']:
    a=np.asarray(Image.open(v['full']/(s+'.png')).convert('RGB'),dtype=float)/255
    b=np.asarray(Image.open(p/(s+'.png')).convert('RGB'),dtype=float)/255
    if a.shape!=b.shape:m[s]={'invalid':'resolution mismatch'};continue
    e=abs(a-b);m[s]={'rmse':float(np.sqrt(np.mean(e**2))),'p99_abs':quant(e,99),'pixel_fraction_any_channel_over_8codes':float(np.mean(np.max(e,axis=-1)>8/255))}
   images[tier]=m
 result.append({'group':key,'tiers':q,'adaptive_vs_native_run_median_percent':delta,'runs':rows,'still_rgb_comparison_vs_full':images})
print(json.dumps({'groups':result,'invalid':errors},indent=2))

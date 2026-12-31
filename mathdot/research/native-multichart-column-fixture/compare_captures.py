"""Compare actual device rendered native display/coverage/seam captures. No auto GPU."""
import sys,os,json
import numpy as np
from PIL import Image
ROOT=sys.argv[1];modes=[(x,'seg') for x in ['raw-low','repair-low','raw-high','repair-high','normal','pom65','pom130']]+[(x,'joined') for x in ['repair-low','repair-high']]
def load(m,k,layout,typ,i,suffix=''):
 p=f'{ROOT}/{m}-{k}-{layout}-{typ}-{i}{suffix}.png';a=np.asarray(Image.open(p).convert('RGB'),dtype=np.float32)/255
 return a.mean(axis=2) if suffix else a
rows=[]
for m in range(2):
 for k,layout in modes:
  rec={'motif':m,'mode':k,'layout':layout,'close':[],'motion':[]}
  for typ,n in [('close',3),('motion',8)]:
   prev=None
   for i in range(n):
    x=load(m,k,layout,typ,i);y=load(m,'fine','seg',typ,i);c=load(m,k,layout,typ,i,'-mask');d=load(m,'fine','seg',typ,i,'-mask');s=load(m,k,layout,typ,i,'-seam');r=load(m,'fine','seg',typ,i,'-seam')
    assert x.shape==y.shape and c.shape==d.shape==s.shape==r.shape==x.shape[:2]
    region=(c+d)>1/255
    if not region.any():raise ValueError('all-black geometry mask')
    seam=(s+r)>1/255;err=x-y;e=err[region];bright=region&(y.mean(axis=2)>=np.quantile(y.mean(axis=2)[region],.9))
    row={'frame':i,'display_rgb_RMS':float(np.sqrt(np.mean(e*e))),'display_rgb_p99':float(np.quantile(abs(e),.99)),'coverage_RMS':float(np.sqrt(np.mean((c[region]-d[region])**2))),'bright_ref_RMS':float(np.sqrt(np.mean(err[bright]**2))),'seam_pixels':int(seam.sum()),'seam_RMS':float(np.sqrt(np.mean(err[seam]**2))) if seam.any() else None,'seam_missing_fg':int(np.count_nonzero((r>1/255)&(c<=1/255))),'motion_error_delta_RMS':None if prev is None else float(np.sqrt(np.mean((err-prev)**2)))}
    row['suggested_strict_gate']=row['display_rgb_RMS']<=.03 and row['display_rgb_p99']<=.13 and row['coverage_RMS']<=.07
    rec[typ].append(row);prev=err
  rows.append(rec)
json.dump(rows,open(os.path.join(ROOT,'native-capture-metrics.json'),'w'),indent=2)
print([(r['motif'],r['mode'],r['layout'],sum(x['suggested_strict_gate'] for x in r['close']+r['motion'])) for r in rows])

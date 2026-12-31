"""Device acceptance: compare actual captured display PNG and separately rendered
unshaded geometry masks. Do not run hardware tests automatically."""
import sys,os,json
import numpy as np
from PIL import Image
ROOT=sys.argv[1];modes=['raw','repair','uniform','normal','pom65','pom130'];rows=[]
def load(m,k,typ,i,mask=False):
 p=f'{ROOT}/{m}-{k}-{typ}-{i}'+('-mask' if mask else '')+'.png'
 a=np.asarray(Image.open(p).convert('RGB'),dtype=np.float32)/255
 return a.mean(axis=2) if mask else a
for m in range(2):
 for k in modes:
  rec={'motif':m,'mode':k,'close':[],'motion':[]}
  for typ,n in [('close',3),('motion',8)]:
   prev=None
   for i in range(n):
    x=load(m,k,typ,i);y=load(m,'fine',typ,i);c=load(m,k,typ,i,True);d=load(m,'fine',typ,i,True)
    assert x.shape==y.shape and c.shape==d.shape==x.shape[:2]
    # Native black/white unshaded masks, separate pass; not a physical alpha.
    region=(c+d)>1/255
    if not region.any():raise ValueError('all-black mask; invalid device capture')
    err=x-y;e=err[region];bright=region&(y.mean(axis=2)>=np.quantile(y.mean(axis=2)[region],.9))
    row={'frame':i,'display_rgb_RMS':float(np.sqrt(np.mean(e*e))),'display_rgb_p99':float(np.quantile(abs(e),.99)),'coverage_RMS':float(np.sqrt(np.mean((c[region]-d[region])**2))),'bright_ref_RMS':float(np.sqrt(np.mean(err[bright]**2))),'motion_error_delta_RMS':None if prev is None else float(np.sqrt(np.mean((err-prev)**2))),'pixel_count':int(region.sum())}
    row['suggested_strict_gate']=row['display_rgb_RMS']<=.03 and row['display_rgb_p99']<=.13 and row['coverage_RMS']<=.07
    rec[typ].append(row);prev=err
  rows.append(rec)
json.dump(rows,open(os.path.join(ROOT,'native-capture-metrics.json'),'w'),indent=2)
print([(r['motif'],r['mode'],sum(x['suggested_strict_gate'] for x in r['close']+r['motion'])) for r in rows])

"""Independent CPU path stability checks; import original source, no external assets."""
import pathlib,sys,json
sys.argv=['checks.py',sys.argv[1], '28']
import gem
import numpy as np
out=sys.argv[1]
rng=np.random.default_rng(1953)
N=100000
x=rng.uniform(0,1,N)
d=np.stack([np.sqrt(1-x*x),np.zeros(N),-x],axis=1);n=np.broadcast_to([0.,0.,1.],d.shape)
records=[]
for eta in [1.,1.2,1.76,2.42,2.46]:
 for n1,n2 in [(1,eta),(eta,1)]:
  tr,refl,F,ok=gem.refraction(d,n,n1/n2,n1,n2)
  theoretical=(n1/n2)**2*(1-x*x)<1
  records.append({'n1':n1,'n2':n2,'mismatches_TIR':int(np.count_nonzero(ok!=theoretical)),'F_min':float(F.min()),'F_max':float(F.max()),'reflected_norm_maxerror':float(np.max(abs(np.linalg.norm(refl,axis=1)-1))),'trans_norm_maxerror':float(np.max(abs(np.linalg.norm(tr[ok],axis=1)-1))) if ok.any() else 0.})
# comparing epsilon shifts at sampled actual rays; not exact precision proof
P=gem.planes(gem.SHAPE[0]);o,d=gem.camera(0);ok,t,n=gem.intersect(o,d,P)
o=o[ok]+t[ok,None]*d[ok];d=d[ok];n=n[ok]
res=[]
for eps in [1e-8,1e-9,1e-10]:
 gem.EPS=eps
 v,r,w,b=gem.trace(o,d,n,P,550,2.42,0,96,.02)
 if not res:ref=v[96].copy()
 res.append({'epsilon':eps,'N':len(o),'max_delta':float(np.max(abs(v[96]-ref))),'RMS_delta':float(np.sqrt(np.mean((v[96]-ref)**2))),'tail_max':float(np.max(w)*12.5)})
json.dump({'refraction':records,'epsilon':res},open(out+'/checks.json','w'),indent=2)
print(records,res)

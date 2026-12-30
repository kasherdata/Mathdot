"""Import-only abstention preflight. Requires exact desktop-bc-microtiles source and public assets.
Run from that witness directory: python /path/guard.py .
No authorization is inferred from pixels. No GPU timing. Thresholds frozen before run.
"""
import sys,json,time
from pathlib import Path
here=Path(sys.argv[1]).resolve();sys.path.insert(0,str(here))
import numpy as np
import reference as R
import microdetail_corrected as M
TRAIN=[(0,0),(512,0),(0,512),(512,512)]
TEST=[(256,256),(768,768),(256,768),(768,256)]
N=128
# Existing RMS + peak screen exactly equivalent on active residuals.
def oldrow(d):
 q=M.descriptors(d);return q
def scale(ds):
 return np.sqrt(np.mean(np.array([np.mean(d*d,axis=(0,1)) for d in ds]),axis=0))
def desc(d,s):
 active=s>1e-5
 if not active.any():return np.zeros(7),np.zeros((0,0)),np.zeros(0),np.zeros(0),0.,0.
 z=d[:,:,active]/s[active];r=z-z.mean((0,1));q=r.reshape(-1,r.shape[2])
 # normalized by train RMS, preserve absolute lag/covariance changes.
 cov=q.T@q/len(q)
 lag=[]
 for k in [1,4,16,32]:
  for axis in (0,1):
   a,b=(r[k:],r[:-k]) if axis==0 else (r[:,k:],r[:,:-k])
   lag.append(np.mean(a*b,axis=(0,1)))
 # local burstiness: 16x16 and 32x32 disjoint local normalized energy p95/max
 e=np.mean(r*r,axis=-1)
 stats=[]
 for k in [16,32]:
  z0=e.reshape(N//k,k,N//k,k).mean((1,3)).ravel()
  stats.extend([np.percentile(z0,95),z0.max(),np.std(z0)])
 # spectral shape: actual 30 bands, same descriptors and normalized active channels
 sp=oldrow(d)['energy'][:,active];sp=sp/np.maximum(1e-20,sp.sum(0))
 return np.asarray(np.sqrt(np.mean(d*d,axis=(0,1)))) ,cov,np.asarray(lag),np.asarray(stats),float(np.mean(e)),sp
def dist(a,b):
 # Covariance/lag mean-square distance in train-normalized units; spectral L1.
 return np.array([np.sqrt(np.mean((a[1]-b[1])**2)),np.sqrt(np.mean((a[2]-b[2])**2)),np.max(abs(a[3]-b[3])),np.mean(np.sum(abs(a[5]-b[5]),axis=0))])
# Conservative envelope from max leave-one-out to training median + independent floors.
FLOOR=np.array([.15,.10,.35,.30]); MULT=1.5
def evalset(train,test):
 old=[oldrow(d) for d in train];mu=np.mean([q['rms'] for q in old],0);active=mu>1e-5
 s=scale(train);v=[desc(d,s) for d in train]
 def med(ds):return [np.median([a[i] for a in ds],axis=0) for i in range(6)]
 cv=np.array([dist(x,med([a for j,a in enumerate(v) if i!=j])) for i,x in enumerate(v)])
 c=med(v);lim=np.maximum(MULT*cv.max(0),FLOOR)
 rows=[]
 for d in test:
  t=time.perf_counter();q=oldrow(d);shift=np.mean(abs(q['rms'][active]-mu[active])/mu[active]) if active.any() else 0.
  peak=max(q['peak'],max(x['peak'] for x in old));base=bool(shift<=.25 and peak<=.2);dt=dist(desc(d,s),c);passes=(dt<=lim)
  # full requires old screen AND new; hard semantic flags outside this metric.
  rows.append(dict(rms_shift=float(shift),peak=float(peak),old_pass=base,distance=dt.tolist(),limits=lim.tolist(),new_screen=bool(passes.all()),combined=bool(base and passes.all()),failed=[k for k,p in zip(['cov','lag','local','spectrum'],passes) if not p],seconds=time.perf_counter()-t))
 return rows,cv.tolist()
def synth(seed,kind):
 rng=np.random.default_rng(seed);a=rng.normal(size=(N,N));b=rng.normal(size=(N,N))
 # deterministic correlated bandlimited controls.
 a=(a+.55*np.roll(a,1,axis=1)+.35*np.roll(a,1,axis=0));b=(b+.6*np.roll(b,1,axis=0));a/=a.std();b/=b.std()
 if kind=='knot':
  y,x=np.mgrid[:N,:N];w=np.exp(-((x-64)**2+(y-64)**2)/(2*9**2));a*=.65+5*w;a/=a.std()
 elif kind=='stripe':
  a=np.roll(a,1,axis=1)+a*.1;a/=a.std();b=np.roll(b,7,axis=1)
 elif kind=='phase':
  b=np.roll(a,8,axis=1)
 elif kind=='grid_shuffle':
  # identical marginal across channels but reversed row blocks; not a robust semantic marker.
  a=a.reshape(8,16,N)[::-1].reshape(N,N);b=b.reshape(8,16,N)[::-1].reshape(N,N)
 elif kind=='orientation':
  a=a.T;b=b.T
 d=np.stack([a,.8*a+.2*b,.75*a+.25*b,.5*a-.5*b,.2*a+.8*b,b,.4*a+.6*b],-1)
 # RMS-match each channel to baseline of .05 (means zero). A test cannot accept just on equal RMS.
 d-=d.mean((0,1));d*=.05/np.maximum(np.sqrt(np.mean(d*d,axis=(0,1))),1e-10)
 return d
def oldlabels(asset):
 stages=[]
 for stage in ['stage1','stage2-bptc']:
  p=here/(asset+'-'+stage+'.json')
  if not p.exists():stages.extend([None,None]);continue
  data=json.loads(p.read_text()); 
  for h in data['heldout'].values():
   candidates=h['candidates']
   # Record prior actual decoder gate, including filter if present, for matched BPTC candidate.
   cand=[(k,v) for k,v in candidates.items() if 'BPTC' in k.upper() or 'BC7' in k.upper()]
   stages.append({'candidates':[{ 'name':k,'desktop_gate':v.get('desktop_gate'),'gate_failed':v.get('desktop_gate_failed'),'shader_gate':v.get('shader_gate')} for k,v in cand]})
 return stages
out={'method':'conditional screen only; author consent required','test_order':TEST,'train_order':TRAIN,'floors':FLOOR.tolist(),'mult':MULT,'real':{},'synth':{}}
for asset in ('wood_floor','fabric_leather_01','rock_04','denim_fabric'):
 try:A=R.public(asset)
 except FileNotFoundError:
  out['real'][asset]={'unavailable':True};continue
 tr=[M.residual(A[y:y+N,x:x+N]) for x,y in TRAIN];te=[M.residual(A[y:y+N,x:x+N]) for x,y in TEST]
 r,cv=evalset(tr,te)
 out['real'][asset]={'rows':r,'train_loo':cv,'prior_decoder_labels':oldlabels(asset)}
for kind in ['iid','knot','stripe','phase','grid_shuffle','orientation']:
 train=[synth(i,'iid') for i in range(4)];te=[synth(100+i,kind) for i in range(8)];r,cv=evalset(train,te);out['synth'][kind]={'rows':r,'train_loo':cv}
print(json.dumps(out,indent=2))

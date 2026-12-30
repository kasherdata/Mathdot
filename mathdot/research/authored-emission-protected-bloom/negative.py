import numpy as np
rng=np.random.default_rng(511)
n=60000
e=10**rng.uniform(-3,4.5,(n,1))*rng.uniform(.2,1,(n,3))
r=10**rng.uniform(-3,2,(n,1))*rng.uniform(.2,1,(n,3))
tot=e+r
# half packed independently, subtract in FP32. R true nonnegative.
eh=e.astype(np.float16).astype(float);th=tot.astype(np.float16).astype(float)
rh=th-eh
er=np.max(abs(rh-r),axis=1)
bound=((2**-11)*(tot+e)+2**-24).max(1)
print('FP16 independent C,E subtract','cases',n,'bound violations',np.count_nonzero(er>bound+1e-10),'negative-channel pixels',np.count_nonzero((rh<0).any(1)),'all residual lost',np.count_nonzero((rh==0).all(1)),'max absolute residual err',er.max(),'relative >=1 residual max',np.max(er[r.max(1)>=1]/r.max(1)[r.max(1)>=1]))
# independent E and C matching visibility, corrupted provenance control
p=rng.uniform(0,1,n);true_e=e*p[:,None];tot=true_e+r
for delta in [.01,.1,.5]:
 ph=np.clip(p+rng.uniform(-delta,delta,n),0,1);bad_e=e*ph[:,None];rr=tot-bad_e
 nonneg=(rr>=0).all(1)
 leak=np.maximum(0,bad_e-true_e).max(1)
 print('visibility error max',delta,'nonnegative accepted',nonneg.sum(),'accepted false-emission > .01',np.count_nonzero(nonneg&(leak>.01)),'rejected negative',np.count_nonzero(~nonneg))
# omitted fog attenuation: E already seen through exp(-tau) but separate E uses unfogged source
for tau in [.1,1.,4.]:
 trans=np.exp(-tau);true=e*trans;C=true+r;rr=C-e
 print('fog tau',tau,'negative residual',np.count_nonzero((rr<0).any(1)),'overbright ratio',1/trans)

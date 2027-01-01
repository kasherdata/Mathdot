from contact_kkt_refit import refit
import numpy as np
r=np.random.default_rng(48795)
maxerr=0;passed=0
for k in range(300):
 d=8;m=r.integers(1,8);A=r.normal(size=(m,d));mu=r.uniform(.05,2,size=m)
 g=A.T@mu;x=np.zeros(d)
 A=np.vstack([A,r.normal(size=(3,d))]);phi=np.r_[np.zeros(m),np.ones(3)*.01]
 q=refit(x,g,A,phi,[(None,None)]*d)
 assert q is not None and q['stationarity_inf']<1e-7 and q['complementarity']<=1e-8,q
 maxerr=max(maxerr,q['stationarity_inf']);passed+=1
 AA=np.c_[A,np.zeros(len(A))];gg=np.r_[g,.001]
 q=refit(np.zeros(d+1),gg,AA,phi,[(None,None)]*(d+1))
 assert q is not None and q['stationarity_inf']>=.001-1e-8,q
 passed+=1
print({'cases':passed,'max_admissible_residual':maxerr})

import numpy as np
rng=np.random.default_rng(927)
N=10000;C=12.
x=10**rng.uniform(-3,5,(N,81));w=rng.dirichlet(np.ones(81),size=N)
z=C+x;A=(w*z).sum(1);v=(w*(z-A[:,None])**2).sum(1);H=1/(w/z).sum(1)
delta=(w*((z-A[:,None])**2)/(A[:,None]*z)).sum(1)
loss=A-H;eq=A*delta/(1+delta)
lo=v/(A*z.max(1));hi=v/(A*z.min(1))
lb=A*lo/(1+lo);ub=A*hi/(1+hi)
print('random harmonic diagnostic',N,'identity max rel',np.max(abs(loss-eq)/np.maximum(loss,1e-20)),'bounds violations',np.count_nonzero((loss<lb-1e-8)|(loss>ub+1e-8)))
# narrow distributions: sufficient detector does not identify intentional vs noise
for q in [.01,.05,.20,1.00]:
 x=10**rng.uniform(-2,4,(N,1))*np.exp(rng.uniform(-q,q,(N,81)));z=C+x;A=(w*z).sum(1);v=(w*(z-A[:,None])**2).sum(1);H=1/(w/z).sum(1)
 d=v/(A*z.min(1));ub=A*d/(1+d);accept=ub<=.01*(A-C);rel=(A-H)/np.maximum(A-C,1e-20)
 print('log-width',q,'1% bound admitted',accept.sum(),'max accepted err',rel[accept].max() if accept.any() else np.nan,'max actual all',rel.max())

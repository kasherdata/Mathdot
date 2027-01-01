import numpy as np
rng=np.random.default_rng(1)
MU=np.array([.15,.4,.7,1.0])
def mc(mui,tau,om,rho,n=60000):
    t=np.zeros(n); mu=np.full(n,mui); w=np.ones(n); f=np.zeros(4)
    for b in range(200):
        d=-np.log(rng.random(len(t)))*1.0
        t=t+d*mu  # depth grows downward for mu>0
        alive=t>0; t=t[alive]; mu=mu[alive]; w=w[alive]
        if len(t)==0: break
        hit=t>=tau
        if rho>0 and hit.any():
            w[hit]*=rho; t[hit]=tau
            for k,m in enumerate(MU): f[k]+=(w[hit]/np.pi*np.exp(-tau/m)).sum()
            mu[hit]=-np.sqrt(rng.random(hit.sum()))
        elif hit.any():
            t=t[~hit];mu=mu[~hit];w=w[~hit];hit=np.zeros(len(t),bool)
        s=~hit; w[s]*=om
        for k,m in enumerate(MU): f[k]+=(w[s]/(4*np.pi)*np.exp(-t[s]/m)/m).sum()
        mu[s]=2*rng.random(s.sum())-1
        k=w>1e-3; t=t[k];mu=mu[k];w=w[k]
        if len(t)==0: break
    return f/n
def s_of(R):
    b=1.139+1.17*R; return (b-np.sqrt(b*b-.556*(1-R)))/.278
def H(m,s): return (1+2*m)/(1+2*m*s)
def model(mi,mo,tau,om,rho,p):
    s=np.sqrt(1-om); x=tau*(1/mi+1/mo); E=np.exp(-x)
    ms=1-np.exp(-p[0]*tau*(1+p[1]*tau*0+0)) 
    top=om/(4*np.pi*(mi+mo))*((1-E)+(H(mi,s)*H(mo,s)-1)*(1-E)*ms)
    def T(m):
        e=np.exp(-tau/m); g=om*p[2]/(1+p[3]*tau)*np.exp(-p[4]*s*tau)
        return e+(1-e)*g*(.5+m)/(1.0)
    Rd=om*tau/(1+tau)*p[5]
    return top+rho/np.pi*T(mi)*T(mo)/(1-rho*Rd)
rows=[]
for R in (.25,.55,.8):
  om=1-s_of(R)**2
  for tau in (.05,.15,.4,1.,3.):
    for rho in (0.,.1,.6):
      for mi in (.2,.5,.9):
        rows.append((mi,tau,om,rho,mc(mi,tau,om,rho)))
import pickle; pickle.dump(rows,open('dust.pkl','wb'))
from itertools import product
def res(p):
    out=[]
    for mi,tau,om,rho,f in rows:
        m=np.array([model(mi,mo,tau,om,rho,p) for mo in MU]); out.append((m-f)/(f+.02))
    return np.concatenate(out)
try:
    from scipy.optimize import least_squares
except ImportError:
    import subprocess; subprocess.run(['/home/claude/venv/bin/pip','-q','install','scipy']); from scipy.optimize import least_squares
r=least_squares(res,[.8,0,.6,.75,1,.6]); print(r.x.round(3)); e=res(r.x); print('rms rel',np.sqrt((e**2).mean()),'max',abs(e).max())
i=np.argsort(-abs(e))[:8]
for k in i: print(rows[k//4][:4],MU[k%4],rows[k//4][4][k%4],e[k])

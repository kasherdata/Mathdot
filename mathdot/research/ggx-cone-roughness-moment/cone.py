"""Finite uniform normal-view circular source: exact GGX half-cone mass and one-moment envelope.
Direct single-scatter native Hammon and height-correlated Smith remain separate.
"""
import numpy as np
from scipy.special import roots_legendre
from scipy.optimize import minimize_scalar
PI=np.pi
def t_of(deg):return np.tan(np.deg2rad(deg)/2)**2
def deg_of(t):return np.rad2deg(2*np.arctan(np.sqrt(t)))
def mass(r,t):return t/(r**4+t)
def remap(p,k):return k*p/(1+(k-1)*p)
def interval(p,l,h,k):
 # Exact extrema of E[Mobius(p_i)] given E[p_i] and bounded support; Jensen vs endpoint secant.
 q=remap(p,k);sec=remap(l,k)+(p-l)*(remap(h,k)-remap(l,k))/max(h-l,1e-30)
 if h-l<1e-14:sec=q
 return min(q,sec),max(q,sec)
def Gmin(t,rmax,model):
 a=rmax*rmax
 if model=='hammon':return (1-t)/(1-t+a*t)
 return 2*(1-t)/(1-t+np.sqrt((1-t)**2+4*a*a*t))
def fcmax(t):return (1-1/np.sqrt(1+t))**5
def bound(p,l,h,t,t0,rmax,F,model,offset=0.):
 # Positive spherical-cap inclusion for normal view and displaced source center.
 ang=deg_of(t);lo=t_of(max(0,ang-offset));hi=t_of(min(89.999999,ang+offset))
 a,_=interval(p,l,h,lo/t0);_,b=interval(p,l,h,hi/t0)
 # if lo=0 and p close1 no issue within finite r>0
 return F*Gmin(lo,rmax,model)*a,(F+(1-F)*fcmax(hi))*b
def integral(r,t,model,N=96):
 """Projected single-scattering integral over aligned light cone; returns F0 and Fc integrals.
 Substitute u=y/(alpha²+y), directly normalized NDF measure du, h normal cone y=tan²(theta_h).
 """
 r=np.asarray(r,float);t=np.asarray(t,float)
 p=mass(r,t);a=r*r
 z,w=roots_legendre(N);u=p[...,None]*(z+1)/2
 y=a[...,None]**2*u/(1-u)
 if model=='hammon':g=(1-y)/(1-y+a[...,None]*y)
 else:g=2*(1-y)/(1-y+np.sqrt((1-y)**2+4*a[...,None]**2*y))
 fc=(1-1/np.sqrt(1+y))**5
 return np.stack([p*np.sum(g*w,axis=-1)/2,p*np.sum(g*fc*w,axis=-1)/2],axis=-1)
def light_response(r,t,F,model,N=96):
 z=integral(r,t,model,N)
 return z[...,0]*F+z[...,1]*(1-F)
def aligned_independent(r,t,F,model,N=512):
 # Independent light-domain Gauss quadrature, not half-vector substitution.
 z,w=roots_legendre(N);lo=(1-t)/(1+t)
 nl=lo+(1-lo)*(z+1)/2;nh=np.sqrt((1+nl)/2);a=r*r
 d=a*a/(PI*(1-nh*nh+nh*nh*a*a)**2)
 if model=='hammon':vis=.5/(2*nl+a*(1-nl))
 else:vis=.5/(nl+np.sqrt(nl*nl+a*a*(1-nl*nl)))
 Fc=(1-nh)**5;fr=F+(1-F)*Fc
 return PI*(1-lo)*np.sum(w*d*vis*fr*nl)
def norm(x,y):return np.linalg.norm(x-y)/max(np.linalg.norm(y),1e-30)
def family(name,rng,n=64):
 if name=='binary':
  r=np.where(rng.random(n)<rng.uniform(.05,.6),.16,.72);lim=(.16,.72)
 elif name=='rare_gloss':
  r=np.full(n,.7);r[:rng.integers(1,5)]=.12;rng.shuffle(r);lim=(.12,.7)
 elif name=='broad':
  r=np.exp(rng.uniform(np.log(.12),np.log(.88),n));lim=(.12,.88)
 elif name=='narrow':
  c=rng.uniform(.2,.7);r=c*rng.uniform(.97,1.03,n);lim=(c*.97,c*1.03)
 elif name=='mid':
  r=rng.uniform(.3,.55,n);lim=(.3,.55)
 else:
  r=rng.uniform(.65,.9,n);lim=(.65,.9)
 w=rng.uniform(.1,1,n);w/=w.sum();return r,w,lim
def run():
 # Reproducibility: actual native/Smith quadrature vs independent L-domain integral.
 rng=np.random.default_rng(109)
 e=[];m=[]
 for model in ['hammon','smith']:
  for i in range(160):
   r=rng.uniform(.08,1);t=t_of(rng.uniform(.5,50));F=rng.choice([.04,.5,.9])
   v=light_response(r,t,F,model,128);a=aligned_independent(r,t,F,model,512);b=light_response(r,t,F,model,256)
   e.append(abs(v-a));m.append(abs(v-b))
 print('reference independent cone quadrature 320',max(e),'128-v256',max(m),flush=True)
 ratios=np.array([.25,.5,.8,.95,1.,1.05,1.2,2.,4.])
 # one map p anchor. Evaluate exact physical/native family separately, multiple F0.
 for anchor in [5.,10.,20.]:
  t0=t_of(anchor);ts=t0*ratios
  # fit single roughness oracle at all 9 widths on a dense independent grid
  grid=np.linspace(.08,.95,4096)
  for model in ['hammon','smith']:
   for F in [.04,.9]:
    gridpred=light_response(grid[:,None],ts[None,:],F,model,96)
    for name in ['binary','rare_gloss','broad','narrow','mid','rough']:
     rr=[];rpe=[];bounds=[];viol=0;accept=0;accepta=0
     for i in range(120):
      r,w,limits=family(name,rng);xmin,xmax=limits;p=w@mass(r,t0);lo=mass(xmax,t0);hi=mass(xmin,t0)
      R=w@light_response(r[:,None],ts[None,:],F,model,96)
      # ordinary scalar mips and strong alternatives
      q=[w@r,np.sqrt(w@(r*r)),(w@(r**4))**.25,np.exp(w@np.log(r)),(w@(r**-4))**(-.25)]
      eff=(t0*(1-p)/p)**.25
      q.append(eff)
      pred=light_response(np.array(q)[:,None],ts[None,:],F,model,96)
      oracle=gridpred[np.argmin(np.sum((gridpred-R)**2,axis=1))]
      simple=F*remap(p,ratios)
      envelope=np.array([bound(p,lo,hi,t,t0,xmax,F,model) for t in ts])
      midpoint=envelope.mean(1);half=np.diff(envelope,axis=1)[:,0]/2
      violates=(R<envelope[:,0]-1e-12)|(R>envelope[:,1]+1e-12);viol+=int(violates.sum())
      eligible=half<=.02*np.maximum(envelope[:,0],1e-30);accept+=int(eligible.sum())
      eligible_a=half<=.001;accepta+=int(eligible_a.sum())
      rr.append([norm(v,R) for v in [*pred,oracle,simple,midpoint]])
      rpe.append(np.array([abs(v-R)/np.maximum(R,1e-30) for v in [*pred,oracle,simple,midpoint]]))
      bounds.append([np.mean(half/np.maximum(R,1e-30)), np.max(half), np.max(abs(midpoint-R))])
     rr=np.array(rr);RPE=np.array(rpe);B=np.array(bounds)
     print('FAMILY',anchor,model,F,name,'median total',','.join('%.6g'%x for x in np.median(rr,axis=0)),
       'anchor median',','.join('%.6g'%x for x in np.median(RPE[:,:,4],axis=0)),
       'near .95-1.05 median max',','.join('%.6g'%x for x in np.median(np.max(RPE[:,:,3:6],axis=2),axis=0)),
       'accept rel2%',accept,'abs.001',accepta,'of',120*len(ts),'viol',viol,'bound',np.median(B,axis=0).tolist(),flush=True)
 print('COLUMNS rmean,rms,r4mean,geometric,inv_r4,p-anchor decoded roughness,oracle-family,ideal-mass,guarded midpoint',flush=True)
 # Exact impossibility example: two distributions with same anchor mass but different other width.
 t=t_of(10.);r1=.15;r2=.8;p=.5*(mass(r1,t)+mass(r2,t));re=(t*(1-p)/p)**.25
 print('same scalar impossibility',re,'anchor',p,'other ratios',[(k,.5*(mass(r1,k*t)+mass(r2,k*t)),mass(re,k*t)) for k in [.1,.5,1.,2.,10.]])
if __name__=='__main__':run()

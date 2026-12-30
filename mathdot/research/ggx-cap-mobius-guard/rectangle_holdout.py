import numpy as np
from scipy.integrate import quad
from scipy.stats import qmc
rng=np.random.default_rng(171)
def tfrom(u,a):return 2*a*a*u/(1-(1-a*a)*u)
def ufrom(t,a):return t/(2*a*a+(1-a*a)*t)
def G(q,v,a,kind):
 if kind=='hammon':return .5/(2*q*v+(q+v-2*q*v)*a)
 return .5/(q*np.sqrt(a*a+(1-a*a)*v*v)+v*np.sqrt(a*a+(1-a*a)*q*q))
def fullD_ratio(w,r,a):
 # ratio D(r)/D(w), good for w>=0
 return (((1+r*r)*(a*a+w*w))/((a*a+r*r)*(1+w*w)))**2
def bounds(q,a,th,f0,kind):
 c=np.cos(th);s=np.sin(th);q=np.asarray(q);sinl=np.sqrt(np.maximum(0,1-q*q));qlo=np.clip(c*q-s*sinl,0,1);qhi=np.clip(c*q+s*sinl,0,1)
 w=np.sqrt(np.maximum(0,(1-q)/np.maximum(1e-30,1+q)))
 w=np.minimum(w,2)  # for q>=-sin(theta), theta<=20deg, satisfies w<1.43, below range not illuminated
 lo=w*np.maximum(0,c-s*w)/(c+s*w);hi=w*(1+s*w)/np.maximum(1e-15,c-s*w)
 # actual direction D decreases in slope; positive denominator in eligible domain
 dlo=fullD_ratio(w,hi,a);dhi=fullD_ratio(w,lo,a)
 p=np.sin(2*th);c2=np.cos(2*th)
 hdlo=np.sqrt(np.maximum(0,(1+np.clip(c2*q-p*sinl,-1,1))/2));hdhi=np.sqrt(np.maximum(0,(1+np.clip(c2*q+p*sinl,-1,1))/2))
 Flo=f0+(1-f0)*(1-hdhi)**5;Fhi=f0+(1-f0)*(1-hdlo)**5
 gl=dlo*qlo*G(qlo,c,a,kind)*Flo;gu=dhi*qhi*G(qhi,c,a,kind)*Fhi
 return np.where(qhi<=0,0,gl),np.where(qhi<=0,0,gu)
def guard(a,theta,f0,kind):
 th=np.deg2rad(theta);sin=np.sin(th);p=[0]+sorted(set(ufrom(t,a) for t in [1-sin,1.,1+sin] if 0<t<2))+[1]
 # split in warped t domain, deterministic numerical integration, not certified quadrature
 def integ(fun):return sum(quad(fun,l,h,epsabs=2e-11,epsrel=2e-8,limit=200)[0] for l,h in zip(p[:-1],p[1:]))
 lo=integ(lambda u:bounds(1-tfrom(u,a),a,th,f0,kind)[0])
 hi=integ(lambda u:bounds(1-tfrom(u,a),a,th,f0,kind)[1])
 if lo<=0:return 1
 B=.5*integ(lambda u:max(abs(bounds(1-tfrom(u,a),a,th,f0,kind)[0]/hi-1),abs(bounds(1-tfrom(u,a),a,th,f0,kind)[1]/lo-1)))
 return min(1,B)
def actual(a,theta,f0,kind,U):
 th=np.deg2rad(theta);c=np.cos(th);s=np.sin(th)
 t=tfrom(U[:,0],a);q=1-t;phi=2*np.pi*U[:,1];sn=np.sqrt(np.maximum(0,t*(2-t)));cp=np.cos(phi)
 nl=c*q+s*sn*cp
 # H=(V+L) normalized; direct ratio to radial D, compute actual in original normal basis
 hx=s*(1-q)+c*sn*cp;hy=sn*np.sin(phi);hz=c*(1+q)+s*sn*cp;hn2=hx*hx+hy*hy+hz*hz
 nh2=np.clip(hz*hz/np.maximum(hn2,1e-40),0,1)
 # use exact cross term hx²+hy² to avoid loss near normal
 tH=(hx*hx+hy*hy)/np.maximum(hn2,1e-40)
 da=a*a+(1-a*a)*tH;dr=a*a+(1-a*a)*t/2;D_ratio=(dr/da)**2
 vd=np.sqrt(np.maximum(0,(1+np.clip(np.cos(2*th)*q+np.sin(2*th)*sn*cp,-1,1))/2))
 f=f0+(1-f0)*(1-vd)**5
 value=D_ratio*np.maximum(nl,0)*G(np.maximum(nl,0),c,a,kind)*f
 return value,t,phi

import numpy as np
def rectangle(maxr,maxdeg,f0min=.04,kind='smith',N=8192):
 # Analytic conservative uniform bounds for every alpha in (0,maxr^2], view≤maxdeg.
 a=maxr**2;th=np.deg2rad(maxdeg);c=np.cos(th);s=np.sin(th)
 u=np.unique(np.r_[np.linspace(0,1,N+1),1-2.**(-np.arange(1,50))])
 U=u[1:];du=np.diff(u)
 t=2*a*a*U/(1-(1-a*a)*U);t=np.clip(t,0,2)
 angle=np.arccos(1-t)
 wglobal=np.sqrt((1+s)/(1-s));w=np.minimum(wglobal,np.sqrt(t/np.maximum(2-t,1e-300)))
 if c<=s*wglobal:return 1.
 rmin=np.maximum(1e-300,(c-s*w)/(c+s*w));rmax=(1+s*w)/(c-s*w)
 Dl=rmax**-4;Du=rmin**-4
 qlo=np.maximum(0,np.cos(np.minimum(np.pi,angle+th)))
 if kind=='smith':
  Glo=np.where(qlo>0,.5/(1+np.sqrt(1+a*a*(1/np.maximum(qlo,1e-100)**2-1))),0)
 else:
  # exact Hammon denominator 2v+a(1+v/q-2v) ≤ 2+a(1+1/q-2c), using a_max
  Glo=np.where(qlo>0,.5/(2+a*np.maximum(0,1+1/np.maximum(qlo,1e-100)-2*c)),0)
 Ghi=.25/c
 cosmin=np.maximum(-s,np.cos(np.minimum(np.pi,angle+2*th)))
 hdmin=np.sqrt(.5*(1+cosmin))
 Fhi=1+(1/f0min-1)*(1-hdmin)**5
 gl=Dl*Glo;gu=Du*Ghi*Fhi
 Zl=du@gl;Zu=du@gu
 b=.5*(du@np.maximum(abs(gl/Zu-1),abs(gu/Zl-1)))
 return min(1,b)

U=qmc.Sobol(2,scramble=True,seed=177).random_base2(15)
rng=np.random.default_rng(577);allbad=0
for kind in ['smith','hammon']:
 for rmax,amax in [(.04,3),(.08,2),(.12,1),(.15,.5),(.2,.5),(.25,.25)]:
  B=rectangle(rmax,amax,kind=kind);max_tv=0;bad=0;maxgap=0
  for j in range(48):
   r=np.exp(rng.uniform(np.log(.01),np.log(rmax)));th=rng.uniform(0,amax);f0=rng.uniform(.04,1)
   val,tt,phi=actual(r*r,th,f0,kind,U)
   tv=.5*np.mean(abs(val/val.mean()-1));max_tv=max(max_tv,tv);bad+=tv>B+1e-5
  allbad+=bad;print(kind,rmax,amax,'bound',B,'max heldout TV sample',max_tv,'fail',bad)
print('all',576,'failures',allbad)

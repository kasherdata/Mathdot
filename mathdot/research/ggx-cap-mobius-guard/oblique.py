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
U=qmc.Sobol(2,scramble=True,seed=17).random_base2(17)
U2=qmc.Sobol(2,scramble=True,seed=919).random_base2(18)
fails=0;maxenv=0;maxcap=0
for rough in [.02,.04,.08,.15,.25,.4,.6,1.]:
 a=rough**2;items=[]
 for theta in [0.,1.,2.,5.,10.,20.,45.,75.]:
  f0=.04;kind='smith';v,t,phi=actual(a,theta,f0,kind,U);tv=.5*np.mean(abs(v/v.mean()-1))
  w,tt,pp=actual(a,theta,f0,kind,U2);tv2=.5*np.mean(abs(w/w.mean()-1));conv=abs(tv-tv2)
  b=guard(a,theta,f0,kind) if theta<=20 else 1.
  fails+=tv2>b+1e-4
  if theta<=20:
   gl,gu=bounds(1-t,a,np.deg2rad(theta),f0,kind)
   maxenv=max(maxenv,np.max(np.maximum(gl-v,v-gu)))
  items.append((theta,round(tv2,6),round(b,6),round(conv,7)))
  if theta in [5.,20.,75.]:
   # cap at arbitrary relative azimuth around R, compare actual and exact full NDF via sample
   for j in range(12):
    rv=np.arccos(np.sqrt(1-rng.uniform(.01,1)));d=np.clip(rv+rng.uniform(-2,2)*max(a,.02),0,np.pi);az=rng.uniform(0,2*np.pi)
    cv=np.cos(rv);c=np.cos(d);aa=a*a;rhs=(cv-c)+aa*(cv+c);z=(c-cv)+aa*(c+cv);W=np.hypot(z,2*a*np.sin(d));pred=.5*(1-rhs/W)
    q=1-tt;visibility=c*q+np.sin(d)*np.sqrt(np.maximum(0,tt*(2-tt)))*np.cos(pp-az)>=cv
    y=np.mean(w*visibility)/w.mean()
    maxcap=max(maxcap,abs(y-pred))
    if abs(y-pred)>b+3e-3:fails+=1
 print(rough,items)
print('failures',fails,'max per-sample analytic envelope violation',maxenv,'max cap difference all considered',maxcap)

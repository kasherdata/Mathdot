from field import *
from interval import s_interval,D_interval
def invpowers(A,B):
 d=(A-B)*(A+B)
 if np.ndim(d)==0 and d<=0:return np.full(4,np.inf)
 r=np.sqrt(np.maximum(1e-300,d))
 return np.stack([1/r,A/(d*r),(2*A*A+B*B)/(2*d*d*r),A*(2*A*A+3*B*B)/(2*d*d*d*r)],axis=-1)
coeff=np.array([5/32,5/32,1/8,1/16])
def ring_D2(z,s,a):
 A,B=ring_ab(z,s);k=np.sqrt(1-a*a);b=k*B
 # same stable A-B factors as first-ring mean; ordinary F64 for offline table.
 return (a*a/PI)**2*((invpowers(1-k*A,b)+invpowers(1+k*A,b))@coeff)
def interval_D2(z,s0,s1,a):
 k=np.sqrt(1-a*a);a0,b0=ring_ab(z,s0);a1,b1=ring_ab(z,s1);bb0=k*b0;bb1=k*b1
 low=(invpowers(1-k*a1,bb0)+invpowers(1+k*a0,bb0))@coeff
 high=(invpowers(1-k*a0,bb1)+invpowers(1+k*a1,bb1))@coeff
 fac=(a*a/PI)**2
 return low*fac*(1+s0*s0),high*fac*(1+s1*s1)
def moment_bound(E,v,l,K=1024):
 h=unit(v+l);scale=fres(E,v,h)/(4*v[2]);maxs=maxslope(E.rho);lo=0.;hi2=0.
 # exact real arithmetic enclosure on finite radial t bins; no directed floating-point guarantee.
 ts=np.linspace(0,1,K+1)
 for a,w in zip(E.alpha,E.weights):
  l1=u2=0.
  for t0,t1 in zip(ts[:-1],ts[1:]):
   s0,s1=s_interval(E.rho,t0,t1)
   l1+=D_interval(h[2],s0,s1,a)[0]/K
   u2+=interval_D2(h[2],s0,s1,a)[1]/K
  minG=ring_G_bounds(v,l,np.array([maxs]),a)[0][0]
  lo+=w*l1*minG;hi2+=w*u2
 if not np.isfinite(hi2):
  # universal squared max cap (lo remains a lower bound), use broad fallback.
  cap=np.sqrt(1+maxs*maxs)*sum(w/(PI*a*a) for a,w in zip(E.alpha,E.weights));hi2=cap*cap
 return scale*np.sqrt(max(0,hi2-lo*lo))
def counts(x,y,w,h,R):
 def count(a,b):return max(0,int(np.floor(b+1e-12)-np.ceil(a-1e-12)+1))
 expanded=count(x-w/2-R,x+w/2+R)*count(y-h/2-R,y+h/2+R)
 full=count(x-w/2+R,x+w/2-R)*count(y-h/2+R,y+h/2-R) if min(w,h)>=2*R else 0
 return full,max(0,expanded-full)
def run_variance():
 phi=(np.arange(16384)+.5)*2*PI/16384;e=[]
 for a in [.025,.065,.12,.3,1.]:
  for s in [.02,.12,.35]:
   for z in np.cos(np.deg2rad(np.arange(0,76,5))):
    c,b=ring_ab(z,s)
    if c-b<=0:continue
    ref=np.mean(Dggx(c+b*np.cos(phi),a)**2);q=ring_D2(z,s,a);e.append(abs(q-ref)/max(1e-20,ref))
 print('D squared ring cases/max relative',len(e),max(e),flush=True)
 rng=np.random.default_rng(240)
 for name in ['fine','medium','oily','deep']:
  E=preset(name);X,Y,G=surface(E,256);H,N,A,mask,dx,dy=G;R=np.sqrt(E.fraction/PI);disk=mask.mean();R+=np.sqrt(2)/(2*256)
  for tv,tl,phi0 in [(25,25,180),(55,50,165),(75,65,180)]:
   v,l=vec(tv,0),vec(tl,phi0)
   if not admitted(E,v,l):continue
   rv=image_spec(E,N,A,v,l);base=macro(E,v,l);poremean=rv[mask].mean();sigma=np.std(rv[mask]);upper=moment_bound(E,v,l)
   cap=fres(E,v,unit(v+l))/(4*v[2])*np.sqrt(1+maxslope(E.rho)**2)*sum(w/(PI*a*a) for a,w in zip(E.alpha,E.weights))
   print('variance',name,tv,tl,'actual sigma, upper, cap',sigma,upper,cap,'bound violation',sigma>upper+1e-10,flush=True)
   for w,h in [(.25,.25),(.6,.6),(1,1),(1.4,2.2),(2,2),(4.3,2.6),(8.2,7.3),(16.2,15.3)]:
    stats=np.zeros(6,int);vals=[]
    for i in range(64):
     x,y=rng.uniform(-.5,.5,2);truth=box(rv,x,y,w,h);f=box(mask.astype(float),x,y,w,h);ideal=(1-f)*base+f*poremean;err=abs(truth-ideal)
     full,n=counts(x,y,w,h,R)
     if n:
      p=np.clip((f*w*h-full*disk)/(n*disk),0,1);fac=n*disk/(w*h)*np.sqrt(p*(1-p))
     else:fac=0.
     b0=min(1,n*disk/(w*h))*cap;b1=fac*sigma;b2=fac*upper
     if abs(w-round(w))<1e-12 and abs(h-round(h))<1e-12:b0=b1=b2=0.
     vals.append([b0,b1,b2,err]);tol=2e-5
     stats+=np.array([err>b0+tol,err>b1+tol,err>b2+tol,b0<=.05*truth,b1<=.05*truth,b2<=.05*truth],int)
    print('variance footprint',name,tv,tl,w,h,'violations cap/empirical-sigma/upper',stats[:3],'5% admits',stats[3:],'mean cap/sigma/upper/error',np.mean(vals,0),flush=True)
if __name__=='__main__':run_variance()

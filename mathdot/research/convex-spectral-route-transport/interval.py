from spectral import *

from scipy.optimize import brentq
from scipy.special import roots_legendre
def route_interval(N,b,x,U,W,s,r):
 if s<=1e-9:return None
 seq,finished=r[:2]
 if not seq or (not finished and len(seq)!=MAX):return None
 q=np.eye(3);p=np.zeros(3);lo=0.;hi=np.inf;prevh=None;prevN=None;records=[]
 def cut(K):
  nonlocal lo,hi
  A=K@W;B=K@U
  if abs(A)<1e-14:return B>1e-12
  y=-B/A
  if A>0:lo=max(lo,y)
  else:hi=min(hi,y)
  return hi>lo
 for j,k in enumerate(seq):
  normals=N@q.T;bs=b+normals@p;hh=bs-normals@x
  h=hh[k];v=normals[k]
  if h<=1e-12 or not cut(v):return None
  for i in range(len(N)):
   if i!=k and not cut(hh[i]*v-h*normals[i]):return None
  if prevh is not None and not cut(h*prevN-prevh*v):return None
  A=v@W;B=v@U
  c=s*s*max(0,1-B*B);bb=-2*s*s*A*B;aa=1-s*s*(1-A*A)
  disc=np.sqrt(bb*bb+4*aa*c);root=(bb+disc)/(2*aa) if bb>=0 else (2*c/(disc-bb))
  tir=not(finished and j==len(seq)-1)
  if tir:hi=min(hi,root)
  else:lo=max(lo,root)
  if hi<=lo:return None
  records.append((q.copy(),p.copy(),h,v.copy(),k));prevh=h;prevN=v
  S=np.eye(3)-2*np.outer(N[k],N[k]);p=p+q@(2*b[k]*N[k]);q=q@S
 return lo,hi,records
def discover(N,b,x,f,U,W,s,mat):
 if s<1e-9:return [],0,False
 nmax=mat(.4);nmin=mat(.7);toY=lambda n:s/np.sqrt(n*n-s*s)
 ya,yb=toY(nmax),toY(nmin)
 if yb<=ya:return [],0,False
 todo=[(ya,yb)];found=[];traces=0
 while todo:
  l,h=todo.pop()
  if h-l<1e-11:continue
  mid=.5*(l+h);n=s*np.sqrt(1+mid*mid)/mid
  r=trace(N,b,x,f,U,W,s,n);traces+=1
  if traces>64:return found,traces,False
  res=route_interval(N,b,x,U,W,s,r)
  if res is None:return found,traces,False
  a,z,recs=res;a=max(a,l);z=min(z,h)
  if mid<a-1e-10 or mid>z+1e-10 or z-a<1e-12:return found,traces,False
  found.append((a,z,r[0],r[1],recs))
  if a-l>1e-11:todo.append((l,a))
  if h-z>1e-11:todo.append((z,h))
 found.sort(key=lambda a:a[0])
 return found,traces,True
def wavelength(y,s,mat):
 n=s*np.sqrt(1+y*y)/y
 if n>=mat(.4)-1e-9:return .4
 if n<=mat(.7)+1e-9:return .7
 return brentq(lambda l:mat(l)-n,.4,.7,xtol=1e-13)
def evaluate_interval(found,N,x,U,W,s,mat,nq,sharp):
 z,w=roots_legendre(nq);out=np.zeros(3)
 for a,b,seq,finished,rec in found:
  lo=wavelength(a,s,mat);hi=wavelength(b,s,mat)
  if hi<=lo:continue
  lam=lo+(hi-lo)*(z+1)/2
  sens=np.exp(-.5*((lam[:,None]-np.array([.61,.545,.455]))/np.array([.045,.038,.037]))**2)
  out+=.5*(hi-lo)*((w*np.array([signal((seq,finished,*evaluate(rec,finished,N,x,U,W,s,mat(l))),l,sharp) for l in lam]))@sens)
 return out
def verify():
 total=ok=bad=tests=traces=regions=full=unresolved=0;qm=[]
 for name in ['prism','octa','cutgem','faceted']:
  sh=SHAPES[name];N,b,*_=sh
  for mn,mat in MATS.items():
   cnt=[];localbad=0
   for j in range(50):
    x,f,U,W,s=entry(sh);res,n,good=discover(N,b,x,f,U,W,s,mat);total+=1;traces+=n
    if not good:continue
    ok+=1;regions+=len(res);cnt.append(len(res))
    for l in rng.uniform(.4,.7,101):
     n0=mat(l);y=s/np.sqrt(n0*n0-s*s)
     matches=[a for a in res if a[0]-1e-10<=y<=a[1]+1e-10]
     z=trace(N,b,x,f,U,W,s,n0);tests+=1
     if not any(z[0]==m[2] and z[1]==m[3] for m in matches):bad+=1;localbad+=1
    if not all(a[3] for a in res):unresolved+=1;continue
    full+=1
    if len(qm)>=160:continue
    q=np.array([evaluate_interval(res,N,x,U,W,s,mat,nq,False) for nq in [4,8,16,32,64]])
    # same positive sensor integration normalizer cancels in relative L2 except RGB channel denominator; approximate common per channel
    ref=q[-1];errs=np.linalg.norm(q[:-1]-ref,axis=1)/max(1e-4,np.linalg.norm(ref))
    wave=np.linspace(.4,.7,31);uniform=[]
    for l in wave:uniform.append(signal(trace(N,b,x,f,U,W,s,mat(l)),l,False))
    sens=np.exp(-.5*((wave[:,None]-np.array([.61,.545,.455]))/np.array([.045,.038,.037]))**2)
    unif=np.trapezoid(sens*np.array(uniform)[:,None],wave,axis=0)
    qm.append(np.r_[errs,np.linalg.norm(unif-ref)/max(1e-4,np.linalg.norm(ref))])
   print(name,mn,'discovered',len(cnt),'mean segments',np.mean(cnt) if cnt else 0,'max',max(cnt,default=0),'bad',localbad)
 print('TOTAL',total,'success',ok,'regions',regions,'traces',traces,'validate',tests,'bad',bad,'complete',full,'unresolved',unresolved)
 q=np.array(qm);print('spectral smooth radiance segment quadrature cases',len(q),'mean relative L2 4 8 16 32 vs64 and uniform31',q.mean(0),'max',q.max(0))
if __name__=='__main__':verify()

import numpy as np
from dataclasses import dataclass
import time
PI=np.pi
@dataclass
class Bundle:
 kind:str
 centers:np.ndarray
 radii:np.ndarray
 rx:np.ndarray
 ry:np.ndarray
def bundle(kind='medium',seed=810):
 rng=np.random.default_rng(seed)
 nx,ny=9,7
 spacing={'sparse':3.8,'medium':2.9,'dense':2.3,'elliptic':3.1,'gaps':2.7}[kind]
 C=np.array([(i*spacing+(j%2)*spacing*.5,j*spacing*.86) for j in range(ny) for i in range(nx)],float)
 C-=C.mean(0); C+=rng.uniform(-.07,.07,C.shape)*spacing
 rad=rng.uniform(.87,1.04,len(C))
 if kind=='gaps':
  keep=np.abs(C[:,0]+.45*C[:,1])>2.3; C=C[keep];rad=rad[keep]
 rx=rad*(1.25 if kind=='elliptic' else 1);ry=rad*(.72 if kind=='elliptic' else 1)
 return Bundle(kind,C,rad,rx,ry)
def normal(B,i,p):
 xy=(p[:,:2]-B.centers[i])/np.column_stack((B.rx[i]**2,B.ry[i]**2))
 n=np.column_stack((xy,np.zeros(len(i))))
 return n/np.linalg.norm(n,axis=1)[:,None]
def interface(d,n,eta):
 cos=np.clip(-np.sum(d*n,axis=1),0,1)
 sin2=eta**2*(1-cos*cos);ct=np.sqrt(np.maximum(0,1-sin2))
 rs=(eta*cos-ct)/np.maximum(eta*cos+ct,1.e-20)
 rp=(cos-eta*ct)/np.maximum(cos+eta*ct,1.e-20)
 F=np.where(sin2>=1,1,.5*(rs*rs+rp*rp));tr=eta*d+(eta*cos-ct)[:,None]*n
 return np.clip(F,0,1),tr
def reflect(d,n):return d-2*np.sum(d*n,axis=1)[:,None]*n
def find(B,p,d):
 ox=(p[:,None,0]-B.centers[None,:,0])/B.rx[None,:];oy=(p[:,None,1]-B.centers[None,:,1])/B.ry[None,:]
 dx=d[:,None,0]/B.rx[None,:];dy=d[:,None,1]/B.ry[None,:]
 a=dx*dx+dy*dy;b=ox*dx+oy*dy;c=ox*ox+oy*oy-1
 disc=b*b-a*c;t=(-b-np.sqrt(np.maximum(disc,0)))/np.maximum(a,1e-30)
 t=np.where((disc>=0)&(t>1e-7),t,np.inf);i=np.argmin(t,axis=1);return i,t[np.arange(len(i)),i]
def inside_exit(B,i,p,d):
 q=p[:,:2]-B.centers[i];inv=1/np.column_stack((B.rx[i]**2,B.ry[i]**2))
 a=np.sum(d[:,:2]**2*inv,axis=1);b=np.sum(q*d[:,:2]*inv,axis=1)
 return np.maximum(0,-2*b/np.maximum(a,1e-30))
def trace(B,az,tilt=0,N=24000,seed=31,ior=1.55,cap=100):
 rng=np.random.default_rng(seed);az,tilt=np.deg2rad([az,tilt])
 f=np.array([np.cos(az),np.sin(az),0]);side=np.array([-f[1],f[0],0])
 z=np.array([0,0,1]);di=f*np.cos(tilt)+z*np.sin(tilt)
 proj=B.centers@side[:2];lo=np.min(proj-B.radii*1.26);hi=np.max(proj+B.radii*1.26)
 s=lo+(np.arange(N)+rng.random(N))*(hi-lo)/N;rng.shuffle(s)
 p=s[:,None]*side[None,:]-100*f;d=np.repeat(di[None,:],N,axis=0)
 lengths=np.zeros(N);order=np.zeros(N,int);internal=np.zeros(N,int);alive=np.arange(N);last=p.copy();truncated=0;bad=0;escaped=np.ones(N,bool)
 for step in range(cap):
  if not len(alive):break
  i,t=find(B,p[alive],d[alive]);sel=np.isfinite(t);a=alive[sel];i=i[sel];t=t[sel];alive=a
  if not len(a):break
  p[a]+=t[:,None]*d[a];last[a]=p[a];n=normal(B,i,p[a]);order[a]+=1
  F,tr=interface(d[a],n,1/ior);R=rng.random(len(a))<F;d[a[R]]=reflect(d[a[R]],n[R])
  b=a[~R];ii=i[~R];d[b]=tr[~R]
  for k in range(cap):
   if not len(b):break
   t=inside_exit(B,ii,p[b],d[b]);bad+=int(np.sum(t<=0));lengths[b]+=t;p[b]+=t[:,None]*d[b];last[b]=p[b];internal[b]+=1
   n=normal(B,ii,p[b]);F,tr=interface(d[b],-n,ior);R=rng.random(len(b))<F;d[b[~R]]=tr[~R];d[b[R]]=reflect(d[b[R]],n[R]);b=b[R];ii=ii[R]
  if len(b):truncated+=len(b);escaped[b]=False;alive=np.setdiff1d(alive,b,assume_unique=True)
  p[alive]+=1e-7*d[alive]
 else:truncated+=len(alive);escaped[alive]=False
 da=np.mod(np.arctan2(d[:,1],d[:,0]),2*PI)
 return da,lengths,order,internal,last,d,truncated,bad,(hi-lo)/N,escaped

def validation():
 for kind in ['sparse','medium','dense','elliptic','gaps']:
  B=bundle(kind);sx=1.25 if kind=='elliptic' else 1;sy=.72 if kind=='elliptic' else 1
  Q=B.centers[:,None,:]-B.centers[None,:,:];D=np.linalg.norm(Q/np.array([sx,sy]),axis=2)-B.radii[:,None]-B.radii[None,:];np.fill_diagonal(D,np.inf)
  print('min scaled nonoverlap',kind,D.min(),flush=True)
  for a,t in [(0,0),(35,80)]:
   R=trace(B,a,t,60000,seed=527);da,L,o,I,last,d,trunc,bad,w,esc=R
   print('validation',kind,a,t,'escape fraction',esc.mean(),'unscattered',np.mean(esc&(o==0)),'scattered',np.mean(esc&(o>0)),'truncated',trunc,'bad',bad,'path min/max',L.min(),L.max(),'escaped axial max deviation',np.max(np.abs(d[esc,2]-np.sin(np.deg2rad(t)))),'unit deviation',np.max(np.abs(np.linalg.norm(d,axis=1)-1)),flush=True)
 ang=np.linspace(0,89.9,1001)*PI/180;d=np.stack([np.sin(ang),-np.cos(ang),np.zeros(len(ang))],1);n=np.repeat(np.array([[0,1,0]]),len(d),0);F,tr=interface(d,n,1/1.55);F2,tr2=interface(-tr,-n,1.55)
 print('Fresnel normal',F[0],'expected',((1-1.55)/(1+1.55))**2,'reverse direction',np.max(np.abs(tr2+d)),'Fresnel reverse diff',np.max(np.abs(F2-F)),flush=True)
if __name__=='__main__':validation()

from model import *
def rods(tilt,seed=721):
 rng=np.random.default_rng(seed);centers=np.array([(i*4.5,j*4.5,0)for j in range(4) for i in range(5)],float);centers-=centers.mean(0)
 az=rng.uniform(0,2*PI,len(centers));th=np.deg2rad(tilt)*rng.uniform(.8,1,len(centers))
 T=np.stack([np.sin(th)*np.cos(az),np.sin(th)*np.sin(az),np.cos(th)],1);r=rng.uniform(.87,1.0,len(T));ell=6.5
 M=np.array([np.eye(3)/v**2+(1/ell**2-1/v**2)*np.outer(t,t) for v,t in zip(r,T)])
 return centers,M,T
def rod_normal(C,M,i,p):
 n=np.einsum('nij,nj->ni',M[i],p-C[i]);return n/np.linalg.norm(n,axis=1)[:,None]
def rod_find(C,M,p,d):
 v=p[:,None,:]-C[None,:,:];a=np.einsum('ni,mij,nj->nm',d,M,d);b=np.einsum('nmi,mij,nj->nm',v,M,d);c=np.einsum('nmi,mij,nmj->nm',v,M,v)-1
 disc=b*b-a*c;t=(-b-np.sqrt(np.maximum(disc,0)))/np.maximum(a,1e-30);t=np.where((disc>=0)&(t>1e-7),t,np.inf)
 i=np.argmin(t,axis=1);return i,t[np.arange(len(i)),i]
def rod_exit(C,M,i,p,d):
 a=np.einsum('ni,nij,nj->n',d,M[i],d);b=np.einsum('ni,nij,nj->n',p-C[i],M[i],d)
 return np.maximum(0,-2*b/np.maximum(a,1e-30))
def trace_rods(tilt,az=35,inc=0,N=100000,seed=174):
 C,M,T=rods(tilt);rng=np.random.default_rng(seed);az,inc=np.deg2rad([az,inc]);d0=np.array([np.cos(az)*np.cos(inc),np.sin(az)*np.cos(inc),np.sin(inc)])
 u=np.array([-np.sin(az),np.cos(az),0]);v=np.cross(d0,u);qq=rng.uniform(-1,1,(N,2));half=[]
 inv=np.linalg.inv(M)
 for b in [u,v]:half.append(np.max(np.abs(C@b)+np.sqrt(np.einsum('i,nij,j->n',b,inv,b))))
 p=qq[:,0,None]*half[0]*u+qq[:,1,None]*half[1]*v-100*d0;d=np.repeat(d0[None,:],N,axis=0);length=np.zeros(N);order=np.zeros(N,int);alive=np.arange(N);esc=np.ones(N,bool);bad=0
 for step in range(100):
  if not len(alive):break
  i,t=rod_find(C,M,p[alive],d[alive]);sel=np.isfinite(t);a=alive[sel];i=i[sel];t=t[sel];alive=a
  if not len(a):break
  p[a]+=t[:,None]*d[a];order[a]+=1;n=rod_normal(C,M,i,p[a]);F,tr=interface(d[a],n,1/1.55);R=rng.random(len(a))<F
  d[a[R]]=reflect(d[a[R]],n[R]);b=a[~R];ii=i[~R];d[b]=tr[~R]
  for k in range(100):
   if not len(b):break
   t=rod_exit(C,M,ii,p[b],d[b]);bad+=int(np.sum(t<=0));p[b]+=t[:,None]*d[b];length[b]+=t;n=rod_normal(C,M,ii,p[b]);F,tr=interface(d[b],-n,1.55);R=rng.random(len(b))<F
   d[b[~R]]=tr[~R];d[b[R]]=reflect(d[b[R]],n[R]);b=b[R];ii=ii[R]
  if len(b):esc[b]=False;alive=np.setdiff1d(alive,b,assume_unique=True)
  p[alive]+=1e-7*d[alive]
 else:esc[alive]=False
 return d,length,order,esc,d0,bad
def run_rods():
 for tilt in [0,8,15]:
  for inc in [0,45]:
   d,L,o,esc,d0,bad=trace_rods(tilt,35,inc)
   z=np.rad2deg(np.arcsin(np.clip(d[:,2],-1,1)));valid=esc&(o>0);delta=np.abs(z[valid]-inc)
   for s in [.015,.32,1.2]:
    w=np.exp(-s*L[valid]);print('finite ellipsoid rod negative',tilt,inc,s,'weighted mean out-of-plane',np.average(delta,weights=w),'fraction >5/15deg',np.average(delta>5,weights=w),np.average(delta>15,weights=w),'multi',np.average(o[valid]>1,weights=w),'bad',bad,'unescaped',np.sum(~esc),flush=True)
if __name__=='__main__':run_rods()

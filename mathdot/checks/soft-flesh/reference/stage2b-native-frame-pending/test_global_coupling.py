"""Source-algorithm numerical check; no engine, GPU or frame acceptance claim."""
import itertools
import numpy as np
h=1/32
rho=1000.; ks=35000.; mount=35000.; alpha=.5
dt=np.float32(.0031464393250644207); lag=np.float32(.012); drag=np.float32(20)
f=np.float32; eps=np.finfo(f).eps
G=np.array([[4,2,2,1],[2,4,1,2],[2,1,4,2],[1,2,2,4]])
cell=[[0,1,3,4],[1,2,4,5]]
mass=rho*h**3/8*np.array([1,2,1,1,2,1])
assert mass.sum()==rho*h**3
hold=mount*h*h/4/(rho*h**3/8)
assert hold==2240.
d=mass*np.floor(hold)
S=np.zeros((6,6))
for inds in cell:S[np.ix_(inds,inds)]+=ks*h*h/36*G
C=np.diag(1/d)+alpha*np.linalg.inv(S)
K=np.linalg.inv(C)
# Do not condense each cell independently before global assembly.
wrong=np.zeros((6,6))
for inds in cell:
 local_D=mount*h*h/4
 local_S=ks*h*h/36*G
 wrong[np.ix_(inds,inds)]+=np.linalg.inv(np.eye(4)/local_D+alpha*np.linalg.inv(local_S))
assert abs(K[0,2])>1e-4 and wrong[0,2]==0
A=np.diag(mass*(1+float(dt)*float(drag)))+float(dt)*(float(dt)+float(lag))*K

# Translate shader factor6/solve6/inverse6 arithmetic with binary32
# scalar casts, without relying on NumPy double SPD to fake source output.
def matvec(a,x):
 out=np.zeros(6,dtype=f)
 for i in range(6):
  for j in range(6):out[i]=f(out[i]+f(a[i,j]*x[j]))
 return out
def norm(a):
 return np.max(np.sum(np.abs(a),axis=1,dtype=f))
def factor(a):
 l=np.zeros((6,6),dtype=f)
 largest=np.max(a.diagonal())
 if not np.isfinite(largest) or largest<=0:return None
 for i in range(6):
  for j in range(i+1):
   s=f(a[i,j])
   for k in range(j):s=f(s-f(l[i,k]*l[j,k]))
   if not np.isfinite(s):return None
   if i==j:
    if not s>f(1e-6*largest):return None
    l[i,j]=f(np.sqrt(s))
   else:l[i,j]=f(s/l[j,j])
 return l
def solve(a,l,b):
 y=np.zeros(6,dtype=f);v=y.copy()
 for i in range(6):
  s=b[i]
  for j in range(i):s=f(s-f(l[i,j]*y[j]))
  y[i]=f(s/l[i,i])
 for i in range(5,-1,-1):
  s=y[i]
  for j in range(i+1,6):s=f(s-f(l[j,i]*v[j]))
  v[i]=f(s/l[i,i])
 if not np.all(np.isfinite(v)):return None
 r=matvec(a,v)-b
 bound=f(norm(a)*np.max(abs(v))+np.max(abs(b)))
 if not np.all(np.isfinite(r)) or np.max(abs(r))>f(64*eps*bound):return None
 return v
def inv(a):
 l=factor(a);assert l is not None
 R=np.zeros_like(a)
 for j in range(6):
  b=np.eye(6,dtype=f)[:,j].copy()
  v=solve(a,l,b);assert v is not None
  for i in range(j,6):R[i,j]=R[j,i]=v[i]
 for j in range(6):
  v=R[:,j];r=matvec(a,v);r[j]-=1
  assert np.max(abs(r))<=f(64*eps*(norm(a)*np.max(abs(v))+1))
 return R
Sf=np.zeros((6,6),dtype=f)
sscale=f(f(f(ks)*f(h))*f(h)/f(36))
for inds in cell:
 for i in range(4):
  for j in range(4):Sf[inds[i],inds[j]]=f(Sf[inds[i],inds[j]]+f(sscale*f(G[i,j])))
Cf=f(alpha)*inv(Sf)
for i in range(6):Cf[i,i]+=f(1/f(f(mass[i])*f(hold)))
Kf=inv(Cf)
Af=f(dt*f(dt+lag))*Kf
for i in range(6):Af[i,i]+=f(f(mass[i])*f(1+f(dt*drag)))
rng=np.random.default_rng(119)
l=factor(Af);assert l is not None
max_vel_err=0.
for _ in range(64):
 b=f(0) + rng.uniform(-.001,.001,6).astype(f)
 v=solve(Af,l,b);assert v is not None
 max_vel_err=max(max_vel_err,float(np.max(abs(v-np.linalg.solve(A,b.astype(float))))))
# Exercise source box6 active principal block selection including mixed lower/
# upper. f32 factor/solve, unchanged source KKT guard; f64 direct ground truth
# uses independently formed principal system with all statuses.
def box_source(a,target,lo,hi):
 if np.all((target>=lo)&(target<=hi)):return target.copy()
 orig=matvec(a,target)
 scale=np.max(a.diagonal());best=None;best_count=7;best_objective=1e10
 for sts in itertools.product(range(3),repeat=6):
  n=sum(v!=0 for v in sts)
  if not n or n>best_count:continue
  st=np.array(sts);fixed=np.where(st==1,lo,np.where(st==2,hi,0)).astype(f)
  B=a.copy();rhs=orig.copy()
  for i in range(6):
   if st[i]==0:
    for j in range(6):
     if st[j]!=0:rhs[i]=f(rhs[i]-f(a[i,j]*fixed[j]))
  for j in range(6):
   if st[j]!=0:B[j,:]=0;B[:,j]=0;B[j,j]=scale;rhs[j]=f(scale*fixed[j])
  L=factor(B)
  if L is None:continue
  q=solve(B,L,rhs)
  if q is None:continue
  q[st!=0]=fixed[st!=0]
  if not np.all((q>=lo)&(q<=hi)):continue
  delta=q-target;grad=matvec(a,delta)
  tol=f(64*eps*norm(a)*(np.max(abs(q))+np.max(abs(target))))
  if np.any((st==0)&(np.abs(grad)>tol)) or np.any((st==1)&(grad< -tol)) or np.any((st==2)&(grad>tol)):continue
  objective=f(0)
  for i in range(6):objective=f(objective+f(delta[i]*grad[i]))
  if not np.isfinite(objective) or objective<0:continue
  if best is None or n<best_count or objective<best_objective:best=q;best_objective=objective;best_count=n
 return best
def box_double(a,t,lo,hi):
 best=None;best_obj=np.inf
 for sts in itertools.product(range(3),repeat=6):
  st=np.array(sts);u=st!=0
  q=np.where(st==1,lo,np.where(st==2,hi,0)).astype(float)
  if np.any(~u):
   q[~u]=t[~u]+np.linalg.solve(a[np.ix_(~u,~u)], -a[np.ix_(~u,u)]@(q[u]-t[u]))
  if np.any(q<lo-1e-12) or np.any(q>hi+1e-12):continue
  g=a@(q-t)
  if np.any((st==1)&(g< -1e-11)) or np.any((st==2)&(g>1e-11)) or np.any((st==0)&(abs(g)>1e-11)):continue
  obj=(q-t)@g
  if obj<best_obj:best=q;best_obj=obj
 return best
lo=np.array([-.125,-.125-h,-.125-2*h]*2,dtype=f)
hi=np.array([2*h+h/32,h+h/32,h/32]*2,dtype=f)
targets=[np.zeros(6,dtype=f),np.array([0,0,.005,0,0,.007],dtype=f)]
targets.extend(rng.uniform(-.22,.10,(10,6)).astype(f))
max_position_err=0.;active=0
for t in targets:
 q=box_source(Af,t,lo,hi);ref=box_double(A,t.astype(float),lo.astype(float),hi.astype(float))
 assert q is not None and ref is not None
 max_position_err=max(max_position_err,float(np.max(abs(q-ref))))
 active+=int(np.any(q!=t))
 assert np.max(abs(q-ref))<2e-6
print('ordinary global S eigenvalue min/max',np.linalg.eigvalsh(S)[[0,-1]])
print('global K exact coupling [0,2]',K[0,2],'independently condensed wrong [0,2]',wrong[0,2])
print('source float32 max K abs difference',np.max(abs(Kf-K)),'A',np.max(abs(Af-A)))
print('source float32 64 solve checks max velocity difference m/s',max_vel_err)
print('source box active checks',active,'of',len(targets),'max position difference m',max_position_err)
print('No actual runtime or physical volume claim.')

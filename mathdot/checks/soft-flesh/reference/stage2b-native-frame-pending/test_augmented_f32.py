"""Explicit source-algorithm binary32 scalar operations; no GPU/engine claim."""
import itertools,json
import numpy as np
f=np.float32;eps=f(np.finfo(f).eps)
far=f(1e10)
def maxabs(a):return np.max(np.abs(a),initial=f(0))
def matvec(A,x):
 n=len(x);r=np.zeros(n,f)
 for i in range(n):
  for j in range(n):r[i]=f(r[i]+f(A[i,j]*x[j]))
 return r
def norm(A):
 return max(f(sumrow) for sumrow in np.cumsum(np.abs(A),axis=1,dtype=f)[:,-1])
class Refused(ValueError):pass
def factor(A):
 n=len(A);L=np.zeros_like(A);largest=max(A.diagonal())
 if not np.isfinite(largest) or largest<=0:raise Refused('largest')
 for i in range(n):
  for j in range(i+1):
   s=A[i,j]
   for k in range(j):s=f(s-f(L[i,k]*L[j,k]))
   if not np.isfinite(s):raise Refused('factor finite')
   if i==j:
    if s<=f(f(1e-6)*largest):raise Refused('pivot')
    L[i,j]=f(np.sqrt(s))
   else:L[i,j]=f(s/L[j,j])
 return L
def solve(A,L,b):
 n=len(b);y=np.zeros(n,f);v=np.zeros(n,f)
 for i in range(n):
  s=b[i]
  for j in range(i):s=f(s-f(L[i,j]*y[j]))
  y[i]=f(s/L[i,i])
 for i in range(n-1,-1,-1):
  s=y[i]
  for j in range(i+1,n):s=f(s-f(L[j,i]*v[j]))
  v[i]=f(s/L[i,i])
 r=matvec(A,v)-b;bound=f(norm(A)*maxabs(v)+maxabs(b))
 if maxabs(r)>f(f(64)*eps*bound) or not np.all(np.isfinite(v)):raise Refused('solve')
 return v
def densebox(A,t,l,u):
 if np.all(t>=l)&np.all(t<=u):return t.copy()
 # independent dense exact working-set oracle via optimization + exact
 # fixed-face solve, with primal/dual validation.
 from scipy.optimize import minimize
 scale=max(A.diagonal())
 def fun(q):
  d=q-t
  return d@A@d/(2*scale),A@d/scale
 r=minimize(fun,np.clip(t,l,u),jac=True,bounds=list(zip(l,u)),method='L-BFGS-B',
    options={'ftol':1e-15,'gtol':1e-13,'maxiter':2000,'maxls':100})
 assert r.success
 q=r.x.copy();fixed=(q==l)|(q==u);free=~fixed
 q[free]=t[free]-np.linalg.solve(A[np.ix_(free,free)],A[np.ix_(free,fixed)]@(q[fixed]-t[fixed]))
 g=A@(q-t)
 assert np.all(q>=l)&np.all(q<=u) and maxabs(g[free])<1e-11 and np.all(g[q==l]>=-1e-11) and np.all(g[q==u]<=1e-11)
 return q
class Model:
 def __init__(self):
  dt=f(.0031464393250644207);lag=f(.012);drag=f(20);alpha=f(.5);h=f(1/32)
  self.dt=dt;self.alpha=alpha;self.gain=f(dt*f(dt+lag))
  flags=np.array([1,2,1,2,4,2,1,2,1],f)
  m=f(1000)*h*h*h/f(8)*flags;self.d=f(m*f(2240));self.p=np.zeros(9,f)
  self.mbar=f(m*f(f(1)+f(dt*drag)))
  self.cross=f(-f(np.sqrt(f(self.gain*alpha)))*self.d)
  self.bd=f(self.mbar+f(self.gain*f(self.p+self.d)))
  S=np.zeros((9,9),f)
  gram=np.array([[4,2,2,1],[2,4,1,2],[2,1,4,2],[1,2,2,4]],f)
  sc=f(f(f(35000)*h)*h/f(36))
  for inds in ([0,1,3,4],[3,4,6,7],[1,2,4,5],[4,5,7,8]):
   for i,k in enumerate(inds):
    for j,p in enumerate(inds):S[k,p]=f(S[k,p]+f(sc*gram[i,j]))
  self.T=S+np.diag(f(alpha*self.d));self.H=np.block([[np.diag(self.bd),np.diag(self.cross)],[np.diag(self.cross),self.T]])
  self.lt=f(min(f(sc*flags+f(alpha*self.d)))*f(1-f(8)*eps))
  self.la=f(max(f(self.mbar+f(self.gain*self.p)))*f(1-f(8)*eps))
  self.LT=factor(self.T);self.LH=factor(self.H)
  Sd=S.astype(float);D=self.d.astype(float)
  self.K=np.linalg.inv(np.diag(1/D)+float(alpha)*np.linalg.inv(Sd))+np.diag(self.p.astype(float))
  self.A=np.diag(self.mbar.astype(float))+float(self.gain)*self.K
 def applyK(self,x):
  z=solve(self.T,self.LT,f(self.d*x))
  return f(f(f(self.d+self.p)*x)-f(f(self.alpha*self.d)*z))
 def applyA(self,x):
  rhs=f(-self.cross*x);y=solve(self.T,self.LT,rhs);r=matvec(self.T,y)-rhs
  rb=f(f(16)*eps*f(norm(self.T)*maxabs(y)+maxabs(rhs)))
  err=f(f(f(maxabs(self.cross)*f(3))*f(maxabs(r)+rb))/self.lt)
  grad=f(f(self.bd*x)+f(self.cross*y))
  err=f(err+f(f(4)*eps*f(maxabs(self.bd)*maxabs(x)+maxabs(self.cross)*maxabs(y))))
  return grad,err
 def solveA(self,b):
  v=solve(self.H,self.LH,np.r_[b,np.zeros(9,f)])[:9]
  g,e=self.applyA(v);g=f(g-b)
  tol=f(f(64)*eps*f(self.la*maxabs(v)+maxabs(b)))
  if f(maxabs(g)+e)>tol:raise Refused('A residual')
  return v
 def box(self,t,l,u,cap=8):
  if np.all(t>=l)&np.all(t<=u):return t.copy(),0
  q=np.clip(t,l,u);st=np.where(t<l,1,np.where(t>u,2,0));seen=set();scale=max(self.H.diagonal())
  for _ in range(104):
   key=tuple(st)
   if key in seen:raise Refused('cycle')
   seen.add(key)
   B=self.H.copy();rhs=np.zeros(18,f)
   for i in range(18):
    if i>=9 or st[i]==0:
     for j in range(9):
      if st[j]:rhs[i]=f(rhs[i]-f(self.H[i,j]*f(q[j]-t[j])))
   for j in range(9):
    if st[j]:
     B[j,:]=0;B[:,j]=0;B[j,j]=scale;rhs[j]=f(scale*f(q[j]-t[j]))
   delta=solve(B,factor(B),rhs)[:9];candidate=q.copy()
   candidate[st==0]=f(t[st==0]+delta[st==0])
   blockers=[]
   for i in range(9):
    if st[i]==0:
     side=1 if candidate[i]<l[i] else (2 if candidate[i]>u[i] else 0)
     if side:
      a=f(f((l[i] if side==1 else u[i])-q[i])/f(candidate[i]-q[i]))
      if not 0<=a<=1:raise Refused('block')
      blockers.append((a,i,side))
   if blockers:
    a,i,side=min(blockers);q[st==0]=f(q[st==0]+f(a*f(candidate[st==0]-q[st==0])));q[i]=l[i] if side==1 else u[i];st[i]=side
    if np.any(q<l)|np.any(q>u):raise Refused('infeasible')
    continue
   q=candidate;delta=q-t;g,e=self.applyA(delta)
   tol=f(f(64)*eps*f(self.la*f(maxabs(q)+maxabs(t))))
   bad=np.where(st==1,-g,np.where(st==2,g,0));m=max(bad)
   if m>max(0,f(tol-e)):
    st[np.argmax(bad)]=0;continue
   if f(max(m,maxabs(g[st==0]))+e)>tol:raise Refused('KKT')
   if f(delta@g)<0 or np.count_nonzero(st)>cap:raise Refused('cap/objective')
   return q,np.count_nonzero(st)
  raise Refused('iterations')
rng=np.random.default_rng(493)
M=Model()
errs=[0.,0.,0.];counts=[];reasons={}
for k in range(60):
 x=rng.normal(0,.003,9).astype(f);b=rng.normal(0,.001,9).astype(f)
 try:
  g=M.applyK(x);v=M.solveA(b)
 except Refused as e:
  reasons[str(e)]=reasons.get(str(e),0)+1;continue
 errs[0]=max(errs[0],float(maxabs(g-M.K@x)));errs[1]=max(errs[1],float(maxabs(v-np.linalg.solve(M.A,b))))
 l=np.full(9,-.02,f);u=np.full(9,.02,f)
 if k%3!=0:
  ids=rng.choice(9,3,replace=False);l[ids]=-.0008;u[ids]=.0008
 try:q,active=M.box(x,l,u)
 except Refused as e:
  reasons[str(e)]=reasons.get(str(e),0)+1;continue
 ref=densebox(M.A,x.astype(float),l.astype(float),u.astype(float))
 errs[2]=max(errs[2],float(maxabs(q-ref)));counts.append(int(active))
# Practical cap witness: nine active at same upper coordinate, reject.
try:M.box(np.ones(9,f),np.full(9,-1.,f),np.zeros(9,f))
except Refused:cap=True
else:cap=False
assert cap and len(counts)>50 and sum(c>0 for c in counts)>25
assert errs[0]<1e-6 and errs[1]<2e-5 and errs[2]<2e-6
print(json.dumps(dict(mode='source_binary32_bounded_bridge_not_gpu',attempts=60,accepted=len(counts),active_cases=sum(c>0 for c in counts),
 refusals=reasons,max_active=max(counts),max_Kx_error_N=errs[0],max_velocity_error_m_s=errs[1],max_q_error_m=errs[2],nine_active_cap_refused=cap),indent=2))

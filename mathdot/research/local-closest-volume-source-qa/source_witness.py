"""Source-like local shape closest-point comparison only; native API is not script-bound."""
import numpy as np, collections, math
F=np.float32
np.seterr(all='ignore')
def dot(a,b):return F(F(F(a[0]*b[0])+F(a[1]*b[1]))+F(a[2]*b[2]))
def d2(a,b):
 d=a-b;return dot(d,d)
def norm(a):
 l=F(np.sqrt(dot(a,a)));return a/l if l!=0 else np.zeros(3,dtype=F)
def seg(p,a,b):
 n=b-a;d=p-a;l=dot(n,n)
 if l<F(1e-20):return a.copy()
 t=F(dot(n,d)/l)
 return a.copy() if t<=0 else b.copy() if t>=1 else a+n*t
def box_old(p,h):
 outside=np.flatnonzero(abs(p)>h)
 if not len(outside):return p.copy()
 if len(outside)==1:
  i=outside[0];n=np.zeros(3,dtype=F);n[i]=np.sign(p[i]);return p-n*F(dot(n,p)-h[i])
 a=h*np.sign(p);r=np.zeros(3,dtype=F);min_d=F(1e20)
 for i in range(3):
  b=a.copy();b[i]=-b[i];q=seg(p,a,b);d=F(np.sqrt(d2(p,q)))
  if d<min_d:r=q;min_d=d
 return r
def cylinder_old_cap(p,r,h):
 direction=F(1 if p[1]>0 else -1)
 y=F(F(direction*h)*F(.5));center=np.array([0,y,0],dtype=F);n=np.array([0,direction,0],dtype=F)
 q=p-n*F(dot(n,p)-dot(n,center));d=q-center;l=dot(d,d)
 if not abs(l)<F(1e-5):
  l=F(np.sqrt(l));q=center+(d*min(l,r))/l
 return q
def cylinder_exact(p,r,h):
 x,y,z=map(float,p);d=math.hypot(x,z);k=min(1.,float(r)/d) if d else 1.
 return np.array([x*k,min(max(y,-float(h)*.5),float(h)*.5),z*k],dtype=F)
rng=np.random.default_rng(62832);c=collections.Counter();maxbox=collections.defaultdict(float);worst={}
for g,N in [('ordinary',10000),('tiny',5000),('far',5000)]:
 for _ in range(N):
  h=(10**rng.uniform(-2,1,3)).astype(F)
  p=(rng.uniform(-3,3,3)*h).astype(F)
  if g=='tiny':h*=F(1e-8);p*=F(1e-8)
  if g=='far':p*=F(1e22)
  old=box_old(p,h);new=np.clip(p,-h,h)
  c[(g,'queries')]+=1
  if np.array_equal(old,new):c[(g,'exact_numeric_parity')]+=1
  if not np.isfinite(old).all():c[(g,'old_nonfinite')]+=1
  elif np.any(abs(old)>h):c[(g,'old_outside')]+=1
  err=float(np.max(abs(old.astype(float)-new.astype(float))))
  if err>maxbox[g]:maxbox[g]=err;worst[g]=(p.tolist(),h.tolist(),old.tolist(),new.tolist())
for _ in range(10000):
 r=F(10**rng.uniform(-4,-2));h=F(4*r)
 a=rng.uniform(0,2*math.pi);d=F(r*rng.uniform(.5,3))
 p=np.array([d*math.cos(a),h*rng.uniform(.6,2.),d*math.sin(a)],dtype=F)
 old=cylinder_old_cap(p,r,h);new=cylinder_exact(p,r,h)
 risk=0<float(r)<math.sqrt(float(F(1e-5))) and float(r)**2<float(p[0])**2+float(p[2])**2<float(F(1e-5))
 c[('cylinder','queries')]+=1
 if risk:
  c[('cylinder','narrow_risk')]+=1
  if math.hypot(float(old[0]),float(old[2]))>float(r)*1.000001:c[('cylinder','risk_old_outside')]+=1
  if math.hypot(float(new[0]),float(new[2]))>float(r)*1.000001:c[('cylinder','risk_new_outside')]+=1
for k,v in sorted(c.items()):print(*k,v)
print('box max coordinate error vs exact clamp',dict(maxbox));print('box worst p,h,old,clamp',worst)
for p,r,h in [(np.array([.002,.01,0],F),F(.001),F(.004)),(np.array([.0015,.01,.0015],F),F(.001),F(.004))]:
 print('cap example',p.tolist(),'old',cylinder_old_cap(p,r,h).tolist(),'exact',cylinder_exact(p,r,h).tolist())
for p,h in [(np.array([1e8,0,0],F),np.ones(3,F)),(np.array([100,0,0],F),np.full(3,.001,F))]:
 print('box example',p.tolist(),'old',box_old(p,h).tolist(),'exact',np.clip(p,-h,h).tolist())

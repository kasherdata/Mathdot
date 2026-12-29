"""Exact represented shared-edge triangle witness; all candidate changes missing-only."""
import math,json,collections,numpy as np
from fractions import Fraction as Q
F=np.float32;EPS=F(1e-5);EDGE=32*np.finfo(F).eps
np.seterr(all='ignore')
def dot(a,b):
 p=F(a*b);return F(F(p[0]+p[1])+p[2])
def old(a,b,V,ray=False):
 d=b-a;e1=V[1]-V[0];e2=V[2]-V[0];h=np.cross(d,e2);det=dot(e1,h)
 if not np.isfinite(det):return None,'nonfinite',0.,det
 if abs(det)<EPS:
  scale=F(F(np.linalg.norm(d)*np.linalg.norm(e1))*np.linalg.norm(e2))
  if scale==0 or abs(F(det/scale))<EPS:return None,'parallel',0.,det
 s=a-V[0];f=F(1/det);u=F(f*dot(s,h));q=np.cross(s,e1);v=F(f*dot(d,q));t=F(f*dot(e2,q))
 violation=max(0.,-float(u),float(u)-1.,-float(v),float(F(u+v))-1.)
 if u<0 or u>1 or v<0 or F(u+v)>1:return None,'edge',violation,det
 if t<=EPS or (not ray and t>1):return None,'range',0.,det
 return (a+d*t,float(t)),'hit',0.,det
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,t):return tuple(x*t for x in a)
def cr(a,b):return tuple(a[i]*b[j]-a[j]*b[i] for i,j in [(1,2),(2,0),(0,1)])
def dt(a,b):return sum(x*y for x,y in zip(a,b))
def exact(a,b,V,ray=False):
 a,b=([Q(float(x)) for x in z] for z in [a,b]);P=[[Q(float(x)) for x in z] for z in V];d=sub(b,a);n=cr(sub(P[1],P[0]),sub(P[2],P[0]));den=dt(n,d)
 if den==0:return None
 t=dt(n,sub(P[0],a))/den
 if t<=Q(float(EPS)) or (not ray and t>1):return None
 p=add(a,mul(d,t))
 if any(dt(n,cr(sub(y,x),sub(p,x)))<0 for x,y in zip(P,P[1:]+P[:1])):return None
 return (p,t)
def widened(a,b,V,ray=False,normalized=False):
 a,b=a.astype(float),b.astype(float);V=V.astype(float);d=b-a;e1=V[1]-V[0];e2=V[2]-V[0];h=np.cross(d,e2);det=float(np.dot(e1,h))
 if det==0:return None
 s=a-V[0];q=np.cross(s,e1);u=float(np.dot(s,h));v=float(np.dot(d,q));t=float(np.dot(e2,q))
 if normalized:
  f=1/det;u*=f;v*=f;t*=f
  if u<0 or u>1 or v<0 or u+v>1:return None
 else:
  sig=1 if det>0 else -1;det*=sig;u*=sig;v*=sig;t*=sig
  if u<0 or v<0 or u+v>det:return None
  t/=det
 if t<=float(EPS) or (not ray and t>1):return None
 return ((a+d*t).astype(F),t)
def watertight(a,b,V,ray=False):
 a,b=a.astype(float),b.astype(float);d=b-a;P=V.astype(float)-a;kz=int(np.argmax(abs(d)))
 if d[kz]==0:return None
 kx=(kz+1)%3;ky=(kx+1)%3
 if d[kz]<0:kx,ky=ky,kx
 sx=d[kx]/d[kz];sy=d[ky]/d[kz]
 x=P[:,kx]-sx*P[:,kz];y=P[:,ky]-sy*P[:,kz]
 U=x[2]*y[1]-y[2]*x[1];Vv=x[0]*y[2]-y[0]*x[2];W=x[1]*y[0]-y[1]*x[0]
 if min(U,Vv,W)<0<max(U,Vv,W):return None
 det=U+Vv+W
 if det==0:return None
 t=(U*P[0,kz]+Vv*P[1,kz]+W*P[2,kz])/(d[kz]*det)
 if t<=float(EPS) or (not ray and t>1):return None
 return ((a+d*t).astype(F),t)
def grid(a,b,V,ray=False):
 # Every represented coordinate exactly dyadic. Bounded integer scale and vector-difference bits.
 rows=[a,b,*V];rr=[[float(x).as_integer_ratio() for x in v] for v in rows]
 den=max(d for row in rr for n,d in row)
 ints=[tuple(n*(den//d) for n,d in row) for row in rr]
 if any(abs(x)>2**62-1 for row in ints for x in row):return None,'grid_budget'
 a,b,p0,p1,p2=ints;d=sub(b,a);e1=sub(p1,p0);e2=sub(p2,p0);s=sub(a,p0)
 if any(abs(x)>2**28-1 for v in [d,e1,e2,s] for x in v):return None,'grid_budget'
 h=cr(d,e2);det=dt(e1,h)
 if det==0:return None,'exact_parallel'
 q=cr(s,e1);u=dt(s,h);v=dt(d,q);tn=dt(e2,q)
 sig=1 if det>0 else -1;det*=sig;u*=sig;v*=sig;tn*=sig
 # Signed exact integers: determinant terms < 6*2**84, all threshold cross-products < 2**126.
 assert max(det,abs(u),abs(v),abs(tn))<2**87
 if u<0 or v<0 or u+v>det:return None,'exact_outside'
 ep=Q(float(EPS))
 assert abs(tn*ep.denominator)<2**126 and det*ep.numerator<2**126
 if tn*ep.denominator<=det*ep.numerator or (not ray and tn>det):return None,'exact_range'
 t=Q(tn,det);p=[Q(x,den)+Q(y,den)*t for x,y in zip(a,d)]
 return (np.array([float(x) for x in p],dtype=F),t),'recovered'
def recover(a,b,V,legacy,ray=False):
 hit,reason,gap,det=legacy
 if hit:return None,'old_hit_unchanged'
 if reason!='edge' or not (0<gap<=EDGE) or abs(det)<=EPS:return None,'old_miss_unchanged'
 if not all(np.isfinite(x).all() for x in [a,b,V]) or max(np.max(abs(a)),np.max(abs(b)),np.max(abs(V)))>1e6:return None,'unsupported'
 rel=b.astype(float)-a.astype(float);e1=V[1].astype(float)-V[0].astype(float);e2=V[2].astype(float)-V[0].astype(float)
 sc=np.linalg.norm(rel)*np.linalg.norm(e1)*np.linalg.norm(e2)
 if sc==0 or abs(float(det))/sc<1e-3:return None,'near_parallel_refused'
 return grid(a,b,V,ray)
rng=np.random.default_rng(70471);c=collections.Counter();maxerr=0.
for family,N in [('shared_edge',5000),('fine_edge',5000),('near_edge',4000),('ordinary',4000),('folded',2000),('fine_folded',2000),('nongrid',2000)]:
 for i in range(N):
  A=rng.integers(-100*4096,100*4096,3).astype(F)/4096
  E=rng.integers(-8192,8192,3).astype(F)/4096
  W=rng.integers(-8192,8192,3).astype(F)/4096
  D=rng.integers(-20480,20480,3).astype(F)/4096
  if family.startswith('fine_'):
   # Exact binary32 representable points on fine 2^-20 dyadic grid. Triple products may exceed binary64 exact mantissa.
   A=rng.integers(-2**21,2**21,3).astype(F)/2**20
   E=(2*rng.integers(-2**19,2**19,3)).astype(F)/2**20
   W=rng.integers(-2**20,2**20,3).astype(F)/2**20
   D=(2*rng.integers(-2**21,2**21,3)).astype(F)/2**20
  B=A+E;C=A+W;X=B-W;P=(A+B)*F(.5)
  if family=='near_edge':P=P+W*F((-1 if i%2 else 1)*2.**(-rng.integers(8,20)))
  if family=='ordinary':P=P+W*F(rng.choice([-.25,.25,-2.,2.]))
  if family=='folded' or family=='fine_folded':X=X+rng.integers(-4096,4096,3).astype(F)/4096
  if family=='nongrid':
   # Wide exponent spread in one component triggers bounded-grid refusals; still finite represented.
   A[0]=F(1e-30);B=A+E;C=A+W;X=B-W;P=(A+B)*F(.5)
  a=P-D*F(.5);b=P+D*F(.5)
  if i%2:a,b=b,a
  T=[np.array([C,A,B],F),np.array([X,B,A],F)]
  # cyclic orders preserve winding; reverse winding together on half.
  k=i%3;T=[np.roll(t,k,axis=0) for t in T]
  if i%4>=2:T=[t[[0,2,1]] for t in T]
  # Restrict comparison to well-conditioned nonparallel faces where existing determinant policy unaffected.
  good=True
  for V in T:
   d=b.astype(float)-a.astype(float);e1=V[1].astype(float)-V[0].astype(float);e2=V[2].astype(float)-V[0].astype(float)
   det=abs(float(np.dot(e1,np.cross(d,e2))));sc=np.linalg.norm(d)*np.linalg.norm(e1)*np.linalg.norm(e2)
   if sc==0 or det<=float(EPS) or det/sc<.001:good=False
  if not good:c[(family,'conditioning_excluded')]+=1;continue
  ref=[exact(a,b,V) for V in T];oldv=[old(a,b,V) for V in T];fw=[widened(a,b,V) for V in T];fn=[widened(a,b,V,normalized=True) for V in T];wt=[watertight(a,b,V) for V in T]
  truth=any(ref);oldhit=any(x[0] for x in oldv)
  key=lambda n:c.update([(family,n)])
  key('pairs');key('exact_pair_hit' if truth else 'exact_pair_miss')
  if oldhit!=truth:key('old_pair_false_positive' if oldhit else 'old_pair_false_negative')
  for name,res in [('widened',fw),('normalized_widened',fn),('watertight',wt)]:
   if any(res)!=truth:key(name+'_pair_wrong')
   for x,y in zip(res,ref):
    if bool(x)!=bool(y):key(name+'_triangle_wrong')
  if oldhit:key('pair_old_hit_preserved');continue
  # No geometry change if an old triangle already succeeded. Folded crease recovery held absent source order/normal policy.
  if family in ('folded','fine_folded'):key('folded_old_miss_held');continue
  rec=[recover(a,b,V,o) for V,o in zip(T,oldv)]
  for x,st in rec:key(st)
  out=[(k,x) for k,(x,st) in enumerate(rec) if x]
  if out:
   key('pair_recovered')
   if not truth:key('FALSE_RECOVERY')
   for k,x in out:
    if ref[k] is None:key('FALSE_TRIANGLE_RECOVERY');continue
    maxerr=max(maxerr,max(abs(float(v)-float(z)) for v,z in zip(x[0],ref[k][0])))
  elif truth:key('pair_true_miss_held')
for k,v in sorted(c.items()):print(*k,v)
print('max exact-grid returned point error',maxerr)
assert not any(k[-1].startswith('FALSE_') for k in c)
# Direct native-selected cases; old misses and exact t=.5.
for i,r in enumerate(json.load(open('cases.json'))):
 a=np.array(r['a'],F);b=np.array(r['b'],F);T=np.array(r['tris'],F).reshape(2,3,3)
 assert all(exact(a,b,V)[1]==Q(1,2) and exact(a,b,V,ray=True)[1]==Q(1,2) for V in T)
 assert all(recover(a,b,V,old(a,b,V))[1]=='recovered' and recover(a,b,V,old(a,b,V,ray=True),ray=True)[1]=='recovered' for V in T)
print('all20 native-selected original source-like misses exact-grid recover both, strict shape-level old-hit bypass required')
# Acute range/backface-independent helper controls at exact dyadic values.
T=np.array([[0,0,0],[1,0,0],[0,1,0]],F)
for name,a,b in [('start_on_face',[.25,.25,0],[.25,.25,1]),('end_on_face',[.25,.25,-1],[.25,.25,0]),('past_segment_end',[.25,.25,-2],[.25,.25,-1]),('point_outside',[.75,.75,-1],[.75,.75,1]),('exact_edge',[.5,.5,-1],[.5,.5,1]),('degenerate_direction',[.25,.25,-1],[.25,.25,-1])]:
 a=np.array(a,F);b=np.array(b,F)
 print('control',name,'old seg/ray',bool(old(a,b,T)[0]),bool(old(a,b,T,True)[0]),'exact seg/ray',bool(exact(a,b,T)),bool(exact(a,b,T,True)),'recovery seg/ray',recover(a,b,T,old(a,b,T))[1],recover(a,b,T,old(a,b,T,True),True)[1])


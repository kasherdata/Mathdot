"""Local convex halfspace segment math, actual native baseline in separate fixture."""
import math,numpy as np,collections
from fractions import Fraction as Q
F=np.float32;EPS=F(1e-5)
np.seterr(all='ignore')
def dot(a,b):return F(F(F(a[0]*b[0])+F(a[1]*b[1]))+F(a[2]*b[2]))
def old(a,b,N,D):
 rel=b-a;length=F(np.sqrt(dot(rel,rel)))
 if length<EPS or not np.isfinite(length):return None,False
 u=rel/length;lo=F(-1e20);hi=F(1e20);ix=-1;risk=any(F(0)<abs(dot(n,u))<=EPS for n in N)
 for i,(n,d) in enumerate(zip(N,D)):
  den=dot(n,u);dist=F(dot(n,a)-d)
  if abs(den)<=EPS:
   if dist>0:return None,risk
   continue
  t=F(-dist/den)
  if den>0:
   if t<hi:hi=t
  elif t>lo:lo=t;ix=i
 if hi<=lo or lo<0 or lo>length or ix<0:return None,risk
 return (a+u*lo,ix,float(lo/length)),risk
def fsumdot(a,b):return math.fsum(float(x)*float(y) for x,y in zip(a,b))
def exact(a,b,N,D):
 a,b=[[Q(float(x)) for x in v] for v in [a,b]];dl=[y-x for x,y in zip(a,b)];lo=None;hi=None;ix=-1
 for i,(n,d) in enumerate(zip(N,D)):
  n=[Q(float(x)) for x in n];d=Q(float(d));f0=sum(x*y for x,y in zip(n,a))-d;den=sum(x*y for x,y in zip(n,dl))
  if den==0:
   if f0>0:return None
   continue
  t=-f0/den
  if den>0:
   if hi is None or t<hi:hi=t
  elif lo is None or t>lo:lo=t;ix=i
 if lo is None or lo<0 or lo>1 or (hi is not None and hi<=lo):return None
 return ([x+y*lo for x,y in zip(a,dl)],ix,lo)
def strong(a,b,N,D):
 aa=a.astype(float);dl=b.astype(float)-aa;lo=-math.inf;hi=math.inf;ix=-1
 for i,(n,d) in enumerate(zip(N,D)):
  f0=fsumdot(n,aa)-float(d);den=fsumdot(n,dl)
  if den==0:
   if f0>0:return None
   continue
  t=-f0/den
  if den>0:hi=min(hi,t)
  elif t>lo:lo=t;ix=i
 if hi<=lo or lo<0 or lo>1 or ix<0:return None
 return ((aa+dl*lo).astype(F),ix,lo)
def B(lo,hi):return math.nextafter(lo,-math.inf),math.nextafter(hi,math.inf)
def I(x):return float(x),float(x)
def add(a,b):return B(a[0]+b[0],a[1]+b[1])
def neg(a):return -a[1],-a[0]
def sub(a,b):return add(a,neg(b))
def mul(a,b):
 p=[x*y for x in a for y in b];return B(min(p),max(p))
def div(a,b):
 assert b[0]>0 or b[1]<0
 p=[x/y for x in a for y in b];return B(min(p),max(p))
def idot32(n,p):
 # Each original binary32 product is exact binary64.
 z=(0.,0.)
 for x,y in zip(n,p):z=add(z,I(float(x)*float(y)))
 return z
def den_interval(n,a,b):
 z=(0.,0.)
 for x,y,v in zip(n,a,b):z=add(z,sub(I(float(x)*float(v)),I(float(x)*float(y))))
 return z
def guarded(a,b,N,D):
 entries=[];exits=[]
 for i,(n,d) in enumerate(zip(N,D)):
  f0=sub(idot32(n,a),I(d));den=den_interval(n,a,b)
  structural=all(x==0 or y==z for x,y,z in zip(n,a,b))
  if structural:
   if f0[0]>0:return None,'decided'
   if f0[1]>0:return None,'uncertain_parallel_boundary'
   continue
  if den[0]<=0<=den[1]:return None,'uncertain_denominator'
  t=div(neg(f0),den)
  if den[0]>0:exits.append(t)
  else:entries.append((t,i))
 if not entries:return None,'decided'
 lo=(max(t[0] for t,i in entries),max(t[1] for t,i in entries))
 hi=(min(t[0] for t in exits),min(t[1] for t in exits)) if exits else (math.inf,math.inf)
 if hi[1]<=lo[0] or lo[1]<0 or lo[0]>1:return None,'decided'
 if hi[0]<=lo[1] or lo[0]<0 or lo[1]>1:return None,'uncertain_interval'
 winners=[(t,i) for t,i in entries if all(j==i or t[0]>s[1] for s,j in entries)]
 if len(winners)!=1:return None,'uncertain_feature_tie'
 t,ix=winners[0]
 aa=a.astype(float);dl=b.astype(float)-aa;n=N[ix]
 nominal=-(fsumdot(n,aa)-float(D[ix]))/fsumdot(n,dl)
 p=(aa+dl*nominal).astype(F)
 tol=2e-6*max(1.,max(abs(float(v)) for v in D))
 for x,y,v in zip(a,b,p):
  z=add(I(x),mul(sub(I(y),I(x)),t))
  if not np.isfinite(v) or max(abs(float(v)-z[0]),abs(float(v)-z[1]))>tol:return None,'uncertain_point_rounding'
 return (p,ix,nominal),'decided'
def eligible(a,b,N,D,risk):
 return risk and len(N)<=128 and np.isfinite(a).all() and np.isfinite(b).all() and np.isfinite(N).all() and np.isfinite(D).all() and max(np.max(abs(a)),np.max(abs(b)),np.max(abs(D)))<=1e6 and np.max(abs(np.linalg.norm(N.astype(float),axis=1)-1))<1e-5
rng=np.random.default_rng(61042);c=collections.Counter();max_point=0.;max_strong=0.
for g,K in [('ordinary',5000),('parallel',2500),('near',7000),('threshold',2500),('rotated_near',5000)]:
 for i in range(K):
  h=rng.uniform(.2,3,3);center=rng.uniform(-2,2,3)
  if g=='rotated_near':
   q,_=np.linalg.qr(rng.normal(size=(3,3)));R=q;center=rng.uniform(-5,5,3)
  else:R=np.eye(3);center*=0
  N=np.concatenate([R.T,-R.T],axis=0).astype(F)
  D=(np.r_[h,h]+N.astype(float)@center).astype(F)
  if g=='ordinary':
   aa=rng.uniform(-3,3,3)*h;bb=rng.uniform(-3,3,3)*h
  else:
   L=10**rng.uniform(1,4);s=0 if g=='parallel' else L*(float(EPS)*rng.uniform(.97,1.03) if g=='threshold' else 10**rng.uniform(-8,-5.05))
   mid=h[0]+rng.uniform(-.7,.7)*max(s,1e-5)
   y=rng.uniform(-.8,.8)*h[1];sgn=1 if i%2==0 else -1
   aa=np.array([mid-sgn*s*.5,y,-L*.5]);bb=np.array([mid+sgn*s*.5,y,L*.5])
  a=(R@aa+center).astype(F);b=(R@bb+center).astype(F)
  for rev in [False,True]:
   if rev:a,b=b,a
   legacy,risk=old(a,b,N,D);key=lambda m:c.update([(g,m)])
   key('queries')
   ref=exact(a,b,N,D);simple=strong(a,b,N,D)
   if not eligible(a,b,N,D,risk):
    key('unchanged')
    if bool(simple)!=bool(ref):key('unchanged_strong_wrong')
    if bool(legacy)!=bool(ref):key('unchanged_legacy_wrong')
    continue
   key('eligible');new,st=guarded(a,b,N,D);key(st)
   if bool(legacy)!=bool(ref):key('old_false_positive' if legacy else 'old_false_negative')
   if bool(simple)!=bool(ref):key('strong_wrong')
   if st!='decided':continue
   if bool(new)!=bool(ref):key('GUARD_WRONG')
   if new and ref:
    key('accepted_hit')
    if new[1]!=ref[1]:key('GUARD_FEATURE_WRONG')
    max_point=max(max_point,max(abs(float(v)-float(x)) for v,x in zip(new[0],ref[0])))
    if simple:max_strong=max(max_strong,float(np.max(abs(new[0].astype(float)-simple[0].astype(float)))))
   else:key('accepted_miss')
for k,v in sorted(c.items()):print(*k,v)
print('max accepted absolute point error vs exact represented ref',max_point,'vs strong F64 numeric point',max_strong)
assert not any(k[-1].startswith('GUARD_') for k in c)
# Explicit source-policy controls, exact line interval before [0,1] entry restriction.
N=np.concatenate([np.eye(3),-np.eye(3)]).astype(F);D=np.ones(6,F)
for name,aa,bb in [
 ('short_false_positive',[.99999,0,-5],[1.00003,0,5]),
 ('short_false_negative',[1.00002,0,-5],[.99994,0,5]),
 ('short_side_entry',[1.00002,0,-5],[.99998,0,5]),
 ('boundary_inward',[0,0,-1],[0,0,5]),
 ('end_entry',[0,0,-5],[0,0,-1]),
 ('inside',[0,0,0],[0,0,5]),
 ('exact_point_tangent',[2,0,0],[0,0,2]),
 ('parallel_face_boundary',[1,0,-5],[1,0,5]),
 ('near_boundary_entry',[1,0,0],[.99998,0,5]),
 ('near_cap_side_tie',[1+2**-20,0,-2],[1-3*2**-20,0,2]),
 ('near_endpoint_entry',[1+2**-20,0,-.5],[1,0,.5])]:
 a=np.array(aa,F);b=np.array(bb,F);leg,risk=old(a,b,N,D);ref=exact(a,b,N,D);simp=strong(a,b,N,D);new,st=guarded(a,b,N,D)
 print('control',name,'old',bool(leg),'near',risk,'exact',bool(ref),'strong',bool(simp),'guard',st,bool(new),'actual dispatch changed?',eligible(a,b,N,D,risk) and st=='decided')

# Rotated planes: exactly cancelling nonstructural denominator, conservative refusal.
n=F(math.sqrt(.5));N=np.array([[n,n,0],[-n,n,0],[0,0,1],[-n,-n,0],[n,-n,0],[0,0,-1]],F);D=np.ones(6,F)
a=np.array([-.00001,.00001,-5],F);b=np.array([.00001,-.00001,5],F)
leg,risk=old(a,b,N,D);ref=exact(a,b,N,D);new,st=guarded(a,b,N,D)
print('control rotated_nonstructural_zero_denominator','near',risk,'exact',bool(ref),'guard',st,bool(new))
assert risk and st=='uncertain_denominator'

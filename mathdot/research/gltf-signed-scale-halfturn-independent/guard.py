"""Exact serialized hemisphere clearance diagnostic (not an automatic exporter)."""
import numpy as np,json, fractions
F=fractions.Fraction
U=F(1,2**24)
def sign_clear(a,b):
 # Actual stored binary32 keys, near-unit; exact dyadic dot and sum of magnitudes.
 a=np.array(a,dtype=np.float32);b=np.array(b,dtype=np.float32)
 if not np.isfinite(a).all() or not np.isfinite(b).all():return None
 if abs(np.linalg.norm(a.astype(float))-1)>1e-6 or abs(np.linalg.norm(b.astype(float))-1)>1e-6:return None
 # Refuse *nonzero subnormal* input and products for narrow normal-arithmetic proof.
 tiny=np.finfo(np.float32).tiny
 if any(abs(float(x))<tiny and x!=0 for x in list(a)+list(b)):return None
 vals=[F(float(x))*F(float(y)) for x,y in zip(a,b)]
 if any(v and abs(v)<F(float(tiny))*4 for v in vals):return None
 D=sum(vals);L=sum(map(abs,vals))
 # 64u relative sum clearance comfortably exceeds one normalizing product per component
 # plus four rounded products / three rounded adds. Require independent native end-to-end verification.
 if abs(D)<=64*U*L:return None
 return 1 if D>0 else -1
def dot(a,b):
 p=np.float32(a*b);return np.float32(np.float32(np.float32(p[0]+p[1])+p[2])+p[3])
def norm(a):
 l=np.float32(np.sqrt(dot(a,a)))
 return a*np.float32(1/l)
def perm(a,k):
 x,y,z,w=a
 return [a,np.array([w,z,-y,-x],dtype=np.float32),np.array([-z,w,x,-y],dtype=np.float32),np.array([y,-x,w,-z],dtype=np.float32)][k]
rng=np.random.default_rng(12541)
counts={}
for typ,target in [('wide',None),('near',1e-9),('moderate',1e-5),('negative',-1e-5),('antipodal',-1.)]:
 accepted=refused=mismatch=0
 for i in range(2000):
  a=rng.normal(size=4);a/=np.linalg.norm(a)
  b=rng.normal(size=4);b-=a*np.dot(a,b);b/=np.linalg.norm(b)
  t=rng.uniform(-1,1) if target is None else target
  b=b*np.sqrt(max(0,1-t*t))+a*t
  a=a.astype(np.float32);b=b.astype(np.float32)
  s=sign_clear(a,b)
  if s is None:refused+=1;continue
  accepted+=1
  for k in range(4):
   ap=perm(a,k);bp=perm(b,k)
   if sign_clear(ap,bp)!=s or (dot(norm(ap),norm(bp))<0)!=(s<0):mismatch+=1
 counts[typ]=(accepted,refused,mismatch)
print('family admitted/refused/permutation sign mismatch',counts)
assert not any(v[2] for v in counts.values())
for i,p in enumerate(json.load(open('pairs.json'))):
 s=sign_clear(p['q0'],p['q1'])
 assert s is None
print('all12 actual challenged half-turn cases refused')
print('exact orthogonal refuses',sign_clear([1,0,0,0],[0,1,0,0]) is None)
print('quaternion antipodal safely admits',sign_clear([1,0,0,0],[-1,0,0,0]))

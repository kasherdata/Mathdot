# Independent exact Fraction oracle for fresh native projected barycentric test.
import json, math, random, struct, pathlib
from fractions import Fraction as Q
from collections import Counter
R=random.Random(0xB412E263)
root=pathlib.Path(__file__).parent
def enc(xs): return struct.pack('<'+'d'*len(xs),*xs).hex()
def fvec(a): return [Q.from_float(float(t)) for t in a]
def sub(a,b): return [x-y for x,y in zip(a,b)]
def dot(a,b): return sum((x*y for x,y in zip(a,b)),Q(0))
def oracle(p):
 a,b,c,x=map(fvec,p)
 u,v,w=sub(b,a),sub(c,a),sub(x,a)
 aa,ab,bb,aw,bw=dot(u,u),dot(u,v),dot(v,v),dot(u,w),dot(v,w)
 d=aa*bb-ab*ab
 if not d:return None
 t=(bb*aw-ab*bw)/d;s=(aa*bw-ab*aw)/d
 return [1-t-s,t,s]
def adj(q):
 f=float(q);h=Q.from_float(f)
 return (math.nextafter(f,-math.inf) if h>q else f,math.nextafter(f,math.inf) if h<q else f)
def vec(a,b):return [a[i]+b[i] for i in range(3)]
def scale(a,s):return [v*s for v in a]
def sample(family):
 e=R.randint(-620,620);s=math.ldexp(1.,e)
 a=[R.randint(-8,8)*s for _ in range(3)]
 if family=='axis_skinny':
  k=R.randint(0,420);t=math.ldexp(s,-k)
  a=[0.,0.,0.];b=[4*s,0.,0.];c=[4*s,t,0.];x=[R.choice([.5,1.25,2.5,3.75])*s,R.choice([-.5,.125,.375,1.25])*t,R.choice([-.5,1.])*s]
 elif family=='translated':
  z=math.ldexp(s,R.randint(0,47));a=[z,-z,z]
  b=vec(a,[4*s,s,2*s]);c=vec(a,[s,5*s,-s]);x=vec(a,[-s,2*s,3*s])
 elif family=='degenerate':
  d=[R.randint(-7,7)*s for _ in range(3)];b=vec(a,d);c=vec(a,scale(d,2.));x=vec(a,[s,3*s,2*s])
 elif family=='offplane':
  b=vec(a,[2*s,s,-s]);c=vec(a,[s,4*s,3*s]);x=vec(a,[R.randint(-6,6)*s,R.randint(-6,6)*s,R.randint(-6,6)*s])
 else:
  b=vec(a,[R.randint(-20,20)*s for _ in range(3)]);c=vec(a,[R.randint(-20,20)*s for _ in range(3)]);x=vec(a,[R.randint(-20,20)*s for _ in range(3)])
 return [a,b,c,x]
rows=[];counts=Counter()
for family in ['general','axis_skinny','translated','offplane','degenerate']:
 for i in range(80):
  p=sample(family);q=oracle(p)
  d={'id':len(rows),'family':family,'precision':'binary64','points':enc([v for x in p for v in x]),'valid':q is not None}
  if q:
   bounds=[adj(x) for x in q]
   assert all(math.isfinite(y) for z in bounds for y in z)
   d.update(lo=enc([x[0] for x in bounds]),hi=enc([x[1] for x in bounds]))
  counts['valid' if q else 'degenerate']+=1
  rows.append(d)
for i in range(4):
 (root/f'fixtures-{i}.json').write_text(json.dumps(rows[i*100:(i+1)*100],separators=(',',':'))+'\n',encoding='utf-8')
print(json.dumps(dict(counts)))

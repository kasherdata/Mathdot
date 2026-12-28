from fractions import Fraction as Q
from pathlib import Path
import math,random,json,struct,sys
f32=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def dist_exact(P,V):
 p=list(map(Q.from_float,P));v=[list(map(Q.from_float,x)) for x in V];a=v[0];u=sub(v[1],a);w=sub(v[2],a);q=sub(p,a);uu=dot(u,u);uw=dot(u,w);ww=dot(w,w);uq=dot(u,q);wq=dot(w,q);d=uu*ww-uw*uw
 candidates=[]
 def offer(x):candidates.append((dot(sub(p,x),sub(p,x)),x))
 if d>0:
  s=(uq*ww-wq*uw)/d;t=(wq*uu-uq*uw)/d
  if s>=0 and t>=0 and s+t<=1:offer([a[i]+s*u[i]+t*w[i] for i in range(3)])
 for i in range(3):
  a=v[i];e=sub(v[(i+1)%3],a);l=dot(e,e);t=max(Q(0),min(Q(1),dot(sub(p,a),e)/l)) if l else Q(0)
  offer([x+t*y for x,y in zip(a,e)])
 q,x=min(candidates,key=lambda x:x[0]);return math.sqrt(float(q)),[float(v) for v in x]
def main(p):
 r=random.Random(3612);cases=[]
 def add(g,V,P):
  V=[[f32(x)for x in v]for v in V];P=[f32(x)for x in P];d,q=dist_exact(P,V)
  cases.append({'g':g,'v':V,'p':P,'reference_distance':d,'reference_point':q})
 for i in range(24):
  V=[[0,0,0],[1,0,0],[r.uniform(.1,.9),0,r.uniform(.25,1.25)]]
  add('ordinary',V,[r.uniform(-.5,1.5),r.uniform(-.3,.3),r.uniform(-.5,1.5)])
 for k in range(8,24):
  e=2.**-k;V=[[0,0,0],[1,0,1],[1,0,1+e]]
  for x in [.25,.5,.75]:
   add('thin',V,[x,0,x+x*.5*e])
   add('thin_offplane',V,[x,e*.25,x+x*.75*e])
 from itertools import permutations
 for k in range(8,24):
  e=2.**-k
  for V in permutations([[0,0,0],[1,0,1],[1,0,1+e]]):
   add('near_tip_permutation',V,[1-4*e,0,1-3*e])
   add('outside_near_tip',V,[1-4*e,e*.125,1-2*e])
 for k in range(8,24):
  e=2.**-k
  for V in permutations([[0,0,0],[1,0,0],[1,0,e]]):
   add('axis_thin_permutation',V,[.75,1,e/4])
 for k in range(8,24):
  e=2.**-k
  V=[[0,0,0],[1,1,1],[1+e,1-e,1+e]]
  add('oblique',[*V],[.5+e,.5-e,.5+e])
 for k in range(8,24):
  e=2.**-k;V=[[0,0,0],[1,0,1],[1,0,1+e]];O=2.**r.randint(2,16)
  add('offset',[[v[0]+O,v[1],v[2]-O] for v in V],[.75+O,e*.5,.75+.375*e-O])
 for i in range(8):
  V=[[0,0,0],[1,0,1],[.5,0,.5]] if i%2 else [[.2,0,.3]]*3
  add('degenerate',V,[.8,.05,.5])
 with (p/'cases.json').open('x')as f:json.dump(cases,f,separators=(',',':'))
 print('cases',len(cases))
if __name__=='__main__':main(Path(sys.argv[1]))

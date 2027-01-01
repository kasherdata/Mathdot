import json,struct,math,random
from decimal import Decimal as D,localcontext
def f32(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def bits(x):return struct.unpack('<I',struct.pack('<f',x))[0]
def ref(E,P,O,R):
 if min(E)<=0 or any(abs(p)>e or abs(o)>=e for e,p,o in zip(E,P,O)) or not any(R):return None
 with localcontext() as ctx:
  ctx.prec=90
  e,p,o,r=map(lambda v:[D.from_float(x) for x in v],(E,P,O,R))
  t=min(((E if d>0 else -E)-P)/d for E,P,d in zip(e,p,r) if d)
  q=[P+d*t-O for P,d,O in zip(p,r,o)]
  norm=ctx.sqrt(sum(x*x for x in q))
  if norm==0:return None
  return [float(x/norm) for x in q]
rows=[]
def add(E,P,O,R,C,label):
 E,P,O,R,C=[list(map(f32,v)) for v in (E,P,O,R,C)]
 v=ref(E,P,O,R);w=ref(E,P,O,C)
 rows.append(dict(input=E+[0]+P+[0]+O+[0],directions=list(map(bits,R))+[0]+list(map(bits,C))+[0],expected=[v,w],family=label))
for sign in [0.,-0.]:
 for axis in range(3):
  for wall in [-1,1]:
   r=[sign]*3;r[axis]=wall
   for P in [[.25,.125,-.5],[0,0,0],[1,1,-1]]:
    c=r[::-1]
    add([1]*3,P,[.1,0,0],r,c,'axis_wall')
rng=random.Random(67428)
for _ in range(144):
 E=[10**rng.uniform(-1,1) for i in range(3)]
 P=[e*rng.uniform(-1,1) for e in E];O=[e*rng.uniform(-.9,.9) for e in E]
 R=[rng.uniform(-1,1) for i in E];C=[rng.uniform(-1,1) for i in E]
 add(E,P,O,R,C,'ordinary')
for _ in range(48):
 E=[1,2,3];k=rng.randrange(3);P=[rng.uniform(-.5,.5) for i in E];P[k]=E[k]*(1-2**-22);O=[0]*3;O[k]=E[k]-.01
 R=[rng.uniform(-1,1) for i in E];R[k]=abs(R[k]);C=R[::-1]
 add(E,P,O,R,C,'near_face')
for R,C in [([0,0,0],[0,0,1]),([0,0,1],[0,0,0]),([0,0,0],[0,0,0])]:add([1]*3,[0]*3,[0]*3,R,C,'zero')
add([1]*3,[2,0,0],[0]*3,[0,0,1],[0,1,0],'outside')
add([1]*3,[0]*3,[1,0,0],[0,0,1],[0,1,0],'offset')
add([0,1,1],[0]*3,[0]*3,[0,0,1],[0,1,0],'degenerate')
open('fixture.json','w').write(json.dumps({'rows':rows},separators=(',',':')))
print(len(rows),sum(x is None for r in rows for x in r['expected']))

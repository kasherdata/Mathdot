import json,math,random
import numpy as np
from decimal import Decimal as D,localcontext
F=np.float32
def f32(a):return np.asarray(a,dtype=F).astype(float)
def unit(a):return a/np.linalg.norm(a)
def dc(a):return [D.from_float(float(x)) for x in a]
def add(a,b):return [x+y for x,y in zip(a,b)]
def mul(a,t):return [x*t for x in a]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def edge(a,b):
 c=cross(a,b);s=dot(c,c).sqrt();x=dot(a,b)
 if s==0:return [0.,0.,0.] if x>0 else None
 angle=math.atan2(float(s),float(x))
 return [float(y/s)*angle for y in c]
def form(p):
 s=np.zeros(3)
 for a,b in zip(p,p[1:]+p[:1]):
  e=edge(a,b)
  if e is None:return None
  s+=e
 return s.tolist()
def clip(p):
 r=[]
 for a,b in zip(p,p[1:]+p[:1]):
  if a[1]>0:r.append(a)
  if (a[1]>0)!=(b[1]>0):
   r.append(add(a,mul(sub(b,a),a[1]/(a[1]-b[1]))))
 return r
def uv(F,p):
 F=np.array(F);p=np.array(p)
 if F@F<1e-16:return [.5,.5]
 lx=p[1]-p[0];ly=p[3]-p[0];ln=np.cross(lx,ly);d=(p[0]@ln)/(F@ln);li=d*F-p[0]
 xy=lx@ly;inv=1/(lx@lx);ly1=ly-lx*xy*inv
 y=(li@ly1)/(ly1@ly1);x=(li@lx)*inv-xy*inv*y
 if not np.all(np.isfinite([x,y])):return None
 return [1-x,1-y]
rows=[];rng=np.random.default_rng(6192)
def edge_row(a,b,family):
 a,b=f32(a),f32(b)
 with localcontext() as ctx:
  ctx.prec=90;e=edge(dc(a),dc(b))
 valid=max(abs(a))>=1e-8 and max(abs(b))>=1e-8 and max(max(abs(a)),max(abs(b)))<=1048576
 if not valid:e=None
 want=0 if e is None else 2 if np.dot(unit(a),unit(b))>=-.99 else 1
 rows.append(dict(type='edge',family=family,input=[*a,0,*b,0,0,0,0,0,0,0,0,0],expected=e,status=want))
for j in range(96):
 while True:
  a=unit(rng.normal(size=3));b=unit(rng.normal(size=3))
  if a@b>-.95:break
 edge_row(a*10**rng.uniform(-4,4),b*10**rng.uniform(-4,4),'ordinary')
for j in range(120):
 a=unit(rng.normal(size=3));t=unit(np.cross(a,[.35,.6,-.73]));b=-a+t*10**rng.uniform(-8,-2)
 edge_row(a*10**rng.uniform(-4,4),b*10**rng.uniform(-4,4),'near_antipodal')
for j in range(32):
 e=10**rng.uniform(-9,-2);edge_row([-1,e,0],[1,e,0],'axis_shallow')
for a,b in [([1,2,3],[-1,-2,-3]),([1,2,3],[-2,-4,-6]),([1,0,0],[-1,0,0]),([1,2,3],[1,2,3]),([0,0,0],[1,0,0]),([1e7,1,1],[1,2,3]),([1e-10,0,0],[1,0,0])]:edge_row(a,b,'domain')
def poly_row(p,family,strict):
 p=f32(p)
 with localcontext() as ctx:
  ctx.prec=90;raw=list(map(dc,p));f=form(raw);c=form(clip(raw))
 u=uv(f,p) if f is not None else None
 rows.append(dict(type='polygon',family=family,input=[x for i,v in enumerate(p) for x in [*v,1 if i==0 else 0]],expected=f,uv=u,clipped=None if c is None else abs(c[1])/(2*math.pi),strict=strict))
for j in range(64):
 h=10**rng.uniform(-9,-.4);s=rng.uniform(.1,4);z=0 if j%2 else rng.uniform(-1,1)*h
 poly_row([[-s,h,z],[s,h,z],[s,h,z+2],[-s,h,z+2]],'near_edge',True)
for j in range(32):
 n=unit(rng.normal(size=3));t=unit(np.cross(n,[.35,.6,-.73]))*rng.uniform(.2,3);b=unit(np.cross(n,t))*rng.uniform(.1,2)
 p=n*10**rng.uniform(-9,-2)+t*rng.uniform(-.1,.1)+b*rng.uniform(-.1,.1)
 poly_row([p-t-b,p+t-b,p+t+b,p-t+b],'near_coplanar_clip',False)
for j in range(24):
 h=10**rng.uniform(-9,-3);s=rng.uniform(.1,4);z=rng.uniform(2,5)
 poly_row([[-s,h,z],[s,h,z],[s,h,z+2],[-s,h,z+2]],'broad_uv',False)
# Frozen counterexamples selected from predecessor's documented adverse near-coplanar corpus,
# not used for eligibility or positive metric.
for line in open('adverse.txt'):
 a=line.split();p=np.array(list(map(float,a[2:]))).reshape(4,3)
 poly_row(p,'known_clipped_adverse',False)
from collections import Counter
print(len(rows),Counter(r['family'] for r in rows),Counter(r['status'] for r in rows if r['type']=='edge'))
json.dump({'rows':rows},open('fixture.json','w'),separators=(',',':'),allow_nan=False)

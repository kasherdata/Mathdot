import math,random,struct,json
def f(x):return struct.unpack('<f',struct.pack('<f',x))[0]
rng=random.Random(381718)
rows=[]
for fam in ('ordinary','long-range','cluster-range','close','huge-constructor','tiny-near'):
 for j in range(300):
  if fam=='ordinary':n=10**rng.uniform(-1.3,.3);z=10**rng.uniform(2,4)
  elif fam=='long-range':n=10**rng.uniform(-4,-1);z=10**rng.uniform(4,9)
  elif fam=='cluster-range':n=10**rng.uniform(-3,-1);z=10**rng.uniform(3,7)
  elif fam=='close':n=10**rng.uniform(-3,6);z=n*(1+2**rng.randint(-20,-5))
  elif fam=='huge-constructor':n=2**rng.randint(45,80);z=n*2**rng.randint(1,30)
  else:n=2**rng.randint(-110,-80);z=2**rng.randint(-10,10)
  n=f(n);z=f(z)
  new=f(.0001 if fam=='cluster-range' else n*2**rng.randint(-3,1))
  if not 0<new<z:new=f(n*.5)
  rows.append(dict(fam=fam,kind='frustum' if j%2 else 'perspective',n=n,z=z,new=new))
# finite manually authored coefficients, exact represented far (including infinity) and extreme near adjustment product.
for j in range(300):
 A=f(-1-2.**rng.randint(-24,5));B=f(-2.**rng.randint(-110,120))
 repfar=B/(A+1) if A<-1 else math.inf
 new=f(min(2.**rng.randint(-100,120),repfar*.5))
 if new<=0:continue
 rows.append(dict(fam='manual',kind='manual',A=A,B=B,new=new))
# Explicit canonical boundary + unsupported conventions and near values.
for A,B,new,tag in [(-1,-.02,.1,'represented-infinite'),(-1.0000001192092896,-.02,.1,'near-far'),(-2,-4,4,'equal-far'),(-2,-4,5,'past-far'),(-2,-4,0,'zero-near'),(-2,-4,-1,'negative-near'),(1,.02,.1,'reversed'),(-.5,-.02,.1,'noncanonical'),(-1,0,.1,'zero-b'),(-33554432,-1,.1,'outside-derived-range')]:
 rows.append(dict(fam=tag,kind='manual',A=f(A),B=f(B),new=f(new)))
for kind in ('ortho','skew','nonfinite-near','nonfinite-matrix'):
 rows.append(dict(fam=kind,kind=kind,A=-2.0,B=-4.0,new=.1))
json.dump(rows,open('cases.json','w'))

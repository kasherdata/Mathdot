import math,random,struct,itertools
from fractions import Fraction
def f(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def bits(x):return struct.unpack('<I',struct.pack('<f',x))[0]
def det(m):
 (a,b,c),(d,e,f),(g,h,i)=m
 return a*e*i+b*f*g+c*d*h-c*e*g-b*d*i-a*f*h
def truth(t,p):
 a,b,c,d=[list(map(Fraction,v)) for v in t];p=list(map(Fraction,p))
 A=[[r[i]-a[i] for r in [b,c,d]] for i in range(3)];r=[p[i]-a[i] for i in range(3)]
 D=det(A)
 if D==0:return None
 w=[det([[r[i] if j==k else A[i][j] for j in range(3)] for i in range(3)])/D for k in range(3)]
 return [1-sum(w),*w]
def create(fam,rng):
 a=[rng.uniform(-10,10) for _ in range(3)]
 if fam=='world':a=[rng.choice((-1,1))*2.**rng.randint(12,22)+rng.randint(-8,8) for _ in range(3)]
 if fam=='collapsed':a=[2.**25]*3
 def v():return [rng.uniform(-1,1) for _ in range(3)]
 b=v();c=v();d=v()
 if fam in ('sliver','severe-sliver','collapsed'):
  h=2.**(-rng.randint(8,16) if fam=='sliver' else -rng.randint(18,24));d=[b[i]*.35+c[i]*.63+h*d[i] for i in range(3)]
 if fam=='axis-tiny':a=[0,0,0];b=[2.**-60,0,0];c=[0,2.**-60,0];d=[0,0,2.**-60]
 if fam=='axis-huge':a=[0,0,0];b=[2.**60,0,0];c=[0,2.**60,0];d=[0,0,2.**60]
 if fam=='degenerate':d=b[:]
 return [[f(x) for x in a]]+[[f(a[i]+r[i]) for i in range(3)] for r in [b,c,d]]
with open('cases.txt','w') as out:
 for seed in (32091,85401):
  rng=random.Random(seed)
  for fam in ('regular','world','sliver','severe-sliver','collapsed','axis-tiny','axis-huge','degenerate'):
   for j in range(100):
    t=create(fam,rng);print(fam,16,*[bits(x) for v in t for x in v],file=out)
    for k in range(16):
     if k%4==0:w=[rng.uniform(-.5,1.5) for _ in range(3)];w=[1-sum(w),*w]
     elif k%4==1:w=[0.,0.,0.,0.];w[rng.randrange(4)]=1.
     elif k%4==2:w=[0.,rng.random(),rng.random(),rng.random()];s=sum(w);w=[x/s for x in w]
     else:w=[rng.random() for _ in range(4)];s=sum(w);w=[x/s for x in w]
     p=[f(sum(w[z]*t[z][i] for z in range(4))) for i in range(3)]
     q=truth(t,p)
     print(*map(bits,p),int(q is not None),*([bits(float(x)) for x in q] if q is not None else [0]*4),file=out)

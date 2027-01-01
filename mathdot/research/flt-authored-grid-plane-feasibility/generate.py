import random,math,struct,itertools
from fractions import Fraction
def det(m):
 (a,b,c),(d,e,f),(g,h,i)=m
 return a*e*i+b*f*g+c*d*h-c*e*g-b*d*i-a*f*h
def fbits(x):return struct.unpack('<I',struct.pack('<f',x))[0]
def unf(u):return struct.unpack('<f',struct.pack('<I',u))[0]
def rounded(n,d):
 if not n:return 0
 q=Fraction(n,d);b=fbits(float(q));choices=[b-1,b,b+1];return min(choices,key=lambda x:(abs(Fraction(unf(x))-q),x&1))
def truth(p,i,j,k):
 rows=[p[i],p[j],p[k]];m=[r[:3] for r in rows];D=det(m)
 if abs(D)*256<2748779: return 0,0,0,0
 N=[det([[r[3] if c==axis else r[c] for c in range(3)] for r in rows]) for axis in range(3)]
 for n,r in enumerate(p):
  if n in (i,j,k):continue
  q=(sum(r[c]*N[c] for c in range(3))-r[3]*D)*(1 if D>0 else -1)
  if q*(1<<28)>2748779*abs(D):return 1,0,0,0
 return 2,*[rounded(v,D) for v in N]
def create(family,count,seed):
 rng=random.Random(seed)
 def unit():
  v=[rng.uniform(-1,1) for _ in range(3)];n=math.hypot(*v);return [round(x*1024/n) for x in v]
 p=[[1024,0,0,1024],[-1024,0,0,1024],[0,1024,0,1024],[0,-1024,0,1024],[0,0,1024,1024],[0,0,-1024,1024]]
 if family=='unbounded':p=p[:3]
 while len(p)<count:
  n=unit();d=rng.randint(512,2048)
  if family=='nearparallel':n=[1024,rng.randint(-4,4),rng.randint(-4,4)];d=rng.randint(1020,1028)
  if family=='duplicate':n,d=p[rng.randrange(len(p))][:3],p[rng.randrange(len(p))][3]
  if family=='redundant':d=rng.randint(2048,8192)
  if family=='inconsistent':d=rng.randint(-2000,512)
  if family=='unbounded':n=[abs(x) for x in n]
  if family=='thin':d=rng.randint(1,10)
  p.append([*n,d])
 if family=='inconsistent':p[1][3]=-2048
 rng.shuffle(p);return p
with open('planes.txt','w') as f,open('oracle.txt','w') as o:
 for family in ['ordinary','redundant','nearparallel','duplicate','inconsistent','unbounded','thin']:
  for count in (8,12,24,40):
   for seed in (39201,94503):
    p=create(family,count,seed)
    print(family,count,file=f)
    for r in p:print(*r,file=f)
    for i in range(count-1,-1,-1):
     for j in range(i-1,-1,-1):
      for k in range(j-1,-1,-1):print(*truth(p,i,j,k),file=o)

# Exact denominator and strict half-space boundary controls; orientation permutations.
with open('planes.txt','a') as f,open('oracle.txt','a') as o:
 def emit(family,p):
  n=len(p);print(family,n,file=f)
  for r in p: print(*r,file=f)
  for i in range(n-1,-1,-1):
   for j in range(i-1,-1,-1):
    for k in range(j-1,-1,-1): print(*truth(p,i,j,k),file=o)
 for x in (497,498):
  p=[[1024,1,0,0],[1,0,1,0],[x,-10,0,0]]
  for pp in itertools.permutations(p):emit('det-boundary',pp)
 for x in (-150,-149,-148):
  p=[[512,1,0,0],[0,512,1,0],[0,0,1024,1],[x,-249,10,0]]
  for pp in itertools.permutations(p[:3]):emit('halfspace-boundary',[*pp,p[3]])

 # Near-singular full-scale raw grid rows; redundant plane exact equality creates tight feasibility.
 rng=random.Random(183813)
 for z in range(150):
  n0=[1000,1000,1000]; n1=[999,1000,1001]; n2=[1000,989-rng.randint(0,10),1000]
  ds=[rng.randint(-8192,8192) for _ in range(3)]
  p=[[*n0,ds[0]],[*n1,ds[1]],[*n2,ds[2]],[*n0,ds[0]]]
  rng.shuffle(p);emit('near-singular-redundant',p)

 # Approximately unit raw normals on dyadic grid (still not exact normalized contract).
 for z in range(150):
  n0=[591,591,591]; n1=[590,591,592]; n2=[591,580-rng.randint(0,10),591]
  ds=[rng.randint(-8192,8192) for _ in range(3)]
  p=[[*n0,ds[0]],[*n1,ds[1]],[*n2,ds[2]],[*n0,ds[0]]]
  rng.shuffle(p);emit('near-unit-redundant',p)

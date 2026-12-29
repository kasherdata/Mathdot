import random,math,struct
from fractions import Fraction
def f(x):
 try:return struct.unpack('<f',struct.pack('<f',x))[0]
 except OverflowError:return math.copysign(math.inf,x)
def bits(x):return struct.unpack('<I',struct.pack('<f',x))[0]
def unf(x):return struct.unpack('<f',struct.pack('<I',x))[0]
def matdet(a):
 return a[0]*(a[4]*a[8]-a[5]*a[7])+a[1]*(a[5]*a[6]-a[3]*a[8])+a[2]*(a[3]*a[7]-a[4]*a[6])
def cof(a):return [a[4]*a[8]-a[5]*a[7],a[2]*a[7]-a[1]*a[8],a[1]*a[5]-a[2]*a[4],a[5]*a[6]-a[3]*a[8],a[0]*a[8]-a[2]*a[6],a[2]*a[3]-a[0]*a[5],a[3]*a[7]-a[4]*a[6],a[1]*a[6]-a[0]*a[7],a[0]*a[4]-a[1]*a[3]]
def nearest(q):
 if q==0:return 0
 b=bits(f(float(q)))
 if not math.isfinite(unf(b)):return b
 return min([x for x in (b-1,b,b+1)if 0<=x<2**32 and math.isfinite(unf(x))],key=lambda x:(abs(Fraction(unf(x))-q),x&1))
def oracle(a):
 t=list(map(Fraction,a));d=matdet(t)
 if d==0:return 0,[0]*9
 b=[nearest(x/d) for x in cof(t)]
 return (1 if all(math.isfinite(unf(x))for x in b) else 2),b
def gen(fam,r):
 a=[r.uniform(-1,1) for _ in range(9)]
 if fam=='ordinary':a=[a[i]+(1.5 if i%4==0 else 0.) for i in range(9)]
 if fam=='huge' or fam=='tiny':
  s=2**(r.randint(45,120) if fam=='huge' else r.randint(-120,-45));a=[s*x for x in a]
 if fam=='anisotropic':
  sc=[2.**r.randint(-115,115) for _ in range(3)];a=[a[i]*sc[i%3] for i in range(9)]
 if fam=='diag':
  a=[0.]*9
  for i in [0,4,8]:a[i]=r.choice((-1.,1.))*2.**r.randint(-126,126)
 if fam=='near-dependent':
  a[6:9]=[a[i]+a[i+3]+2.**r.randint(-24,-8)*r.uniform(-1,1) for i in range(3)]
 if fam=='singular':a[6:9]=a[:3]
 if fam=='unimodular':
  a=[1,0,0,0,1,0,0,0,1]
  for _ in range(100):
   i,j=r.sample(range(3),2);k=r.choice((-1,1))*r.randint(1,64);b=a[:]
   for c in range(3):b[3*i+c]+=k*b[3*j+c]
   if max(map(abs,b))<=2**24:a=b
   if max(map(abs,a))>=2**22:break
  assert matdet(a)==1
 if fam=='overflow-output':a=[2.**-149,0.,0.,0.,1.,0.,0.,0.,1.]
 return list(map(f,a))
with open('cases.txt','w') as o:
 for seed in (31081,731983):
  r=random.Random(seed)
  for fam in ('ordinary','huge','tiny','anisotropic','diag','near-dependent','singular','unimodular','overflow-output'):
   for i in range(500):
    a=gen(fam,r);s,b=oracle(a);print(fam,*map(bits,a),s,*b,file=o)

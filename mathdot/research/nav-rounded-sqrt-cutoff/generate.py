import random,math,struct
from fractions import Fraction
def f(x):
 try:return struct.unpack('<f',struct.pack('<f',x))[0]
 except OverflowError:return math.copysign(math.inf,x)
def bits(x):return struct.unpack('<I',struct.pack('<f',x))[0]
def unf(x):return struct.unpack('<f',struct.pack('<I',x))[0]
def cutoff(t):
 # exact rational midpoint square; largest accepted float on nonnegative squared lattice
 b=bits(t)
 if not math.isfinite(t) or t<=0:return None
 prev=unf(b-1);q=((Fraction(t)+Fraction(prev))/2)**2;inc=(b&1)!=0
 # binary search finite float bit patterns against exact rational q
 l,h=0,0x7f800000
 while h-l>1:
  m=(l+h)//2;v=Fraction(unf(m))
  if v<q or (v==q and inc):l=m
  else:h=m
 return l
def s2(a,b):
 x,y,z=[f(b[i]-a[i])for i in range(3)]
 return f(f(f(x*x)+f(y*y))+f(z*z))
r=random.Random(783917)
ts=[f(x)for x in [.01,.1,.15,.2,.3,.5,.7,1,1.1,2,3,5,10,100]]
with open('cases.txt','w') as o:
 for fam in ('ordinary','near-threshold','tied-rounded-length','wide','invalid'):
  for k in range(10000):
   a=[f(r.uniform(-20,20))for _ in range(3)];t=r.choice(ts)
   if fam=='ordinary':
    b=[f(a[i]+r.uniform(-2*t,2*t))for i in range(3)]
   elif fam=='near-threshold':
    v=[r.uniform(-1,1)for _ in range(3)];n=math.hypot(*v);d=t*(1+r.uniform(-2**-22,2**-22));b=[f(a[i]+d*v[i]/n)for i in range(3)]
   elif fam=='tied-rounded-length':
    b=[f(a[i]+r.uniform(-2,2))for i in range(3)];t=f(math.sqrt(s2(a,b)))
   elif fam=='wide':
    a=[f(r.uniform(-1,1)*2.**r.randint(-145,125))for _ in range(3)]
    b=[f(r.uniform(-1,1)*2.**r.randint(-145,125))for _ in range(3)]
    t=unf(r.randint(1,0x7f7fffff))
   else:
    b=[f(a[i]+r.uniform(-2,2))for i in range(3)]
    t=r.choice([0.,-1.,math.inf,-math.inf,math.nan])
    if k%7==0:b[k%3]=math.nan
    if k%11==0:a[k%3]=math.inf
   c=cutoff(t)
   print(fam,*map(bits,a+b+[t]),int(c is not None),c if c is not None else 0,file=o)

with open('cases.txt','a') as o:
 for a,b in [([0.,0.,0.],[-0.,0.,-0.]),([1e30,0,0],[-1e30,0,0]),([math.inf,0.,0.],[math.inf,0.,0.]),([math.nan,0.,0.],[0.,0.,0.])]:
  for t in (0.,-0.,-1.,math.inf,-math.inf,math.nan,1.,unf(1)):
   a=list(map(f,a));b=list(map(f,b));c=cutoff(t)
   print('sentinel-explicit',*map(bits,a+b+[t]),int(c is not None),c if c is not None else 0,file=o)

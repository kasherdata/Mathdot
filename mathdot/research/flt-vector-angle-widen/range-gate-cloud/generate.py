import random,struct,math,csv
def f(x): return struct.unpack('<f',struct.pack('<f',x))[0]
def bits(x): return struct.unpack('<I',struct.pack('<f',x))[0]
def exact_int(x):
 u=bits(x); e=(u>>23)&255; m=u&0x7fffff
 return (-1 if u>>31 else 1)*(((m|0x800000)<<(e-1)) if e else m)
def cross(a,b): return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def ref(a,b):
 a=list(map(exact_int,a));b=list(map(exact_int,b))
 c=cross(a,b);d=sum(x*y for x,y in zip(a,b))
 return f(math.atan2(math.hypot(*c),d))
def gen(seed):
 rng=random.Random(seed)
 def dir(): return [rng.uniform(-1,1) for _ in range(3)]
 for fam in ['ordinary','huge','tiny','mixed','near-parallel','near-antiparallel','wide-coordinate','subnormal','axis','unit','near-orthogonal','boundary']:
  for j in range(800):
   a=dir();b=dir();sa=sb=1
   if fam=='ordinary': sa=2.**rng.randint(-8,8);sb=2.**rng.randint(-8,8)
   if fam=='huge': sa=2.**rng.randint(65,126);sb=2.**rng.randint(65,126)
   if fam=='tiny': sa=2.**rng.randint(-126,-75);sb=2.**rng.randint(-126,-75)
   if fam=='mixed': sa=2.**rng.randint(-148,126);sb=2.**rng.randint(-148,126)
   if fam in ('near-parallel','near-antiparallel'):
    b=[(x if fam=='near-parallel' else -x)+2.**rng.randint(-35,-12)*rng.uniform(-1,1) for x in a]
    sa=2.**rng.randint(-140,125);sb=2.**rng.randint(-140,125)
   if fam=='wide-coordinate':
    a=[x*2.**rng.randint(-148,126) for x in a];b=[x*2.**rng.randint(-148,126) for x in b]
   if fam=='subnormal': sa=2.**rng.randint(-149,-127);sb=2.**rng.randint(-149,-127)
   if fam=='unit': a=[x/math.hypot(*a) for x in a];b=[x/math.hypot(*b) for x in b]
   if fam=='near-orthogonal':
    b=cross(a,b);b=[x+2.**rng.randint(-35,-15)*rng.uniform(-1,1) for x in b];sa=2.**rng.randint(-80,80);sb=2.**rng.randint(-80,80)
   if fam=='boundary':
    a=[rng.choice((-1,1))*2.**rng.randint(-10,32) for _ in range(3)];b=[rng.choice((-1,1))*2.**rng.randint(-10,32) for _ in range(3)]
   if fam=='axis': a=[1,0,0];b=[1,2.**rng.randint(-149,-1),0];sa=2.**rng.randint(-30,30)
   a=[f(x*sa) for x in a];b=[f(x*sb) for x in b]
   if any(a) and any(b): yield [fam,*map(bits,a+b),bits(ref(a,b))]
with open('cases.csv','w',newline='') as o:
 w=csv.writer(o)
 for seed in (395883,984531): w.writerows(gen(seed))
 # Deliberate ordinary-product cancellation with nonzero surviving cross, accepted by post-result gate.
 u=2.**-23
 a=[f(1+u),1.,0.];b=[1.,f(1-u),2.**-50]
 w.writerow(['cancellation-control',*map(bits,a+b),bits(ref(a,b))])
 # malformed/degenerate controls; reference not defined, compare actual baseline behavior to candidate fallback
 for a,b in [([0.,0.,0.],[1,2,3]),([-0.,0.,-0.],[-1,2,-3]),([-0.,-0.,-0.],[1,1,1]),([0.,0.,0.],[0.,0.,0.]),([math.inf,0.,0.],[1,2,3]),([math.nan,1,0.],[1,2,3]),([1,2,3],[-math.inf,0,0]),([0,0,0],[math.nan,0,0])]:
  w.writerow(['control',*map(bits,a+b),0])

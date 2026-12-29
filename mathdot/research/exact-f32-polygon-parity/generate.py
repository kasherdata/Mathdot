import math,random,struct
def f(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def bits(x):return struct.unpack('<I',struct.pack('<f',x))[0]
def intf(x):
 u=bits(x);e=(u>>23)&255;m=u&0x7fffff
 return (-1 if u>>31 else 1)*(((m|0x800000)<<(e-1)) if e else m)
def ref(poly,p):
 if len(poly)<3:return False
 p=tuple(map(intf,p));poly=[tuple(map(intf,v)) for v in poly];crossings=0
 for i,a in enumerate(poly):
  b=poly[(i+1)%len(poly)]
  dx=b[0]-a[0];dy=b[1]-a[1];px=p[0]-a[0];py=p[1]-a[1]
  if dx*py==dy*px and min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1]):return True
  if (a[1]>p[1])!=(b[1]>p[1]):
   # independent rational inequality after orient-free cross multiplication, using upward ordering
   low,high=(a,b) if a[1]<b[1] else (b,a)
   if (low[0]-p[0])*(high[1]-low[1])+(high[0]-low[0])*(p[1]-low[1])>0:crossings+=1
 return bool(crossings%2)
def poly(fam,rng):
 if fam=='square':p=[(-1,-1),(1,-1),(1,1),(-1,1)]
 elif fam=='concave':p=[(-1,-1),(1,-1),(1,0),(0,0),(0,1),(-1,1)]
 elif fam=='thin':p=[(-1,-2.**-18),(1,-2.**-18),(1,2.**-18),(-1,2.**-18)]
 elif fam=='bowtie':p=[(-1,-1),(1,1),(-1,1),(1,-1)]
 elif fam=='repeat':p=[(-1,-1),(1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]
 elif fam=='degenerate':p=[(-1,0),(0,0),(1,0)]
 elif fam=='extreme':p=[(0,0),(2.**100,2.**100),(2.**-100,2.**-100*1.5)]
 else:
  n=rng.randint(4,24);p=[]
  for i in range(n):
   t=2*math.pi*i/n;r=rng.uniform(.25,1.)
   p.append((r*math.cos(t),r*math.sin(t)))
 scale=1.;ox=oy=0.
 if fam=='tiny':scale=2.**rng.randint(-100,-50)
 if fam=='huge':scale=2.**rng.randint(50,100)
 if fam=='translated':ox=rng.choice((-1,1))*2.**rng.randint(12,24);oy=rng.choice((-1,1))*2.**rng.randint(12,24);scale=2.**rng.randint(2,7)
 if fam=='random':scale=2.**rng.randint(-10,10)
 if fam=='near-boundary':scale=2.**rng.randint(-10,10)
 if rng.random()<.5:p=p[::-1]
 return [(f(x*scale+ox),f(y*scale+oy)) for x,y in p],scale,ox,oy
with open('cases.txt','w') as o:
 for seed in (32679,98312):
  rng=random.Random(seed)
  for fam in ('square','concave','thin','tiny','huge','translated','random','near-boundary','repeat','bowtie','degenerate','extreme'):
   for j in range(100):
    p,s,ox,oy=poly(fam,rng);print(fam,len(p),16,*[bits(x) for v in p for x in v],file=o)
    for k in range(16):
     if k%4==0:q=p[rng.randrange(len(p))]
     elif k%4==1:
      a=p[rng.randrange(len(p))];b=p[(p.index(a)+1)%len(p)];q=(f((a[0]+b[0])/2),f((a[1]+b[1])/2))
     elif k%4==2:
      a=p[rng.randrange(len(p))];b=p[(p.index(a)+1)%len(p)];d=2.**rng.randint(-25,-10);q=(f((a[0]+b[0])/2+d*s*rng.uniform(-1,1)),f((a[1]+b[1])/2+d*s*rng.uniform(-1,1)))
     else:q=(f(ox+s*rng.uniform(-1.4,1.4)),f(oy+s*rng.uniform(-1.4,1.4)))
     print(*map(bits,q),int(ref(p,q)),file=o)

import numpy as np,struct,math,sys,random
rng=np.random.default_rng(81437965);py=random.Random(6298623)
def f32bits(x):
    return int(np.float32(x).view(np.uint32))
def bitsf(u):
    return struct.unpack('<f',struct.pack('<I',int(u)))[0]
def exact(u):
    e=(u>>23)&255;m=u&0x7fffff
    return (-1 if u>>31 else 1)*(((m|0x800000)<<(e-1)) if e else m)
def ref(v):
    a=list(map(exact,v[:3]));b=list(map(exact,v[3:]));c=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];d=sum(x*y for x,y in zip(a,b))
    return f32bits(math.atan2(math.hypot(*c),d))
def finite(u):return (u&0x7f800000)!=0x7f800000
def zero(a):return all((u&0x7fffffff)==0 for u in a)
def row(out,tag,v):
    v=[int(x) for x in v]
    unsupported=not all(map(finite,v)) or zero(v[:3]) or zero(v[3:])
    out.write(struct.pack('<8I',*v,0 if unsupported else ref(v),tag if not unsupported else 99))
with open(sys.argv[1],'wb') as out:
    # broad random finite raw bit patterns, independent exponents/signs/mantissas
    for j in range(180000):
        v=rng.integers(0,2**32,size=6,dtype=np.uint32)
        if all(map(finite,map(int,v))):row(out,0,v)
    # near-parallel/antiparallel, ordinary and wide: one/few input ulps rather than analytic decimal epsilon
    for j in range(72000):
        a=rng.uniform(-2,2,3);sa=2.**int(rng.choice([-120,-65,-32,-12,0,12,32,65,120]));sb=2.**int(rng.choice([-120,-65,-32,-12,0,12,32,65,120]))
        aa=np.array(a*sa,np.float32);bb=np.array(a*sb*(1 if j%2 else -1),np.float32)
        for k in rng.choice(3,size=1+j%3,replace=False):
            for q in range(1+j%5):bb[k]=np.nextafter(bb[k],np.float32(np.inf if (j+k)%2 else -np.inf),dtype=np.float32)
        row(out,1,list(aa.view(np.uint32))+list(bb.view(np.uint32)))
    # known exact cross products close to F32 normal/squared-normal transitions
    for j in range(36000):
        ea=int(rng.integers(-100,100));eb=int(rng.integers(-100,100));ec=int(rng.integers(-100,100))
        a=np.array([2.**ea,2.**eb if j%2 else 0.,0.],np.float32)
        b=np.array([2.**ec,2.**(int(rng.integers(-149,125))),0.],np.float32)
        if j%3==0:b[1]=np.nextafter(np.float32(math.ldexp(float(a[1]),ec-ea)),np.float32(np.inf),dtype=np.float32)
        row(out,2,list(a.view(np.uint32))+list(b.view(np.uint32)))
    # exact product cancellation; scaled pair with controlled one surviving cross component
    for ea in range(-120,121,2):
      for eb in range(-120,121,2):
       for e in [-149,-120,-70,-50,-24,-10,0]:
        eps=2.**-23
        a=[(1+eps)*2.**ea,2.**ea,0.]
        b=[2.**eb,(1-eps)*2.**eb,2.**(eb+e)]
        row(out,3,list(map(f32bits,a+b)))
    # ordinary complete cancellation witness: same scale, two components, no surviving third cross
    row(out,4,list(map(f32bits,[1+2**-23,1,0,1,1-2**-23,0])))
    # signed zero exhaustive with sign patterns and nonzero / all-zero counterpart
    choices=[0x00000000,0x80000000];vals=[f32bits(x) for x in [-3.,-1.,1.,3.]]+choices
    import itertools
    for a in itertools.product(choices,repeat=3):
      for b in itertools.product(vals,repeat=3):
        row(out,99,a+b);row(out,99,b+a)
    # NaN payload/Inf controls, signed quiet and signaling NaNs, mixed finite
    pool=[0,0x80000000,0x3f800000,0xbf800000,0x7f800000,0xff800000,0x7fc00000,0x7fc23456,0xffc54321,0x7f800001,0xff812345,0x7f7fffff,0x00800000,1]
    for j in range(72000):
        a=[py.choice(pool) for k in range(6)];row(out,99,a)

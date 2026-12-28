import struct, math, itertools, random, json, sys
from fractions import Fraction as F
from pathlib import Path
perms=list(itertools.permutations(range(3)))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm2(a): return dot(a,a)
def f32(x): return struct.unpack('<f',struct.pack('<f',float(x)))[0]
def sqrtf(x):
 if x==0:return 0.0
 x=F(x); k=x.numerator.bit_length()-x.denominator.bit_length(); k-=k%2
 y=x/F(2)**k
 return math.ldexp(math.sqrt(float(y)),k//2)
def feature(v,q):
 a=v[0]; u=sub(v[1],a); w=sub(v[2],a); n=cross(u,w); det=norm2(n)
 if det==0: return 'degenerate'
 r=sub(q,a)
 if dot(n,r)!=0: return 'uncertain_off_plane'
 s=dot(cross(r,w),n)/det; t=dot(cross(u,r),n)/det; z=1-s-t
 if min(s,t,z)<0: return 'uncertain_outside'
 zero=sum(k==0 for k in (z,s,t))
 return 'vertex' if zero>=2 else 'edge' if zero==1 else 'face'
def exact(flat):
 ratios=[v.as_integer_ratio() for v in flat]; base=max(d for _,d in ratios)
 ints=[n*(base//d) for n,d in ratios]; A,B,C,P=[tuple(ints[i:i+3]) for i in range(0,12,3)]; V=(A,B,C)
 best=None
 def offer(q,d):
  nonlocal best
  assert d>0
  qd=tuple(q[i]-P[i]*d for i in range(3)); num=norm2(qd); den=d*d
  if best is None or num*best[1]<best[0]*den: best=(num,den,tuple(q),d)
 u=sub(B,A); w=sub(C,A); p=sub(P,A); uu=dot(u,u); uw=dot(u,w); ww=dot(w,w); up=dot(u,p); wp=dot(w,p); det=uu*ww-uw*uw
 assert det==norm2(cross(u,w)) and det>=0
 if det>0:
  s=ww*up-uw*wp; t=uu*wp-uw*up
  if s>=0 and t>=0 and s+t<=det: offer(tuple(A[i]*det+s*u[i]+t*w[i] for i in range(3)),det)
 for i in range(3):
  a=V[i]; b=V[(i+1)%3]; e=sub(b,a); d=norm2(e); k=dot(sub(P,a),e)
  if d==0 or k<=0: offer(a,1)
  elif k>=d: offer(b,1)
  else: offer(tuple(a[j]*d+k*e[j] for j in range(3)),d)
 num,den,q,qd=best; q=tuple(F(x,qd*base) for x in q); vf=tuple(tuple(F(x,base) for x in v) for v in V); pf=tuple(F(x,base) for x in P)
 d2=F(num,den*base*base); assert norm2(sub(pf,q))==d2
 label=feature(vf,q); assert not label.startswith('uncertain')
 edge2=max(norm2(sub(vf[i],vf[(i+1)%3])) for i in range(3))
 return d2,q,label,vf,pf,edge2

def generate(binpath,metapath):
 base=[]
 def add(family,v,p):base.append((family,[tuple(x) for x in v],tuple(p)))
 for p in [(.2,.2,.7),(1.,1.,0.),(-.4,.2,0.),(0.,0.,0.),(.5,0.,0.),(.25,.25,0.)]: add('normal',[(0,0,0),(1,0,0),(0,1,0)],p)
 add('all_coincident',[(2,3,4)]*3,(0,0,0)); add('repeated_vertex',[(0,0,0),(1,0,0),(1,0,0)],(.4,.2,.1)); add('collinear',[(0,0,0),(1,2,3),(2,4,6)],(.2,.3,.4)); add('collinear_reversed',[(0,0,0),(-1,0,0),(2,0,0)],(.4,2,0))
 for k in [8,10,11,12,13,16,24,40,60,80,100,120,145]:
  h=2.**-k
  for p in [(.75,h/4,1.),(.75,h/4,0.),(.75,-h/4,h),(.999999,h/2,h/10)]:add('thin_axis',[(0,0,0),(1,0,0),(1,h,0)],p)
 for k in [18,20,22,23,24,25,27,30]:
  h=2.**k
  for p in [(h/2,h/2+.5,1.),(h-2,h-1,0.)]:add('thin_diagonal',[(0,0,0),(h,h,0),(h,h+1,0)],p)
 for k in [-145,-120,-100,-80,-60,-30,0,30,60,80,100,120]:
  h=2.**k;add('scaled_normal',[(0,0,0),(h,0,0),(0,h,0)],(h/4,h/4,h));add('scaled_thin',[(0,0,0),(h,0,0),(h,h*2.**-16,0)],(.75*h,h*2.**-18,h))
 for k in [23,24,25,27,30]:
  h=2.**k;add('float32_precision_loss',[(h,-h,h),(h+1,-h,h),(h,-h+1,h)],(h+.25,-h+.25,h+1))
 add('native_overflow_edges',[(-2.**127,0,0),(2.**127,0,0),(0,2.**126,0)],(0,0,2.**126))
 rng=random.Random(0xBAD532)
 for i in range(120):
  k=rng.randint(-90,90); scale=2.**k; off=2.**rng.randint(0,27) if i%3==0 else 0.
  def sample():return tuple((rng.randint(-1000,1000)+off*(-1 if j==1 else 1))*scale for j in range(3))
  add('random_normal', [sample(),sample(),sample()],sample())
 meta=[]; buf=bytearray()
 for i,(family,V,P) in enumerate(base):
  for perm in perms:
   intended=tuple(y for j in perm for y in V[j])+P; flat=tuple(f32(z) for z in intended); assert all(math.isfinite(z) for z in flat)
   meta.append(dict(base=i,family=family,perm=perm,precision_lost=any(x!=y for x,y in zip(intended,flat))))
   buf.extend(struct.pack('<12f',*flat))
 with Path(binpath).open('xb') as f:f.write(struct.pack('<I',len(meta))+buf)
 with Path(metapath).open('x') as f:json.dump(meta,f,indent=2)
 print(len(meta),'records',len(base),'base cases')

def evaluate(binpath,metapath,nativepath,reportpath):
 data=Path(binpath).read_bytes(); count,=struct.unpack_from('<I',data); assert len(data)==4+48*count
 meta=json.loads(Path(metapath).read_text()); assert len(meta)==count
 native=Path(nativepath).read_bytes(); bits,nn=struct.unpack_from('<II',native);assert bits==32 and nn==count and len(native)==8+32*count
 groups={}; refs={}; spread={}; worst=[]
 for i,(flat,nr,m) in enumerate(zip(struct.iter_unpack('<12f',data[4:]),struct.iter_unpack('<4d',native[8:]),meta)):
  d2,q,label,vf,pf,edge2=exact(flat); key=m['base']; old=refs.setdefault(key,(d2,q));assert old==(d2,q),'oracle permutation mismatch'
  g=groups.setdefault(m['family'],dict(n=0,precision_lost=0,oracle_degenerate=0,nonfinite_point=0,nonfinite_native_distance=0,geometric_feature_difference=0,feature_uncertain=0,below_true_minimum=0,max_scalar_absolute=0.,max_scalar_scaled=0.,max_scalar_relative=0.,max_point_scaled=0.,max_native_real_distance_scaled=0.,scalar_scaled_over_1e5=0,point_scaled_over_1e5=0,zero_distance_nonzero=0))
  g['n']+=1;g['precision_lost']+=m['precision_lost'];g['oracle_degenerate']+=label=='degenerate';g['nonfinite_native_distance']+=not math.isfinite(nr[3])
  actual=sqrtf(d2); scale=max(sqrtf(edge2),actual,2.**-149)
  if math.isfinite(nr[3]):g['max_native_real_distance_scaled']=max(g['max_native_real_distance_scaled'],abs(nr[3]-actual)/scale)
  if not all(math.isfinite(z) for z in nr[:3]):
   g['nonfinite_point']+=1
   if len(worst)<20:worst.append(dict(index=i,**m,kind='nonfinite',oracle_distance=actual,oracle_point=[float(z) for z in q]))
   continue
  nq=tuple(F.from_float(z) for z in nr[:3]); nd2=norm2(sub(nq,pf)); nd=sqrtf(nd2); pe=sqrtf(norm2(sub(nq,q))); de=abs(nd-actual)
  g['below_true_minimum']+=nd2<d2;g['max_scalar_absolute']=max(g['max_scalar_absolute'],de);g['max_scalar_scaled']=max(g['max_scalar_scaled'],de/scale);g['max_point_scaled']=max(g['max_point_scaled'],pe/scale);g['scalar_scaled_over_1e5']+=de/scale>1e-5;g['point_scaled_over_1e5']+=pe/scale>1e-5
  if actual>0:g['max_scalar_relative']=max(g['max_scalar_relative'],de/actual)
  else:g['zero_distance_nonzero']+=nd2!=0
  nf=feature(vf,nq)
  if nf.startswith('uncertain') or nf=='degenerate':g['feature_uncertain']+=1
  else:g['geometric_feature_difference']+=nf!=label
  spread.setdefault(key,[]).append(nd/scale)
  if pe/scale>1e-3 and len(worst)<20:worst.append(dict(index=i,**m,kind='point_error',oracle_distance=actual,oracle_point=[float(z) for z in q],native_point=nr[:3],scalar_scaled=de/scale,point_scaled=pe/scale,oracle_feature=label,returned_geometric_feature=nf))
 result=dict(real_bits=bits,records=count,exact_permutation_base_cases=len(refs),max_finite_permutation_distance_spread=max((max(v)-min(v) for v in spread.values()),default=0.0),groups=groups,witnesses=worst,note='Feature comparison refers only to the exact geometry of the returned binary32 point when feasible; native branch is not exposed.')
 with Path(reportpath).open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
 print(json.dumps(result,indent=2,allow_nan=False))

if __name__=='__main__':
 if sys.argv[1]=='generate':generate(*sys.argv[2:])
 elif sys.argv[1]=='evaluate':evaluate(*sys.argv[2:])
 else:raise SystemExit('generate/evaluate')

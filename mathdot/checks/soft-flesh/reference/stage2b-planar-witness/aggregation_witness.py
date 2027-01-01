"""Same-owner conservative Q1 boundary-node aggregation, neutral hemisphere only."""
import math, json,time
from fractions import Fraction as F
from targeted_cut_witness import clipped_lumps,R, CENTERS,RHO,HOLDER_R,AREA,VOLUME,KS
FLOOR=1e-9
def cross(a,b,c):
 return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def hull(points):
 pts=sorted(set(points)); lo=[];hi=[]
 for p in pts:
  while len(lo)>=2 and cross(lo[-2],lo[-1],p)<=0: lo.pop()
  lo.append(p)
 for p in reversed(pts):
  while len(hi)>=2 and cross(hi[-2],hi[-1],p)<=0:hi.pop()
  hi.append(p)
 return lo[:-1]+hi[:-1]
def represent(p,points):
 H=hull(points)
 if len(H)<3:return None,{'reason':'degenerate candidate hull'}
 for a,b in zip(H,H[1:]+H[:1]):
  if cross(a,b,p)<0:
   assert min(cross(a,b,q) for q in points)>=0
   return None,{'reason':'outside convex hull','edge':[a,b],'signed_integer_cross':cross(a,b,p)}
 for a,b,c in zip([H[0]]*(len(H)-2),H[1:-1],H[2:]):
  d=cross(a,b,c)
  w=[F(cross(b,c,p),d),F(cross(c,a,p),d),F(cross(a,b,p),d)]
  if min(w)>=0:
   out=dict((q,v) for q,v in zip((a,b,c),w) if v)
   assert sum(out.values())==1
   assert all(sum(v*q[i] for q,v in out.items())==p[i] for i in (0,1))
   return out,None
 raise AssertionError('inside hull without exact rational triangle')
def moments(weights,h,shift):
 return [math.fsum(weights.values()),*[math.fsum(v*(shift[i]+k[i]*h) for k,v in weights.items()) for i in (0,1)]]
def run(h,shift,cen):
 A,V,info=clipped_lumps(cen,h,shift,16);assert info['refused'] is None
 m={k:RHO*V[k+(0,)] for k in A}; tiny=sorted(k for k in A if m[k]<FLOOR)
 # Receivers: same pad, plane z=0, positive mass & area, and physical holder disk.
 # No receiver from firm-side or the other pad. Convexity ensures segments/triangles
 # stay within holder. Existing nodal coordinates outside physical pad but within holder
 # are legal because their Q1 support intersects pad; they cannot be treated as point samples.
 inside=lambda k: math.hypot(shift[0]+h*k[0],shift[1]+h*k[1])<=HOLDER_R
 survivors={k for k in A if k not in tiny and inside(k)}
 assert all(inside(k) for k in A)
 maps={}; refusals={}; unrestricted={};strict_pad={}
 for k in tiny:
  global_map,gerr=represent(k,survivors)
  if global_map is None:
   refusals[str(k)]=gerr
  else:
   # A local 2-cell Chebyshev cap avoids nonlocal DOF coupling.
   local={q for q in survivors if max(abs(k[i]-q[i]) for i in (0,1))<=2}
   local_map,lerr=represent(k,local)
   if local_map is None:refusals[str(k)]=lerr
   else:maps[k]=local_map
   unrestricted[str(k)]={str(q):str(w) for q,w in global_map.items()}
  # Strong alternative: all receivers physically inside disk of pad as well.
  stricter={q for q in survivors if math.hypot(shift[0]+h*q[0]-cen[0],shift[1]+h*q[1]-cen[1])<=R}
  strict_pad[str(k)]=represent(k,stricter)[0] is not None
 def distribute(a):
  new=dict(a)
  for k,mp in maps.items():
   v=new.pop(k)
   for q,w in mp.items():new[q]+=v*float(w)
  assert all(v>0 for v in new.values())
  return new
 an=distribute(A);mn=distribute(m)
 errors={}
 for name,b,n in [('area',A,an),('boundary_mass',m,mn)]:
  b0=moments(b,h,shift);n0=moments(n,h,shift)
  errors[name]=[v-u for v,u in zip(n0,b0)]
  assert abs(errors[name][0])<=1e-14*b0[0]
  assert max(map(abs,errors[name][1:]))<=1e-14*b0[0]*HOLDER_R
 return dict(h=h,shift=shift,center=cen,tiny=len(tiny),admitted=len(maps),refused=len(refusals),
  refused_examples=refusals,global_representable=len(unrestricted),global_maps=unrestricted,
  strictly_inside_pad_representable=sum(strict_pad.values()),remaining_tiny=sum(v<FLOOR for v in mn.values()),
  mapped_tiny_mass_kg=math.fsum(m[k] for k in maps),mapped_tiny_area_m2=math.fsum(A[k] for k in maps),
  maps={str(k):{str(q):str(w) for q,w in v.items()} for k,v in maps.items()},separate_mass_area_moment_errors=errors,
  full_volume_mass_total_kg=RHO*math.fsum(V.values()),full_volume_mass_change_kg=math.fsum(mn.values())-math.fsum(m.values()))
if __name__=='__main__':
 t=time.perf_counter();results=[]
 for h in (.0252,.0126,.0084,.0063):
  for shift in ((0.,0.,0.),(.37*h,.21*h,0.)):
   for cen in CENTERS:results.append(run(h,shift,cen))
 # independent exact affine positive point mapping when interior; extreme failure even nonlocal
 assert represent((1,1),{(0,0),(2,0),(0,2),(2,2)})[0] is not None
 assert represent((3,1),{(0,0),(2,0),(0,2),(2,2)})[0] is None
 print(json.dumps(dict(scope='offline only, exact rational hull weights; float64 mass/area integration and sums',cases=results,seconds=time.perf_counter()-t),indent=2))

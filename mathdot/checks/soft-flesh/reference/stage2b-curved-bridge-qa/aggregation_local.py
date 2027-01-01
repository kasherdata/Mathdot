"""Postprocess existing aggregation-bound-results.json to local cell bounds."""
import json,math,itertools,argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);args=p.parse_args()
cases=json.loads(args.source.read_text());R=.065
def product_bound(w,cap):
 if cap<=0:return 0.
 lo,hi=0.,1.
 for _ in range(80):
  t=(lo+hi)/2
  if sum(min(t,a) for a in w)>cap:hi=t
  else:lo=t
 return min(1.,math.prod(min(1.,hi/a) if a>0 else 1 for a in w)+1e-14)
for a in cases:
 h=a['h'];c=(*a['center'],0.);sh=a['shift'];bycell={}
 for q in a['maps']:
  k=q['node'];p1=[h*k[i]+sh[i] for i in range(3)];r=math.dist(p1,c)
  w=[abs(x-y)/r for x,y in zip(p1,c)] if r>0 else [0,0,0]
  cap=sum(w)-(r-R)/h
  gb=math.sqrt(sum((product_bound([w[j] for j in range(3) if j!=i],cap)/h)**2 for i in range(3))) if r>R else math.sqrt(3)/h
  for off in itertools.product((0,1),repeat=3):
   v=tuple(k[i]-off[i] for i in range(3))
   if v[2]<0:continue
   lo=[h*v[i]+sh[i] for i in range(3)];hi=[x+h for x in lo]
   d2=sum(max(l-x,x-u,0.)**2 for l,u,x in zip(lo,hi,c))
   if d2>=R*R:continue
   b=bycell.setdefault(v,[0.,0.]);b[0]+=q["affine_grad1_displacement_bound_m"];b[1]+=q['distance']*gb
 a['local_position_bound_grad1_m']=max((x[0] for x in bycell.values()),default=0.)
 a['local_gradient_error_bound_grad1']=max((x[1] for x in bycell.values()),default=0.)
args.output.write_text(json.dumps(cases,indent=2))

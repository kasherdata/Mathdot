"""Approximate positive parent-map guard, exact total mass/no mass floor; no solver proof."""
import json,sys,math,itertools
from pathlib import Path
base=Path(__file__).resolve().parents[1]
for dependency_dir in ('neutral-stage2b-offline','stage2b-planar-witness'):
    if (base/dependency_dir/'targeted_cut_witness.py').exists():
        sys.path.insert(0,str(base/dependency_dir));break
from targeted_cut_witness import clipped_lumps,R,CENTERS,RHO,AREA,VOLUME
FLOOR=1e-9
def hat_bound(p,c,h):
    r=math.dist(p,c)
    if r<=R:return 1.
    ww=[abs(a-b)/r for a,b in zip(p,c)]
    cap=sum(ww)-(r-R)/h
    if cap<=0:return 0.
    lo,hi=0.,1.
    for _ in range(80):
       t=(lo+hi)*.5
       if sum(min(t,w) for w in ww)>cap:hi=t
       else:lo=t
    # hi is outward monotone bracket, larger product is safe except FP rounding.
    return min(1.,math.prod(min(1.,hi/w) if w else 1. for w in ww)+1e-14)
def run(h,shift,cen):
 A,V,inf=clipped_lumps(cen,h,shift,16);assert not inf['refused']
 c=(*cen,0.)
 m={k:RHO*v for k,v in V.items()}
 tiny=[k for k,v in m.items() if v<FLOOR]
 survivors=set(m)-set(tiny)
 def world(k):return tuple(k[i]*h+shift[i] for i in range(3))
 maps=[];unmapped=[]
 for k in tiny:
   # at boundary, do not mix z; choose non-tiny inside actual analytic disk, same pad.
   # in bulk, choose inside hemisphere survivor, local <=2-cell chebyshev distance.
   q=[p for p in survivors if (k[2]!=0 or p[2]==0) and math.dist(world(p),c)<=R and max(abs(i-j) for i,j in zip(k,p))<=2]
   if not q:unmapped.append(k);continue
   p=min(q,key=lambda p:(math.dist(world(k),world(p)),p))
   d=math.dist(world(k),world(p))
   b=hat_bound(world(k),c,h)
   maps.append(dict(node=k,parent=p,mass=m[k],area=A.get(k[:2],0.) if k[2]==0 else 0.,distance=d,bound=b,affine_grad1_displacement_bound_m=b*d))
 # for any physical point <=8 hats, global conservative sum
 total_m=sum(m.values())
 return dict(h=h,shift=shift,center=cen,volume_nodes=len(m),tiny_full=len(tiny),tiny_base=sum(k[2]==0 for k in tiny),mapped=len(maps),unmapped=unmapped,total_tiny_mass=sum(x['mass'] for x in maps),mass_COM_shift_bound_m=sum(x['mass']*x['distance'] for x in maps)/total_m,base_area_center_shift_bound_m=sum(x['area']*x['distance'] for x in maps)/sum(A.values()),surface_position_error_bound_grad1_m=sum(x['affine_grad1_displacement_bound_m'] for x in maps),max_hat_bound=max([x['bound'] for x in maps],default=0.),max_parent_distance=max([x['distance'] for x in maps],default=0.),maps=maps)
if __name__=='__main__':
 cases=[run(h,sh,c) for h in (.0252,.0126,.0084,.0063) for sh in ((0.,0.,0.),(.37*h,.21*h,0.)) for c in CENTERS]
 print(json.dumps(cases,indent=2))

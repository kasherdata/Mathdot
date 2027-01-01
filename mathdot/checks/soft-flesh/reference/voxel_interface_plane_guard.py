#!/usr/bin/env python3
'''Neutral voxel support inference QA. Ordinary oriented grid faces compared
with a six-chart separating-plane linear feasibility/uncertainty guard.
A finite consistent point-label plane is NOT a certificate of continuous
support curvature; specifically measure curved/corner false admission.
'''
import numpy as np,math,json
from scipy.optimize import linprog
from collections import defaultdict

def unit(x):return x/np.linalg.norm(x)
def angle(a,b):return math.degrees(math.acos(float(np.clip(a@b,-1,1))))
def face_normal(shape,labels):
 z=labels.reshape(shape);g=[]
 for i in range(3):
  d=np.diff(z.astype(float),axis=i);g.append(float(d.sum()))
 g=np.asarray(g)
 return unit(g) if np.linalg.norm(g)>0 else None

def charts(p,y,est):
 if est is None:return None
 # For every possible sign of the largest absolute normal component,
 # represent the plane using n_axis=±1 and remaining entries in [-1,1].
 # A actual consistent plane must belong to at least one chart.
 feasible=[];bounds=[];worst=0.
 for k in range(3):
  other=[i for i in range(3) if i!=k]
  for sign in [-1.,1.]:
   A=-y[:,None]*np.column_stack([p[:,other],np.ones(len(p))]);b=y*sign*p[:,k]
   bd=[(-1,1),(-1,1),(None,None)]
   z=linprog([0.,0.,0.],A_ub=A,b_ub=b,bounds=bd,method='highs')
   if not z.success:
    if z.status!=2:return None # numerical/unknown, never claim clear
    continue
   lo=[];hi=[]
   for j in range(2):
    c=np.zeros(3);c[j]=1;mn=linprog(c,A_ub=A,b_ub=b,bounds=bd,method='highs');mx=linprog(-c,A_ub=A,b_ub=b,bounds=bd,method='highs')
    if not mn.success or not mx.success:return None
    lo.append(float(mn.x[j]));hi.append(float(mx.x[j]))
   center=np.zeros(3);center[k]=sign;center[other]=[.5*(lo[i]+hi[i]) for i in range(2)]
   n=unit(center);half=0.5*np.linalg.norm(np.array(hi)-lo)
   # ||normalize(v)-normalize(w)|| <=2||v-w||/min(||v||,||w||).
   # All unnormalized vectors in chart have norm>=1. Therefore cone
   # half-angle bound 2asin(half), plus angle of its center to est.
   bound=min(180.,angle(n,est)+math.degrees(2*math.asin(min(1.,half))))
   worst=max(worst,bound);feasible.append((k,sign));bounds.append((k,sign,lo,hi))
 return {'feasible_charts':feasible,'bounds':bounds,'angle_bound_deg':worst if feasible else None,'gate':bool(feasible and worst<=5.)}

def run():
 rng=np.random.default_rng(20270101);records=[]
 for shape_kind in ['plane','cylinder_2','cylinder_8','cylinder_32','corner']:
  for radius_grid in [2,3,4]:
   shape=(2*radius_grid+1,)*3;grid=np.stack(np.meshgrid(*[np.arange(-radius_grid,radius_grid+1)]*3,indexing='ij'),axis=-1).reshape(-1,3).astype(float)
   for j in range(24):
    n=unit(rng.normal(size=3));a=unit(np.cross(n,rng.normal(size=3)));b=unit(np.cross(n,a));phase=rng.uniform(-.5,.5,3);p=grid+phase
    if shape_kind=='plane':d=p@n
    elif shape_kind.startswith('cylinder'):
     R=float(shape_kind.split('_')[1]);q=p+R*n;d=np.linalg.norm(q-(q@a)[:,None]*a,axis=1)-R
    else:d=np.maximum(p@n,p@b)
    y=np.where(d>=0,1.,-1.);est=face_normal(shape,y)
    if est is None or y.min()==y.max():continue
    v=charts(p,y,est)
    records.append({'shape':shape_kind,'radius_grid':radius_grid,'case':j,'ordinary_face_normal_error_deg':angle(n,est),'gate':bool(v and v['gate']),'feasible_charts':len(v['feasible_charts']) if v else None,'bound_deg':v['angle_bound_deg'] if v else None,'plane_true_angle_above_bound':bool(shape_kind=='plane' and v and v['angle_bound_deg'] is not None and angle(n,est)>v['angle_bound_deg']+1e-6)})
 summary={}
 for k in sorted({(q['shape'],q['radius_grid']) for q in records}):
  rr=[q for q in records if (q['shape'],q['radius_grid'])==k];passed=[q for q in rr if q['gate']];summary[f'{k[0]}_window{k[1]}']={'cases':len(rr),'admitted':len(passed),'feasible':sum(bool(q['feasible_charts']) for q in rr),'ordinary_median_error_deg':float(np.median([q['ordinary_face_normal_error_deg'] for q in rr])),'ordinary_max_error_deg':max(q['ordinary_face_normal_error_deg'] for q in rr),'max_admitted_error_deg':max([q['ordinary_face_normal_error_deg'] for q in passed],default=None),'true_plane_angle_exceeds_bound':sum(q['plane_true_angle_above_bound'] for q in rr)}
 return {'scope':'synthetic neutral point labels, LP constraints numerical, no continuous support certificate, no native inference','seed':20270101,'gate_deg':5,'cases':len(records),'summary':summary,'rows':records}
if __name__=='__main__':print(json.dumps(run(),indent=2,allow_nan=False))

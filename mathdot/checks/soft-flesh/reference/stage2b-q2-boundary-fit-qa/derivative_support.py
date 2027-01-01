"""Transverse derivative and owned support checks, same fitted models, no new fit."""
import json,sys
from pathlib import Path
import numpy as np
from fit import Model,edge_uv,eval2,dat,R
p=Path(__file__).resolve().parent
actual=json.loads((p/'source-probes.json').read_text())
configs=[(2,None,'n2-p0'),(4,None,'n4-p0'),(4,json.loads((p/'n4-p0-safe.json').read_text())['geometry']['support_radius'],'n4-p0-safe')]
out=[]
for n,radius,label in configs:
 M=Model(n,support_radius=radius);run=json.loads((p/(label+'.json')).read_text())['result']
 max_grad=0.;max_jump=0.;radial_jump=0.;normal_jump=0.;dirs=[]
 for vals in M.edge_co.values():
  if len(vals)!=2:continue
  f,ax,side,e=vals[0];g,bx,bs,ee=vals[1];rev=not np.array_equal(e,ee)
  for t in np.linspace(0,1,17):
   u=edge_uv(ax,side,float(t));v=edge_uv(bx,bs,float(1-t if rev else t))
   def grad(f,uv):
    ci,ix=M.faces[f];sh,d=dat([*uv,1]);C=M.C[ci];X=sh@M.V[C];J=M.V[C].T@d;G=M.Unon[C].T@d@np.linalg.inv(J)
    norm=np.cross(J[:,0],J[:,1]);norm/=np.linalg.norm(norm)
    if np.dot(norm,X)<0:norm=-norm
    return X,G,norm
   X,A,na=grad(f,u);Y,B,nb=grad(g,v);D=A-B
   s=float(np.linalg.norm(D,2));max_grad=max(max_grad,s);max_jump=max(max_jump,s*.0005)
   radial_jump=max(radial_jump,float(np.linalg.norm(D@(X/np.linalg.norm(X))*.0005)))
   normal_jump=max(normal_jump,float(np.linalg.norm(na-nb)))
 # hard-normal synthetic support field: base nodal z displacement exact zero
 x,y,z=(M.V[:,j]/R for j in range(3));U=.006*np.stack((x*y+.4*z*z,np.sin(1.5*y)*z+.2*x*x,z*(.7*x+.3*y*y)),axis=1)
 original=np.asarray(actual['probes'][0]['vertices'][:769])-np.array([actual['probes'][0]['center'],0,0])
 normal_only=normal_transport=0.
 for row in run['rows'][721:]:
  f=row['face'];uv=row['uv'];ci,ix=M.faces[f];C=M.C[ci];sh,d=dat([*uv,1]);X=sh@M.V[C];J=M.V[C].T@d;dis=sh@U[C];G=U[C].T@d@np.linalg.inv(J)
  residual=original[row['vertex']]-X
  normal_only=max(normal_only,abs(dis[2]));normal_transport=max(normal_transport,abs((dis+G@residual)[2]))
 guards=[]
 for a in actual['probes']:
  eq=np.asarray(a['vertices'][a['equator_start']:a['cap_vertex']])-np.array([a['center'],0,0]);guards.append(M.polygon_support(eq))
 out.append(dict(label=label,max_nonaffine_gradient_jump_operator_norm=max_grad,transport_jump_worst_direction_at_half_mm_m=max_jump,radial_transport_jump_m=radial_jump,surface_normal_vector_jump_max=normal_jump,normal_only_on_48_equator_m=normal_only,normal_transport_on_48_equator_m=normal_transport,actual_both_polygons=guards))
# polygon edge actual q0 inward .5 mm, q1/q2 5um; tangent coordinates ±1mm
eq=np.asarray(actual['probes'][0]['vertices'][721:769])[:,:2]-np.array([actual['probes'][0]['center'],0.])
u,v=eq[:2];tangent=(v-u)/np.linalg.norm(v-u);normal=np.array([-tangent[1],tangent[0]])
mid=(u+v)/2
P=np.stack((mid-.001*tangent+.0005*normal,mid+.000005*normal,mid+.001*tangent+.000005*normal))
def margin(x):
 r=[]
 for i,u in enumerate(eq):
  v=eq[(i+1)%len(eq)];d=v-u;n=np.array([-d[1],d[0]])/np.linalg.norm(d);r.append(float((x-u)@n))
 return min(r)
q=.75;w=np.array([2*(q-.5)*(q-1),4*q*(1-q),2*q*(q-.5)])
example=dict(node_min_polygon_margin_m=min(margin(x) for x in P),q=q,shape=w.tolist(),interpolated_polygon_margin_m=margin(w@P),description='All three distinct deformed edge points inside actual polygon but signed Q2 interpolated edge leaves it; not a dynamic or whole-pad test.')
print(json.dumps(dict(models=out,signed_q2_counterexample=example),indent=2,default=lambda v:v.item()))

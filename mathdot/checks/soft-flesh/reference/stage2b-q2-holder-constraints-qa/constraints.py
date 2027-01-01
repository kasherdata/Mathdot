"""Neutral rest-safe Q2 actual polygon support linear-constraint control.
No solver, dynamics or native claims. Float64 numerical guards only.
"""
import sys,math,json,time,itertools
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parent.parent
for rel in ('stage2b-q2-boundary-fit-qa','stage2b-q2-boundary-fit'):
 if (base/rel/'fit.py').exists():
  source_dir=base/rel;sys.path.insert(0,str(source_dir));break
from fit import Model,T,b2,bdat
from q2_equal_arc import bits,R
source=json.loads((source_dir/'source-probes.json').read_text())
fit=json.loads((source_dir/'n4-p0-safe.json').read_text())
M=Model(4,support_radius=fit['geometry']['support_radius'])
# Actual support faces, every node at z=0; orientation irrelevant for scalar halfspaces.
faces=[]
for ax in range(3):
 for side in (0,2):
  ix=np.where(bits[:,ax]==side)[0];f=M.C[:,ix];faces.extend(f[(M.V[f,2]==0).all(axis=1)])
F=np.array(faces);V=M.V[:,:2];base_nodes=np.unique(F);rim_nodes=np.unique(np.concatenate([r[3] for r in M.rim]))
edges=[r[3] for r in M.rim]
assert len(F)==32 and len(base_nodes)==145 and len(edges)==16
p=source['probes'][0]
eq=np.asarray(p['vertices'][p['equator_start']:p['cap_vertex']])[:,:2]-np.array([p['center'],0])
D=np.roll(eq,-1,axis=0)-eq
N=np.stack((-D[:,1],D[:,0]),axis=1);N/=np.linalg.norm(N,axis=1)[:,None]
offset=np.einsum('ij,ij->i',N,eq)
assert len(N)==48
NUM_TOL=1e-12
# AABB-like lower bounds in halfspace margin Bernstein basis.
def split(B,axis):
 if axis==1:
  a,b=split(B.T,0);return a.T,b.T
 x,y,z=B;u=.5*(x+y);v=.5*(y+z);k=.5*(u+v)
 return np.stack((x,u,k)),np.stack((k,v,z))
def children(B):
 a,b=split(B,0)
 return (*split(a,1),*split(b,1))
def coeff(X):
 P=X[F].reshape(len(F),3,3,2)
 Q=np.einsum('ia,jb,fabk->fijk',T,T,P)
 return np.einsum('fijk,lk->flij',Q,N)-offset[None,:,None,None]
def rim_min(X):
 # For each quadratic edge and each plane, exact stationary point and endpoints.
 W=X[np.array(edges)] # edge,3,2
 S=np.einsum('ejk,lk->elj',W,N)-offset[None,:,None]
 aa=2*S[:,:,0]-4*S[:,:,1]+2*S[:,:,2]
 bb=-3*S[:,:,0]+4*S[:,:,1]-S[:,:,2]
 t=np.divide(-bb,2*aa,out=np.zeros_like(aa),where=aa!=0)
 q=(aa*t+bb)*t+S[:,:,0]
 q=np.where((aa>0)&(t>0)&(t<1),q,np.inf)
 return np.minimum(np.minimum(S[:,:,0],S[:,:,2]),q)
def nodal_margin(X):
 return X[base_nodes]@N.T-offset
def adaptive(B,depth):
 """Coefficient-only conservative admission; optional corner/center sample identifies violation.
 Each checked Bernstein row is one linear inequality in original 9 face node positions.
 """
 if B.min()>=-NUM_TOL:return True,False,9,1
 # Corner coefficients are exact values; center via Bernstein basis.
 mid=np.array([.25,.5,.25]);sample=min(B[0,0],B[0,2],B[2,0],B[2,2],float(mid@B@mid))
 if sample<-NUM_TOL:return False,True,9,1
 if depth==0:return False,False,9,1
 admit=True;viol=False;rows=9;patches=1
 for C in children(B):
  a,v,r,k=adaptive(C,depth-1);admit &= a;viol |= v;rows+=r;patches+=k
 return admit,viol,rows,patches
def evaluate(name,X,exact_kind=None,exact_reason=None):
 B=coeff(X);nodal=nodal_margin(X);rim=rim_min(X);q=np.array([.25,.5,.75])
 # Explicit known false-admission witness uses actual face evaluation below.
 direct=B.min(axis=(2,3));bad_direct=np.argwhere(direct<-NUM_TOL);allrows=len(F)*len(N)*9
 levels=[]
 for d in range(5):
  admit=True;violation=False;rows=allrows-len(bad_direct)*9;patches=len(F)*len(N)-len(bad_direct)
  unresolved=0;proved_bad=0
  for fi,li in bad_direct:
   a,v,r,k=adaptive(B[fi,li],d);rows+=r;patches+=k
   admit &= a;violation |= v;unresolved+=not a and not v;proved_bad+=v
  levels.append(dict(depth=d,admit=bool(admit),proved_violation=bool(violation),unresolved_face_plane_pairs=int(unresolved),proved_bad_pairs=int(proved_bad),checked_coefficient_rows=int(rows),patches=int(patches)))
 return dict(name=name,exact_kind=exact_kind,exact_reason=exact_reason,nodal_admit=bool(nodal.min()>=-NUM_TOL),nodal_min=float(nodal.min()),rim_admit=bool(rim.min()>=-NUM_TOL),rim_min=float(rim.min()),direct_min=float(B.min()),direct_bad_pairs=len(bad_direct),levels=levels)
def evaluate_at(X,face_id,uv):
 sh,d=bdat(uv);return sh@X[F[face_id]]
# Rest numerical polygon-safe Q2 geometry certificate from earlier; actual full base face
# determinant positive there, convex polygon and rim contained. Affines with det>0 preserve
# this exact mathematical property; Bernstein/refusal counts below are not interval proof.
rest_rim=rim_min(V);margin=rest_rim.min(axis=0)
cases=[evaluate('rest',V,'feasible','rest positive base Jacobian + simple shared disk boundary, exact rim minima positive (numerical geometry guard)')]
# Pure translations, exact min margin differences; shrink centered about an actual polygon interior.
dirs=[np.array([1.,0.]),np.array([0.,1.]),np.array([-1.,0.]),np.array([0.,-1.]),np.array([1.,1.])/math.sqrt(2),np.array([1.,-1.])/math.sqrt(2)]
for ai,alpha in enumerate((1.,.98,.8)):
 Z=alpha*V
 min_rim=rim_min(Z).min(axis=0)
 for k,d in enumerate(dirs):
  q=N@d
  limit=float(np.min(min_rim[q<0]/-q[q<0]))
  for f in (.5,.99,1.01):
   dz=limit*f*d
   X=Z+dz
   cases.append(evaluate(f'scale{alpha:g}_dir{k}_fraction{f:g}',X,'feasible' if f<1 else 'infeasible','positive affine contraction + exact rim translated halfspace margin; limit derived from same model'))
# Nonisotropic known feasible affine: 2D linear transformation with operator norm <=.95 * measured inradius/R.
# Since existing rest is inside polygon, max ||X||<=R (from polygon corners), transformed norm <=.95*inradius.
inradius=float(-offset.max());normlim=.95*inradius/R
for j,theta in enumerate((0.,.27,.79,1.31)):
 c,s=math.cos(theta),math.sin(theta);Rot=np.array([[c,-s],[s,c]])
 A=Rot@np.diag([normlim,.71*normlim])@Rot.T
 cases.append(evaluate(f'anisotropic{j}',V@A.T,'feasible','operator norm contraction places all physical rest points within inscribed disk'))
# Explicit actual polygon-edge false admits with distinct nodes.
a,b=eq[0],eq[1];tt=(b-a)/np.linalg.norm(b-a);nn=N[0];mid=(a+b)/2
P=np.stack((mid-.001*tt+.0005*nn,mid+.000005*nn,mid+.001*tt+.000005*nn))
assert (P@N.T-offset).min()>0
# Rim edge chosen nearest same polygon edge.
edge=edges[int(np.argmin([np.linalg.norm(V[e].mean(axis=0)-mid) for e in edges]))]
X=V.copy();X[edge]=P
c=evaluate('rim_nodal_false_admit',X,'infeasible','all three changed nodes inside but exact actual rim quadratic violating polygon')
assert c['nodal_admit'] and not c['rim_admit']
c['explicit_t_075_margin']=float((np.array([-.125,.75,.375])@P-mid)@nn);cases.append(c)
# Interior face, no physical rim node changed. Move 9 distinct nodes to a local patch on edge;
# positive/negative Q2 weights at (.75,.5) cause an interior violation, rim remains rest.
fi=next(i for i,f in enumerate(F) if not any(k in rim_nodes for k in f))
patch=[]
for i,j in b2:
 d=.0005 if i==0 else .000005
 patch.append(mid+(.001*(i-1)+.0001*(j-1))*tt+(d+.0000001*j)*nn)
X=V.copy();X[F[fi]]=np.array(patch)
c=evaluate('interior_nodal_and_rim_false_admit',X,'infeasible','interior face mapped near actual polygon; rim unchanged; explicit inside-nodal signed Q2 interior point outside (not a whole-pad valid/injective deformation)')
c['explicit_face_id']=fi;c['explicit_uv']=[.75,.5];c['explicit_margin']=float((evaluate_at(X,fi,[.75,.5])-mid)@nn)
assert c['nodal_admit'] and c['rim_admit'] and c['explicit_margin']<0
cases.append(c)
# Cost/culling count for explicit displacement bound, no dynamics. Each of 9 Bernstein rows
# has l1 coefficient bound from tensor product of T; if all rest coefficient margins exceed
# delta*row_l1 we can omit entire face/plane safely under Euclidean per-node displacement cap.
B=coeff(V);ls=np.abs(T).sum(axis=1);l1=ls[:,None]*ls[None,:]
culling=[]
for delta in (.0001,.001,.005,.01):
 active=(B<delta*l1[None,None,:,:]+NUM_TOL).any(axis=(2,3))
 active_rows=int((B<delta*l1[None,None,:,:]+NUM_TOL).sum())
 culling.append(dict(delta=delta,face_plane_pairs_total=len(F)*len(N),active_pairs=int(active.sum()),culled_pairs=int(active.size-active.sum()),potentially_active_rows=active_rows,full_rows=active.size*9))
# Report exact classifications only for deliberate affine and explicit counterexamples.
feas=[c for c in cases if c['exact_kind']=='feasible'];bad=[c for c in cases if c['exact_kind']=='infeasible']
summary=[]
for d in range(5):
 summary.append(dict(depth=d,feasible_total=len(feas),infeasible_total=len(bad),false_refusals=sum(not c['levels'][d]['admit'] for c in feas),false_admits=sum(c['levels'][d]['admit'] for c in bad),infeasible_proved=sum(c['levels'][d]['proved_violation'] for c in bad),max_checked_rows=max(c['levels'][d]['checked_coefficient_rows'] for c in cases),mean_checked_rows=float(np.mean([c['levels'][d]['checked_coefficient_rows'] for c in cases])),uniform_rows=len(F)*len(N)*9*4**d))
result=dict(scope='one left actual polygon, rest-safe n4, deterministic affine and explicit adverse static samples; no dynamics/interval claim',faces=len(F),base_nodes=len(base_nodes),rim_edges=len(edges),plane_count=len(N),nodal_rows=len(base_nodes)*len(N),rim_exact_polynomials=len(edges)*len(N),direct_face_rows=len(F)*len(N)*9,nodal_false_admits=sum(c['nodal_admit'] for c in bad),rim_false_admits=sum(c['rim_admit'] for c in bad),rest_min_rim=float(margin.min()),summary=summary,culling=culling,cases=cases)
print(json.dumps(result,indent=2,default=lambda v:v.item()))

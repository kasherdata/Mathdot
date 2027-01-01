"""One predeclared ordinary positive fitted tetra study, neutral left probe only."""
import json,math,time,itertools
from pathlib import Path
import numpy as np
from scipy.spatial import Delaunay,ConvexHull
base=Path(__file__).resolve().parent.parent
for d in (base/'stage2b-q2-boundary-fit-qa',base/'stage2b-q2-boundary-fit'):
 if (d/'source-probes.json').exists():source=json.loads((d/'source-probes.json').read_text());break
R=.065;RHO=1000.;H=R/2
p=source['probes'][0]
orig=np.asarray(p['vertices'],float)-np.array([p['center'],0,0])
tris=np.asarray(p['faces'],int);surface=orig[:p['cap_vertex']];eq=np.arange(p['equator_start'],p['cap_vertex'])
assert len(surface)==769 and len(eq)==48 and np.all(orig[eq,2]==0)
# Predeclared, one mesh only: preserve actual 48 rim vertices and apex, maximin sample
# actual dome vertices up to 145 boundary nodes; add ordinary R/2 lattice base/interior
# points with clearance >=H/4 from spherical exterior.
selected=list(eq)+[0]
min_d=np.full(len(surface),np.inf)
for ix in selected:min_d=np.minimum(min_d,np.sum((surface-surface[ix])**2,axis=1))
min_d[selected]=-1
while len(selected)<145:
 i=int(np.argmax(min_d));selected.append(i)
 min_d=np.minimum(min_d,np.sum((surface-surface[i])**2,axis=1));min_d[selected]=-1
V0=surface[selected]
extra=[]
for x,y,z in itertools.product((-H,0.,H),(-H,0.,H),(0.,H)):
 q=np.array([x,y,z])
 if np.linalg.norm(q)<=R-H/4:extra.append(q)
V=np.vstack((V0,np.array(extra)))
# Ordinary deterministic Delaunay: no joggled geometry; retain even if actual slivers fail.
T=Delaunay(V,qhull_options="Qbb Qc Qz Q12").simplices.copy()
def tet_det(Q):
 return np.linalg.det(np.stack((Q[:,1]-Q[:,0],Q[:,2]-Q[:,0],Q[:,3]-Q[:,0]),axis=2))
det=tet_det(V[T]);T[det<0]=T[det<0][:,[0,2,1,3]];det=tet_det(V[T]);vol=det/6
assert np.all(det>=0)
# Check physical convex hull halfspaces of original and candidate (not arbitrary mesh).
OH=ConvexHull(orig)
signed_original=float(np.sum(np.einsum('ij,ij->i',orig[tris][:,0],np.cross(orig[tris][:,1],orig[tris][:,2])))/6)
CH=ConvexHull(V)
hull_outside=float(np.max(V@OH.equations[:,:3].T+OH.equations[:,3]))
# Check original triangles convexity/float noise explicitly.
O=orig[tris]
normal=np.cross(O[:,1]-O[:,0],O[:,2]-O[:,0]);normal/=np.linalg.norm(normal,axis=1)[:,None]
probe_mesh_outside=float(np.max(orig@normal.T-np.einsum('ij,ij->i',normal,O[:,0])[None,:]))
# unique tet face incidence: no overlapping duplicate tetra, expected boundary hull edges
face={}
for it,t in enumerate(T):
 for i in range(4):face.setdefault(tuple(sorted(int(x) for j,x in enumerate(t) if j!=i)),[]).append(it)
badface=sum(len(v)>2 for v in face.values());boundary=np.array([k for k,v in face.items() if len(v)==1],int)
basefaces=boundary[(V[boundary,2]==0).all(axis=1)];domefaces=boundary[~(V[boundary,2]==0).all(axis=1)]
P=V[basefaces,:2];area=np.sum(np.abs((P[:,1,0]-P[:,0,0])*(P[:,2,1]-P[:,0,1])-(P[:,1,1]-P[:,0,1])*(P[:,2,0]-P[:,0,0])))/2
poly=orig[eq,:2];area_poly=np.sum(poly[:,0]*np.roll(poly[:,1],-1)-poly[:,1]*np.roll(poly[:,0],-1))/2
edge={}
for t in basefaces:
 for j in range(3):
  e=tuple(sorted((int(t[j]),int(t[(j+1)%3]))));edge[e]=edge.get(e,0)+1
rim={e for e,c in edge.items() if c==1}
# V0 starts exactly the original eq ordered vertices.
expected_rim={tuple(sorted((i,(i+1)%48))) for i in range(48)}
# quality and affine/derivative
Q=V[T]
pairs=list(itertools.combinations(range(4),2));l2=np.stack([np.sum((Q[:,i]-Q[:,j])**2,axis=1) for i,j in pairs],axis=1)
quality=12*np.maximum(3*vol,0.)**(2/3)/np.sum(l2,axis=1)
face_area=[]
for i in range(4):
 ids=[j for j in range(4) if j!=i];face_area.append(np.linalg.norm(np.cross(Q[:,ids[1]]-Q[:,ids[0]],Q[:,ids[2]]-Q[:,ids[0]]),axis=1)/2)
min_alt=np.min(3*vol[:,None]/np.stack(face_area,axis=1),axis=1)
mass=np.zeros(len(V));np.add.at(mass,T.ravel(),np.repeat(RHO*vol/4,4));incidence=np.zeros(len(V),int);np.add.at(incidence,T.ravel(),1)
# Affine gradient P1 on actual vertices; no extrapolated rest geometry.
A=np.array([[.12,.13,-.07],[-.08,-.03,.05],[.11,-.04,.09]])
b=np.array([.003,.002,.001]);U=V@A.T+b
valid=det>0;J=np.stack((Q[:,1]-Q[:,0],Q[:,2]-Q[:,0],Q[:,3]-Q[:,0]),axis=2)
dU=np.stack((U[T[:,1]]-U[T[:,0]],U[T[:,2]]-U[T[:,0]],U[T[:,3]]-U[T[:,0]]),axis=2)
grad=dU[valid]@np.linalg.inv(J[valid])
# Ordinary exact triangle closest projection over actual hull faces: vectorized plane foot,
# edge closest segments and endpoints. Positive barycentric embedding, no signed weights.
P=V[domefaces];a=P[:,0];b0=P[:,1];c=P[:,2];ab=b0-a;ac=c-a;n=np.cross(ab,ac);nn=np.sum(n*n,axis=1)
den=np.sum(ab*ab,axis=1)*np.sum(ac*ac,axis=1)-np.sum(ab*ac,axis=1)**2
def nearest(x):
 ap=x-a;d=np.sum(ap*n,axis=1)/nn
 q=x[None,:]-d[:,None]*n
 aq=q-a;d00=np.sum(ab*ab,axis=1);d01=np.sum(ab*ac,axis=1);d11=np.sum(ac*ac,axis=1)
 d20=np.sum(aq*ab,axis=1);d21=np.sum(aq*ac,axis=1)
 vv=(d11*d20-d01*d21)/den;ww=(d00*d21-d01*d20)/den;uu=1-vv-ww
 W=np.stack((uu,vv,ww),axis=1)
 allowed=(W>=-1e-12).all(axis=1);dist=np.linalg.norm(q-x,axis=1);dist[~allowed]=np.inf
 jf=int(np.argmin(dist));best=(float(dist[jf]),jf,W[jf],q[jf])
 for i,j in ((0,1),(1,2),(2,0)):
  A0=P[:,i];D=P[:,j]-A0;tt=np.clip(np.sum((x-A0)*D,axis=1)/np.sum(D*D,axis=1),0,1)
  q=A0+tt[:,None]*D;dist=np.linalg.norm(q-x,axis=1);jf=int(np.argmin(dist))
  if dist[jf]<best[0]:
   w=np.zeros(3);w[i]=1-tt[jf];w[j]=tt[jf];best=(float(dist[jf]),jf,w,q[jf])
 return best
rows=[]
for i,x in enumerate(surface):
 d,fi,w,q=nearest(x);ix=domefaces[fi]
 assert min(w)>=-1e-12 and abs(sum(w)-1)<1e-12
 # source triangle nearest q retained as displacement embedding, original x untouched.
 u=w@U[ix];expected=A@x+b
 # exact outward direction from hull plane: choose normal with positive radial dot
 nr=n[fi]/np.linalg.norm(n[fi]);nr*=1 if np.dot(nr,q)>0 else -1
 rows.append(dict(source_vertex=i,face=int(fi),node_indices=ix.tolist(),weights=w.tolist(),closest=q.tolist(),dist=d,signed=float((x-q)@nr),affine_only_error=float(np.linalg.norm(u-expected)),affine_transport_error=float(np.linalg.norm(u+A@(x-q)-expected))))
D=np.array([r['dist'] for r in rows]);signed=np.array([r['signed'] for r in rows]);res=abs(vol.sum()-CH.volume)/CH.volume
def summary(a):return dict(min=float(np.min(a)),p01=float(np.percentile(a,1)),p05=float(np.percentile(a,5)),median=float(np.median(a)),max=float(np.max(a)))
result=dict(scope='predeclared actual neutral source vertex subset + regular interior Delaunay; one static geometric control, no solver/native/PC',selected_source_vertices=selected,extra_vertices=np.array(extra).tolist(),vertex_count=len(V),surface_selected=len(V0),tet_count=len(T),two_pad_tet_count=2*len(T),ordinary_cells_two_pad=404,element_cap_two_pad=606,zero_det_count=int((det==0).sum()),tet_volume=summary(vol),convex_volume=float(CH.volume),sum_tet_volume_relative_error=float(res),volume_ratio_analytic=float(vol.sum()/(2*math.pi*R**3/3)),volume_ratio_exact_original=float(vol.sum()/signed_original),original_volume=float(signed_original),original_mesh_hull_rel_difference=float(OH.volume/signed_original-1),source_probe_max_halfspace_violation_m=probe_mesh_outside,candidate_vs_original_hull_max_violation_m=hull_outside,shape_quality=summary(quality),min_altitude_m=summary(min_alt),nodal_mass_kg=summary(mass),mass_total=float(mass.sum()),min_mass_ratio_to_old_floor=float(mass.min()/1e-9),node_incidence=summary(incidence),unused_nodes=int((incidence==0).sum()),duplicate_tets=len(T)-len(set(tuple(sorted(t)) for t in T)),bad_face_incidence=badface,base_face_count=len(basefaces),dome_face_count=len(domefaces),cap_area=float(area),actual_polygon_area=float(area_poly),cap_area_rel=float(area/area_poly-1),base_rim_exact=bool(rim==expected_rim),nonmanifold_base_edges=sum(c>2 for c in edge.values()),closest_rest_max_m=float(D.max()),closest_rest_rms_m=float(np.sqrt(np.mean(D*D))),closest_rest_signed=summary(signed),equator_closest_max_m=float(D[eq].max()),above_1mm_count=int((D>.001).sum()),affine_gradient_max=float(np.max(np.abs(grad-A))),affine_embedded_only_max_m=max(r['affine_only_error'] for r in rows),affine_residual_transport_max_m=max(r['affine_transport_error'] for r in rows),rows=rows,chosen_vertices=V.tolist(),tet_indices=T.tolist(),dome_indices=domefaces.tolist(),base_indices=basefaces.tolist())
print(json.dumps(result,indent=2,default=lambda v:v.item()))

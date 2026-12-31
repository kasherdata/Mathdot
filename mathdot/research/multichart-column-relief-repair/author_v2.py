"""Original four-chart curved engraved column. Physical radial relief,
exact projective chart sign and independently locked common seam samples."""
import numpy as np, math, ctypes as C, time,json
from fractions import Fraction
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
R=.65;Z=.62
N=256
def field(th,z,m):
 if m:
  f=np.minimum(abs(z-(.21*np.sin(5*th+.27)+.037*np.cos(10*th))),abs(z-(.26+.106*np.sin(7*th-.31))))
  f=np.minimum(f,abs(z-(-.25+.125*np.sin(6*th+.7))))
  f=np.minimum(f,np.minimum(abs(abs(z)-.487),abs(abs(z)-.548)))
  f=np.minimum(f,np.maximum(abs(np.sin(17*th+5*z+.3))*.054,abs(abs(z)-.405)-.036))
  return f
 f=np.minimum(abs(z-(.20*np.sin(4*th)+.051*np.cos(8*th))),abs(z-(.24+.122*np.sin(6*th+.35))))
 f=np.minimum(f,abs(z-(-.25+.112*np.sin(6*th-.6))))
 f=np.minimum(f,np.minimum(abs(abs(z)-.48),abs(abs(z)-.54)))
 f=np.minimum(f,np.maximum(abs(np.sin(16*th+4*z))*.052,abs(abs(z)-.405)-.035))
 return f
def profile(f):return np.interp(f,[0,.009,.014,.021,.031],[.001,.001,-.012,-.004,0])
def h(th,z,m,a=1):return a*profile(field(th,z,m))
def normal(th,z,m,a=1):
 r=R+h(th,z,m,a);s=.003
 du=(h(th+s,z,m,a)-h(th-s,z,m,a))/(2*s);dv=(h(th,z+s,m,a)-h(th,z-s,m,a))/(2*s)
 n=np.stack([r*np.cos(th)+du*np.sin(th),r*np.sin(th)-du*np.cos(th),-r*dv],axis=-1)
 return n/np.linalg.norm(n,axis=-1,keepdims=True)
def seam_bank(m,n,a=1):
 z=np.linspace(-Z,Z,n+1);rows=[]
 for k in range(4):
  th=np.full_like(z,(k+.5)*np.pi/2);r=R+h(th,z,m,a)
  s1=1 if k in (0,3) else -1;s2=1 if k in (0,1) else -1
  p=np.stack([s1*r/np.sqrt(2),s2*r/np.sqrt(2),z],1)
  ns=normal(th,z,m,a);attr=np.stack([np.sin(th),np.cos(th),z/Z,field(th,z,m)*10],axis=1)
  rows.append(np.concatenate([p,ns,attr],axis=1).astype(np.float32))
 return rows
def chart(k,m,n,a=1,seams=None):
 u=np.linspace(-1,1,n+1);z=np.linspace(-Z,Z,n+1);U,Z0=np.meshgrid(u,z)
 th=np.arctan(U)+k*np.pi/2;r=R+h(th,Z0,m,a);rad=r/np.sqrt(1+U*U);tan=rad*U
 # Exact signed coordinate swaps retain zero at cardinal center.
 xy=[(rad,tan),(-tan,rad),(-rad,-tan),(tan,-rad)][k]
 p=np.stack([xy[0],xy[1],Z0],axis=-1);ns=normal(th,Z0,m,a)
 attr=np.stack([np.sin(th),np.cos(th),Z0/Z,field(th,Z0,m)*10],axis=-1)
 v=np.concatenate([p,ns,attr],axis=-1).astype(np.float32);s=seams if seams is not None else seam_bank(m,n,a)
 v[:,0]=s[(k-1)%4];v[:,-1]=s[k]
 v=v.reshape(-1,10);q=np.arange((n+1)**2).reshape(n+1,n+1)
 f=np.stack([np.stack([q[:-1,:-1],q[:-1,1:],q[1:,1:]],-1),np.stack([q[:-1,:-1],q[1:,1:],q[1:,:-1]],-1)],-2).reshape(-1,3).astype(np.uint32)
 border=np.concatenate([q[0],q[1:,-1],q[-1,-2::-1],q[-2:0:-1,0]])
 return (v,f,border)
def local_coords(v,k):
 p=v[:,:3].astype(float);x,y,z=p.T
 e,t=[(x,y),(y,-x),(-x,-y),(-y,x)][k]
 # projective chart homogeneous (t,z,e), all e>0.
 return np.stack([t,z,e],1)
def intcoords(v,k):
 q=local_coords(v,k)
 for s in range(150):
  a=np.ldexp(q,s)
  if np.array_equal(a,np.rint(a)):
   return [tuple(int(x) for x in row) for row in a],s
 raise ValueError('nonfinite')
def cross(q,a,b,c):
 # q=(t,z,e) represented dyadic integers. For physical chart
 # theta=atan2(t,e), height=z, Jacobian numerator affine in t,e.
 # Strict positivity at all 3 vertices certifies every point on actual linear triangle.
 p0,p1,p2=[q[int(i)] for i in (a,b,c)]
 d1=tuple(p1[i]-p0[i] for i in range(3));d2=tuple(p2[i]-p0[i] for i in range(3))
 return min((p[2]*d1[0]-p[0]*d1[2])*d2[1]-(p[2]*d2[0]-p[0]*d2[2])*d1[1] for p in (p0,p1,p2))
def boundary(q,b,n):
 # Boundary follows bottom u increasing, right v increasing,
 # top u decreasing, left v decreasing. Opposite top/bottom sign.
 bs=[q[int(i)] for i in b];bottom=bs[:n+1];right=bs[n:2*n+1];top=bs[2*n:3*n+1];left=bs[3*n:]+bs[:1]
 def inc(seq,axis,d):
  return all(d*(x[axis]*y[2]-y[axis]*x[2])<0 for x,y in zip(seq,seq[1:]))
 return {'positive_denominators':all(x[2]>0 for x in q),'bottom_u_monotone':inc(bottom,0,1),'top_u_monotone':inc(top,0,-1),'right_z_monotone':all(x[1]<y[1] for x,y in zip(right,right[1:])),'left_z_monotone':all(x[1]>y[1] for x,y in zip(left,left[1:])),'right_u_one':all(x[0]==x[2] for x in right),'left_u_minus_one':all(x[0]==-x[2] for x in left),'top_bottom_separated':all(x[1]<0 for x in bottom) and all(x[1]>0 for x in top)}
def simplify(mesh,target,lib,k=None):
 v,f,b=mesh;p=np.ascontiguousarray(v[:,:3]);
 if k is not None:
  q=local_coords(v,k);theta=np.arctan2(q[:,0],q[:,2]);radius=np.hypot(q[:,0],q[:,2]);p=np.ascontiguousarray(np.stack([R*theta,q[:,1],radius-R],axis=1).astype(np.float32));
 a=np.ascontiguousarray(v[:,3:]);idx=f.ravel().copy();dst=np.empty_like(idx);lock=np.zeros(len(v),np.uint8);lock[b]=1
 w=np.array([.35,.35,.35,.2,.2,.2,.1],np.float32);err=C.c_float();n=lib.simplify(dst.ctypes.data,idx.ctypes.data,len(idx),p.ctypes.data,len(v),a.ctypes.data,w.ctypes.data,lock.ctypes.data,target*3,C.byref(err));t=dst[:n].reshape(-1,3)
 assert n%3==0 and set(np.unique(t))>=set(b)
 return (v,t,b),float(err.value)
def local_repair(mesh,k):
 v,t,b=mesh;t=t.copy();q,s=intcoords(v,k)
 ed={}
 def edges(a):return [(int(a[i]),int(a[(i+1)%3])) for i in range(3)]
 def put(i):
  for a,b0 in edges(t[i]):ed.setdefault(tuple(sorted((a,b0))),set()).add(i)
 def rem(i):
  for a,b0 in edges(t[i]):
   key=tuple(sorted((a,b0)));ed[key].remove(i)
   if not ed[key]:del ed[key]
 for i in range(len(t)):put(i)
 pre=[cross(q,*x) for x in t];bad={i for i,z in enumerate(pre) if z<=0};initial=len(bad);flips=0
 while bad:
  changed=False
  for i in list(bad):
   if i not in bad:continue
   choices=[]
   for a,b0 in edges(t[i]):
    key=tuple(sorted((a,b0)));nei=ed[key]-{i}
    if len(nei)!=1:continue
    j=next(iter(nei));c=next(int(x) for x in t[i] if x not in (a,b0));d=next(int(x) for x in t[j] if x not in (a,b0))
    if c==d or tuple(sorted((c,d))) in ed or (b0,a) not in edges(t[j]):continue
    u=np.array([b0,c,d],np.uint32);w=np.array([c,a,d],np.uint32);c1,c2=cross(q,*u),cross(q,*w)
    if c1>0 and c2>0:choices.append((min(c1,c2),j,u,w))
   if not choices:continue
   _,j,u,w=max(choices,key=lambda x:x[0]);rem(i);rem(j);t[i]=u;t[j]=w;put(i);put(j);bad.discard(i);bad.discard(j);flips+=1;changed=True
  if not changed:break
 return (v,t,b),{'initial_bad':initial,'negative':sum(x<0 for x in pre),'zero':sum(x==0 for x in pre),'flips':flips,'unresolved':len(bad)}
def audit(mesh,k,n,full_links=False):
 v,t,b=mesh;q,s=intcoords(v,k);coords=np.array(q,dtype=object)
 cr=[cross(q,*f) for f in t];act=np.unique(t);border=set(map(int,b));inside=set(map(int,act))-border
 # Strict cone interior for any nonboundary-side vertex. Other boundary (top/bottom)
 # also strictly inside wedge, seam vertices only at u=+-1.
 side=set(map(int,np.concatenate([b[n:2*n+1],b[3*n:],b[:1]])))
 actual_side={int(i) for i in act if abs(q[int(i)][0])==q[int(i)][2]}
 wedge=all(q[int(i)][2]>0 and abs(q[int(i)][0])<q[int(i)][2] for i in act if int(i) not in side)
 es=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]);und=np.sort(es,axis=1);u,inv,c=np.unique(und,axis=0,return_inverse=True,return_counts=True);ori=np.bincount(inv,weights=np.where(es[:,0]<es[:,1],1,-1))
 outer=es[c[inv]==1];expected=set(map(tuple,np.stack([b,np.roll(b,-1)],axis=1)))
 idx=np.full(len(v),-1,np.int32);idx[act]=np.arange(len(act));edge=idx[u];nc=connected_components(coo_matrix((np.ones(len(edge)),(edge[:,0],edge[:,1])),shape=(len(act),len(act))),directed=False,return_labels=False)
 bad=None
 if full_links:
  links=[{} for _ in act]
  for a,b0,c0 in idx[t]:
   for i,j,l in ((a,b0,c0),(b0,c0,a),(c0,a,b0)):
    d=links[i];d.setdefault(j,set()).add(l);d.setdefault(l,set()).add(j)
  bad=0;bound=set(idx[b])
  for i,d in enumerate(links):
   deg=[len(x) for x in d.values()]
   if deg.count(1)!=(2 if i in bound else 0) or any(x not in (1,2) for x in deg):bad+=1;continue
   seen=set();stack=[next(iter(d))]
   while stack:
    j=stack.pop()
    if j in seen:continue
    seen.add(j);stack.extend(d[j]-seen)
   if len(seen)!=len(d):bad+=1
 return {'negative':sum(x<0 for x in cr),'zero':sum(x==0 for x in cr),'min_positive_homogeneous_cross':min(x for x in cr if x>0),'denom_exp':s,'V':len(act),'E':len(u),'F':len(t),'chi':len(act)-len(u)+len(t),'components':int(nc),'nonmanifold':int(np.sum(c>2)),'internal_orient_errors':int(np.count_nonzero((c==2)&(ori!=0))),'directed_border':set(map(tuple,outer))==expected,'bad_links':bad,'strict_wedge':wedge,'side_exact':actual_side==side,'boundary':boundary(q,b,n)}
def check_seams(meshes,n):
 rows=[]
 for k in range(4):
  v,t,b=meshes[k];vn,tn,bn=meshes[(k+1)%4];q=np.arange((n+1)**2).reshape(n+1,n+1)
  right=q[:,-1];left=q[:,0]
  rows.append({'seam':k,'samples':n+1,'all_position_normal_material_attrs_exact':bool(np.array_equal(v[right],vn[left])),'all_source_vertices_used':set(right)<=set(np.unique(t)) and set(left)<=set(np.unique(tn))})
 return rows
def tri_concat(meshes):
 return np.concatenate([v[t,:6] for v,t,b in meshes]).astype(np.float32)
def generate(m,lib):
 seams=seam_bank(m,N);fine=[chart(k,m,N,seams=seams) for k in range(4)]
 coarse_n=64;cs=seam_bank(m,coarse_n,0);macro=[chart(k,m,coarse_n,0,cs) for k in range(4)]
 native=[];fixed=[];chartnative=[];chartfixed=[];records=[]
 for k,x in enumerate(fine):
  raw,err=simplify(x,16384,lib);local,rep=local_repair(raw,k);native.append(raw);fixed.append(local)
  ca,ce=simplify(x,16384,lib,k);cf,fr=local_repair(ca,k);chartnative.append(ca);chartfixed.append(cf)
  fa=audit(x,k,N);ra=audit(raw,k,N,True);la=audit(local,k,N,True);cra=audit(ca,k,N,True);cfa=audit(cf,k,N,True)
  records.append({'chart':k,'native_error':err,'repair':rep,'fine':fa,'raw':ra,'repair_audit':la,'chart_error':ce,'chart_repair':fr,'chart_raw':cra,'chart_repaired':cfa})
  print('CHART',m,k,'world',rep,'chart',fr,'fine',fa['negative'],fa['zero'],la['boundary'],flush=True)
 groups=[macro,native,fixed,chartnative,chartfixed,fine]
 return groups,{'motif':m,'records':records,'seams_raw':check_seams(native,N),'seams_repair':check_seams(fixed,N),'seams_chart_raw':check_seams(chartnative,N),'seams_chart_repair':check_seams(chartfixed,N),'seams_fine':check_seams(fine,N),'triangle_counts':[sum(len(x[1]) for x in group) for group in groups]}

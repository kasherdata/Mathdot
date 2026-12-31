"""Feature-aligned triangulation of the exact prior authored engraved profile.
Unconstrained point Delaunay, NOT a guaranteed contour-edge mesh."""
import numpy as np
from scipy.spatial import Delaunay,ConvexHull
import ctypes as C,os,time,json
K=.045
def macro(x,y):return .09-K*(x*x+y*y)
def field(x,y,m=0):
 r=np.sqrt(x*x+y*y);t=np.arctan2(y,x);q=np.maximum(abs(x),abs(y))
 if m==1:
  f=np.minimum(abs(r-(.37+.105*np.cos(5*t+.31))),abs(r-(.61+.052*np.cos(11*t-.42))))
  f=np.minimum(f,np.minimum(abs(r-.145),abs(r-.215)));f=np.minimum(f,abs(q-(.79+.028*np.cos(19*(x-y)))));f=np.minimum(f,abs(q-.885))
  return np.minimum(f,np.maximum(abs(np.sin(19*t+.37))*.057,abs(r-.709)-.014))
 f=np.minimum(abs(r-(.36+.12*np.cos(8*t))),abs(r-(.60+.045*np.cos(16*t))))
 f=np.minimum(f,np.minimum(abs(r-.16),abs(r-.202)));f=np.minimum(f,abs(q-(.80+.025*np.cos(25*(x+y)))));f=np.minimum(f,abs(q-.88))
 return np.minimum(f,np.maximum(abs(np.sin(24*t))*.052,abs(r-.705)-.012))
def shape(f):return np.interp(f,[0,.009,.014,.021,.031],[.001,.001,-.012,-.004,0])
def height(x,y,m,a=1):return macro(x,y)+a*shape(field(x,y,m))
# Fixed analytic convex polygon boundary. All actual triangulations use the same boundary vertices.
B=np.concatenate([np.stack([.83*np.sign(np.cos(q+.785))+.17*np.cos(q+np.linspace(0,np.pi/2,25)),.83*np.sign(np.sin(q+.785))+.17*np.sin(q+np.linspace(0,np.pi/2,25))],axis=1) for q in np.arange(4)*np.pi/2])
B=B[ConvexHull(B).vertices]
def inside(q):
 # strict interior conservative inset to avoid crossing polygon edge chord.
 return np.sum(np.maximum(abs(q)-.83,0)**2,axis=1)<.1699**2
def grid(n):
 x=np.linspace(-1,1,n+1);X,Y=np.meshgrid(x,x);q=np.stack([X,Y],-1).reshape(-1,2);return q[inside(q)]
def build(q,m,a=1):
 p=np.concatenate([B,q]);_,i=np.unique(np.round(p,10),axis=0,return_index=True);p=p[np.sort(i)]
 tri=Delaunay(p).simplices.copy();# CCW by scipy docs, verify.
 v=p[tri];cross=(v[:,1,0]-v[:,0,0])*(v[:,2,1]-v[:,0,1])-(v[:,1,1]-v[:,0,1])*(v[:,2,0]-v[:,0,0]);flip=cross<0;tri[flip]=tri[flip][:,[0,2,1]]
 assert np.min(abs(cross))>1e-15 and len(np.unique(tri))==len(p)
 hull=ConvexHull(p).vertices;assert set(hull)==set(range(len(B)))
 x,y=p.T;z=height(x,y,m,a);step=2/512
 dx=(height(x+step,y,m,a)-height(x-step,y,m,a))/(2*step);dy=(height(x,y+step,m,a)-height(x,y-step,m,a))/(2*step)
 ns=np.stack([-dx,-dy,np.ones_like(z)],axis=1);ns/=np.linalg.norm(ns,axis=1,keepdims=True)
 vs=np.concatenate([p,z[:,None],ns],axis=1).astype(np.float32)
 return vs,tri.astype(np.uint32)
def contour_points(m,spacing):
 n=768;x=np.linspace(-1,1,n+1);X,Y=np.meshgrid(x,x);F=field(X,Y,m)
 rows=[]
 for level in [.003,.009,.011,.014,.021,.026,.031]:
  pts=[]
  for axis in (0,1):
   if axis==0:
    aa,bb=F[:-1,:],F[1:,:];ix,iy=np.where((aa-level)*(bb-level)<0);u=(level-aa[ix,iy])/(bb[ix,iy]-aa[ix,iy]);q=np.stack([x[iy],x[ix]+2/n*u],1)
   else:
    aa,bb=F[:,:-1],F[:,1:];ix,iy=np.where((aa-level)*(bb-level)<0);u=(level-aa[ix,iy])/(bb[ix,iy]-aa[ix,iy]);q=np.stack([x[iy]+2/n*u,x[ix]],1)
   pts.append(q)
  q=np.concatenate(pts);q=q[inside(q)]
  # each profile level gets independent spatial bins, so no narrow groove lost
  # just because its opposite profile edge shares a bin. Select closest to bin midpoint.
  bins=np.floor((q+1)/spacing).astype(np.int32);center=(bins+.5)*spacing-1;d=np.sum((q-center)**2,axis=1)
  order=np.argsort(d,kind='stable');_,ix=np.unique(bins[order],axis=0,return_index=True)
  rows.append(q[order[ix]])
 # Macro curvature requires modest uniform interior coverage; high frequency geometry allocated at profile curves.
 return np.concatenate([grid(48),*rows])
def meshopt(fine,target,m,lib):
 v,f=fine;p=np.ascontiguousarray(v[:,:3]);attr=np.concatenate([v[:,3:],(v[:,:2]+1)*.5,field(v[:,0],v[:,1],m)[:,None]*10],axis=1).astype(np.float32);attr=np.ascontiguousarray(attr);idx=f.ravel().copy();dst=np.empty_like(idx);lock=np.zeros(len(v),np.uint8);lock[:len(B)]=1
 w=np.array([.35,.35,.35,.2,.2,.1],np.float32);err=C.c_float()
 n=lib.simplify(dst.ctypes.data,idx.ctypes.data,len(idx),p.ctypes.data,len(v),attr.ctypes.data,w.ctypes.data,lock.ctypes.data,target*3,C.byref(err))
 assert n>=3 and n%3==0
 t=dst[:n].reshape(-1,3);assert set(np.unique(t))>=set(range(len(B)))
 # actual triangulation boundary edge count & exact XY domain coverage; reject inverted facets.
 q=v[t,:2].astype(float);cr=(q[:,1,0]-q[:,0,0])*(q[:,2,1]-q[:,0,1])-(q[:,1,1]-q[:,0,1])*(q[:,2,0]-q[:,0,0])
 ed=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1);ue,counts=np.unique(ed,axis=0,return_counts=True);outer=ue[counts==1];expected=np.sort(np.stack([np.arange(len(B)),np.roll(np.arange(len(B)),-1)],1),axis=1)
 audit=dict(error=float(err.value),inverted=int(np.count_nonzero(cr<=0)),border_same=set(map(tuple,outer))==set(map(tuple,expected)),nonmanifold=int(np.count_nonzero(counts>2)))
 return (v,t),audit
def triangles(mesh):v,t=mesh;return np.ascontiguousarray(v[t],np.float32)
def refine(q,m,target):
 # source-known iterative geometric residual sampling; fixed weights/parameters for both motifs.
 # Seed more sparse author contours then allocate remaining vertices to joint height+normal error.
 q=np.concatenate([B,q]);_,i=np.unique(np.round(q,7),axis=0,return_index=True);q=q[np.sort(i)]
 src=grid(512);x,y=src.T;h=height(x,y,m);step=2/512
 dx=(height(x+step,y,m)-height(x-step,y,m))/(2*step);dy=(height(x,y+step,m)-height(x,y-step,m))/(2*step)
 sn=np.stack([-dx,-dy,np.ones_like(h)],axis=1);sn/=np.linalg.norm(sn,axis=1,keepdims=True)
 hist=[]
 for it in range(4):
  mesh=build(q[len(B):],m);v,tri=mesh;del mesh
  p=v[:,:2].astype(float);d=Delaunay(p);ix=d.find_simplex(src);valid=ix>=0
  trans=d.transform[ix[valid]];bc=np.einsum('nij,nj->ni',trans[:,:2],src[valid]-trans[:,2]);bc=np.column_stack([bc,1-bc.sum(1)])
  tv=v[d.simplices[ix[valid]]];z=np.sum(tv[:,:,2]*bc,axis=1);nn=np.sum(tv[:,:,3:]*bc[:,:,None],axis=1);nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12)
  score=((z-h[valid])/.003)**2+4*np.maximum(0,1-np.sum(nn*sn[valid],axis=1))
  pts=src[valid];bins=np.floor((pts+1)/.008).astype(np.int32);order=np.argsort(-score,kind='stable');_,j=np.unique(bins[order],axis=0,return_index=True);cand=pts[order[np.sort(j)]]
  remaining=target-len(q)
  if remaining<=0:break
  take=max(1,int(np.ceil(remaining/(4-it))));before=len(q)
  # preserve author sample uniqueness; select slightly over target then truncate.
  extra=np.concatenate([q,cand[:min(len(cand),take*3)]])
  _,u=np.unique(np.round(extra,7),axis=0,return_index=True);extra=extra[np.sort(u)]
  q=extra[:min(target,before+take)]
  hist.append({'step':it,'verts':len(q),'sample_height_rms':float(np.sqrt(np.mean((z-h[valid])**2))),'sample_normal_dot_loss':float(np.mean(1-np.sum(nn*sn[valid],axis=1)))})
 return q[len(B):],hist
def local_repair(mesh):
 # Preserve native connectivity except exact invalid XY neighboring triangles.
 # Local edge flip only if both replacement triangles strictly positive.
 v,t=mesh;t=t.copy();p=v[:,:2].astype(float)
 def cross(a):
  q=p[a];return (q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[1,1]-q[0,1])*(q[2,0]-q[0,0])
 ed={}
 def edges(a):return [(int(a[k]),int(a[(k+1)%3])) for k in range(3)]
 def put(i):
  for a,b in edges(t[i]):ed.setdefault(tuple(sorted((a,b))),set()).add(i)
 def rem(i):
  for a,b in edges(t[i]):
   k=tuple(sorted((a,b)));ed[k].remove(i)
   if not ed[k]:del ed[k]
 for i in range(len(t)):put(i)
 pre=np.array([cross(q) for q in t]);bad=set(np.flatnonzero(pre<=0));initial=len(bad);flips=0
 while bad:
  changed=False
  for i in list(bad):
   if i not in bad:continue
   choices=[]
   for a,b in edges(t[i]):
    key=tuple(sorted((a,b)));nei=ed[key]-{i}
    if len(nei)!=1:continue
    j=next(iter(nei));c=next(int(x) for x in t[i] if x not in (a,b));d=next(int(x) for x in t[j] if x not in (a,b))
    if c==d or tuple(sorted((c,d))) in ed:continue
    if (b,a) not in edges(t[j]):continue
    u=np.array([b,c,d],np.uint32);w=np.array([c,a,d],np.uint32);c1,c2=cross(u),cross(w)
    if c1>0 and c2>0:choices.append((min(c1,c2),j,u,w))
   if not choices:continue
   _,j,u,w=max(choices,key=lambda q:q[0]);rem(i);rem(j);t[i]=u;t[j]=w;put(i);put(j);bad.discard(i);bad.discard(j);flips+=1;changed=True
  if not changed:break
 return (v,t),{'initial_bad':initial,'negative':int(np.count_nonzero(pre<0)),'zero':int(np.count_nonzero(pre==0)),'unresolved':len(bad),'flips':flips}
def repaired_native(mesh):
 v,t=mesh;ids=np.unique(t);p=v[ids,:2].astype(float);tri=Delaunay(p).simplices.copy()
 q=p[tri];cr=(q[:,1,0]-q[:,0,0])*(q[:,2,1]-q[:,0,1])-(q[:,1,1]-q[:,0,1])*(q[:,2,0]-q[:,0,0]);flip=cr<0;tri[flip]=tri[flip][:,[0,2,1]]
 return v,ids[tri].astype(np.uint32)
def audit_mesh(mesh):
 v,t=mesh;p=v[t,:2].astype(float);cr=(p[:,1,0]-p[:,0,0])*(p[:,2,1]-p[:,0,1])-(p[:,1,1]-p[:,0,1])*(p[:,2,0]-p[:,0,0])
 ed=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1);ue,ct=np.unique(ed,axis=0,return_counts=True);outer=ue[ct==1];expected=np.sort(np.stack([np.arange(len(B)),np.roll(np.arange(len(B)),-1)],1),axis=1)
 return {'nonpositive_xy':int(np.count_nonzero(cr<=0)),'min_abs_xy_cross':float(np.min(abs(cr))),'border_same':set(map(tuple,outer))==set(map(tuple,expected)),'nonmanifold_edges':int(np.count_nonzero(ct>2))}
def generate(m,lib,spacing=.014):
 t=time.time();fine=build(grid(512),m);base=build(grid(96),m,0)
 dense_contour=contour_points(m,spacing);initial=build(dense_contour,m);target_vertices=len(initial[0]);del initial
 sparse=contour_points(m,.028);p,hist=refine(sparse,m,target_vertices);adaptive=build(p,m)
 target=len(adaptive[1]);# ordinary near-matched uniform mesh at same fixed authored boundary
 n0=int(np.sqrt(target/2));n=min(range(max(8,n0-4),n0+9),key=lambda k:abs(2*(len(grid(k))+len(B))-len(B)-2-target));uniform=build(grid(n),m)
 # target exact adaptive count; meshopt locked border and normal/UV/material-distance attrs
 simplified,audit=meshopt(fine,target,m,lib)
 repair=repaired_native(simplified);local,local_audit=local_repair(simplified);meshes=[base,uniform,fine,simplified,adaptive,repair,local]
 stats={'motif':m,'boundary_vertices':len(B),'uniform_n':n,'contour_spacing':spacing,'triangles':[len(x[1]) for x in meshes],'vertex_count':[len(np.unique(x[1])) for x in meshes],'meshopt':audit,'local_repair':local_audit,'all_audits':[audit_mesh(z) for z in meshes],'refine_hist':hist,'setup_seconds':time.time()-t}
 return meshes,stats

import numpy as np, math,json
N=32
x=np.arange(N+1)/N; X,Y=np.meshgrid(x,x,indexing='ij')
G=np.stack([X.ravel(),Y.ravel()],1)
H=np.stack(np.meshgrid(np.arange(2*N+1)/(2*N),np.arange(2*N+1)/(2*N),indexing='ij'),-1).reshape(-1,2)
rng=np.random.default_rng(458)
def smooth(x): x=np.clip(x,0,1);return x*x*(3-2*x)
# Every tile has a shared zero-height boundary; a static authored relief patch, not texture inference.
base=.035*smooth(np.minimum.reduce([X,Y,1-X,1-Y])/.11)
mask=smooth(np.minimum.reduce([X,Y,1-X,1-Y])/.12)
def bump(cx,cy,sx,sy):return np.exp(-((X-cx)/sx)**2-((Y-cy)/sy)**2)*mask
M=np.array([bump(.20,.20,.09,.1),bump(.56,.58,.13,.10),bump(.75,.34,.06,.15),mask*np.sin(8*np.pi*X)*np.sin(3*np.pi*Y)])
def family(kind):
 out=[];rots=[]
 for i in range(24):
  phi=i%4; a=rng.uniform(-1,1,4)
  if kind=='exact':h=base
  elif kind=='scale':h=base*(.85+.25*a[0])
  elif kind=='lowrank':h=base+.011*a[0]*M[0]+.008*a[1]*M[1]+.006*a[2]*M[2]+.002*a[3]*M[3]
  elif kind=='corner_chip':h=base-.012*(.6+.4*a[0])*bump(.11+.03*a[1],.13+.025*a[2],.08,.07)+.003*a[3]*M[1]
  elif kind=='moving_dent':h=base-.014*bump(.25+.18*a[0],.49+.22*a[1],.08+.02*a[2],.09)+.003*a[3]*M[2]
  elif kind=='rough':h=base+.003*mask*rng.normal(size=base.shape)
  else:raise ValueError
  # Actual authored tile orientations. Canonicalize by known authored orientation (not inferred).
  rots.append(phi);out.append(np.rot90(h,phi))
 return np.array(out),np.array(rots)
def canonical(a,r):return np.array([np.rot90(x,-int(i)) for x,i in zip(a,r)])
def gid(a):return a[0]*(N+1)+a[1]
nodes=[];levels={}
def tree(a,b,c,d):
 i=len(nodes);nodes.append([a,b,c,None,None,d]);levels.setdefault(d,[]).append(i)
 if (a[0]+b[0])%2==0 and (a[1]+b[1])%2==0:
  m=((a[0]+b[0])//2,(a[1]+b[1])//2)
  if m!=a and m!=b:
   nodes[i][3]=tree(c,a,m,d+1);nodes[i][4]=tree(b,c,m,d+1)
 return i
roots=[tree((0,0),(N,N),(0,N),0),tree((N,N),(0,0),(N,0),0)]
leaves=[i for i,n in enumerate(nodes) if n[3] is None]
reftri=np.array([[gid(a),gid(b),gid(c)]for a,b,c,*_ in [nodes[i] for i in leaves]])
assert len(leaves)==2*N*N
# Precompute exact overlay vertex samples for every candidate triangle and actual fine facet intersection list.
# Dense half-grid contains every overlay intersection because edges are axis or ±45 degree with integer coordinates.
meta=[]
refP=G[reftri];refLo=refP.min(axis=1);refHi=refP.max(axis=1)
refAxes=np.diff(np.concatenate([refP,refP[:,:1]],1),axis=1)[:,:,::-1]*np.array([-1,1])
Howner=np.full(len(H),-1,int);Hweights=np.zeros((len(H),3))
for i,(a,b,c,_,_,_) in enumerate(nodes):
 p=np.array([a,b,c],float)/N;A=np.stack([p[1]-p[0],p[2]-p[0]],1);iv=np.linalg.inv(A);ids=[gid(a),gid(b),gid(c)]
 lo=np.min([a,b,c],axis=0)*2;hi=np.max([a,b,c],axis=0)*2
 ix,iy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1),indexing='ij');ind=(ix*(2*N+1)+iy).ravel()
 uv=(H[ind]-p[0])@iv.T;ok=(uv.min(axis=1)>=-1e-12)&(uv.sum(axis=1)<=1+1e-12)
 hiid=ind[ok];uv=uv[ok];w=np.column_stack([1-uv.sum(axis=1),uv])
 # Positive-area intersection of fine and coarse triangles: strict separating-axis overlap on all six edge normals.
 cand=np.where(np.all(refHi>p.min(axis=0)+1e-12,axis=1)&np.all(refLo<p.max(axis=0)-1e-12,axis=1))[0]
 r=refP[cand];valid=np.ones(len(cand),bool)
 for edge in np.diff(np.concatenate([p,p[:1]],axis=0),axis=0):
  ax=np.array([-edge[1],edge[0]]);rp=r@ax;cp=p@ax;valid&=(rp.max(axis=1)>cp.min()+1e-12)&(rp.min(axis=1)<cp.max()-1e-12)
 for k in range(3):
  axes=refAxes[cand,k];rp=np.einsum('nij,nj->ni',r,axes);cp=np.einsum('ij,nj->ni',p,axes)
  valid&=(rp.max(axis=1)>cp.min(axis=1)+1e-12)&(rp.min(axis=1)<cp.max(axis=1)-1e-12)
 facets=cand[valid];meta.append((np.array(ids),hiid,w,iv,facets))
 if nodes[i][3] is None:
  Howner[hiid]=i;Hweights[hiid]=w
assert np.all(Howner>=0)
def reference(z):
 # shape [tile,vertex]
 vals=np.empty((len(z),len(H)))
 for i in leaves:
  ids,hidx,w,iv,_=meta[i];vals[:,hidx]=z[:,ids]@w.T
 slopes=[]
 for i in leaves:
  ids,_,_,iv,_=meta[i]
  slopes.append((z[:,ids[1:]]-z[:,ids[:1]])@iv)
 grad=np.stack(slopes,1);nrm=np.concatenate([-grad,np.ones(grad.shape[:2]+(1,))],-1)
 nrm/=np.linalg.norm(nrm,axis=-1,keepdims=True)
 return vals,nrm
def node_error(z,ref,selected=None):
 rh,rn=ref
 selected=range(len(nodes)) if selected is None else selected
 ee=np.zeros((len(z),len(nodes)));nn=np.zeros_like(ee)
 for i in selected:
  ids,hidx,w,iv,facets=meta[i];values=z[:,ids]
  ee[:,i]=np.max(np.abs(values@w.T-rh[:,hidx]),axis=1)
  grad=(values[:,1:]-values[:,:1])@iv
  nrm=np.column_stack([-grad,np.ones(len(z))]);nrm/=np.linalg.norm(nrm,axis=1)[:,None]
  dot=np.einsum('nij,nj->ni',rn[:,facets],nrm)
  # Angle maximum monotonic in minimum dot.
  nn[:,i]=np.degrees(np.arccos(np.clip(dot.min(axis=1),-1,1)))
 return ee,nn
def choose(err,ht=.0005,nt=3.):
 e,n=err;fail=(e>ht)|(n>nt);split=np.zeros((N+1,N+1),bool)
 # For common topology, err already maximum over intended variants.
 for d,inds in sorted(levels.items(),reverse=True):
  for i in inds:
   a,b,c,l,r,_=nodes[i]
   if l is None:continue
   m=((a[0]+b[0])//2,(a[1]+b[1])//2)
   child=False
   for j in [l,r]:
    aa,bb,cc,ll,rr,_=nodes[j]
    if ll is not None:child|=split[(aa[0]+bb[0])//2,(aa[1]+bb[1])//2]
   split[m]|=bool(fail[i] or child or m[0] in [0,N] or m[1] in [0,N])
 out=[];todo=roots[:]
 while todo:
  i=todo.pop();a,b,c,l,r,_=nodes[i];m=((a[0]+b[0])//2,(a[1]+b[1])//2)
  if l is not None and split[m]:todo.extend([l,r])
  else:out.append(i)
 edge={}
 for i in out:
  a,b,c,*_=nodes[i]
  for v,w in [(a,b),(b,c),(c,a)]:
   k=tuple(sorted([v,w]));edge[k]=edge.get(k,0)+1
 assert all(n==2 or n==1 and any(a[k]==b[k] and a[k] in [0,N] for k in [0,1]) for (a,b),n in edge.items())
 return out
def stats(z,ref,part):
 e,n=node_error(z,ref,part)
 return np.max(e[:,part],axis=1),np.max(n[:,part],axis=1)
def render_samples(z,part):
 v=np.empty((len(z),len(H)))
 for i in part:
  ids,hidx,w,*_=meta[i];v[:,hidx]=z[:,ids]@w.T
 return v
def vis(z,ref,part):
 a=render_samples(z,part).reshape(-1,2*N+1,2*N+1);b=ref[0].reshape(a.shape)
 # upper/lower grazing orthographic silhouette at row/column samples; geometry only
 sil=np.maximum.reduce([np.max(np.abs(f(a,axis=ax)-f(b,axis=ax)),axis=1) for f in [np.max,np.min] for ax in [1,2]])
 # shallow directional shadows; compare actual reference and candidate along 4 directions on grid
 shadow=[]
 for p,q in [(a,b),(a.transpose(0,2,1),b.transpose(0,2,1)),(a[:,::-1,:],b[:,::-1,:]),(a[:,:,::-1].transpose(0,2,1),b[:,:,::-1].transpose(0,2,1))]:
  step=.06/(2*N)*np.arange(2*N+1)[None,:,None];u=p+step;v=q+step
  um=np.maximum.accumulate(u,axis=1)-u;vm=np.maximum.accumulate(v,axis=1)-v
  shadow.append(np.mean((um>1e-8)!=(vm>1e-8),axis=(1,2)))
 return sil,np.mean(shadow,axis=0)
def bytes_mesh(part):
 ids=set(v for i in part for v in meta[i][0]);return len(ids),6*len(part)+4*len(ids) # 16-bit x/y-grid ID + half height, 16-bit index
def roundh(z):return z.astype(np.float16).astype(np.float32).astype(np.float64)
def reconstruct(train,test):
 mean=train.mean(axis=0);A=train-mean
 _,s,V=np.linalg.svd(A,full_matrices=False)
 return mean,V
def reconstruct_half(mean,basis,coef):
 # binary16 stream, float32 multiply/add per basis, same order, zero boundary enforced by authored field.
 out=np.broadcast_to(mean.astype(np.float16).astype(np.float32),(len(coef),len(mean))).copy()
 for k in range(len(basis)):
  out=(out+coef[:,k:k+1].astype(np.float16).astype(np.float32)*basis[k].astype(np.float16).astype(np.float32)).astype(np.float32)
 return out.astype(np.float64)
import copy
R={v['kind']:v for v in map(json.loads,open('results.jsonl'))}
trainsets={}
for kind in R:
 a,rt=family(kind);trainsets[kind]=canonical(a,rt).reshape(24,-1)[:12]
rng=np.random.default_rng(459)
def share_selected(z,ref,part,coefcost,threshold,raw,delta=None,tol=0):
 ids=np.array(sorted(set(v for i in part for v in meta[i][0])))
 c=z.copy();used=np.zeros((len(z),len(ids)),bool)
 if delta is not None:
  used=np.abs(delta[:,ids])>tol
  for j in range(len(z)):
   jj=ids[used[j]];c[j,jj]=(c[j,jj].astype(np.float32)+delta[j,jj].astype(np.float16).astype(np.float32)).astype(np.float32)
 e,n=stats(c,ref,part);ok=(e<=threshold[0])&(n<=threshold[1])
 pay=coefcost+1+4*used.sum(axis=1);fallback=(~ok)|(pay>=2*len(ids)+1)
 c[fallback]=raw[fallback];pay[fallback]=2*len(ids)+1
 e,n=stats(c,ref,part);assert (e<=threshold[0]+1e-12).all() and (n<=threshold[1]+1e-9).all()
 sil,sh=vis(c,ref,part)
 return c,dict(accepted=int((~fallback).sum()),pure_ok=int(ok.sum()),payload=int(pay.sum()),maxh=float(e.max()),maxnormal=float(n.max()),silhouette=float(sil.max()),shadow=float(sh.max()))
def verify_boundary(part):
 ids=set(v for i in part for v in meta[i][0])
 side=[[gid((0,j)) for j in range(N+1)],[gid((N,j)) for j in range(N+1)],[gid((j,0)) for j in range(N+1)],[gid((j,N)) for j in range(N+1)]]
 return all(set(s).issubset(ids) for s in side)
for kind in R:
 authored,rot=family(kind);test=canonical(authored,rot).reshape(24,-1)[12:];train=trainsets[kind]
 raw=roundh(test);ref=reference(test);e,n=node_error(raw,ref)
 mean,basis=reconstruct(train,test);v=R[kind];best=min(v['dictionary'],key=lambda x:x['cost']);bi=min(v['instance_sparse'],key=lambda x:x['cost'])
 rank=best['rank'];tol=best['tol'];b=basis[:rank];cf=(test-mean)@b.T
 p=reconstruct_half(mean,b,cf)
 meanflat=roundh(mean);coef=(test@meanflat)/(meanflat@meanflat)
 ins=(meanflat.astype(np.float32)[None,:]*coef.astype(np.float16).astype(np.float32)[:,None]).astype(np.float32).astype(np.float64)
 modes=[]
 parts=[]
 for thr in [(.00048,3.),(.0019,5.)]:
  rawparts=[choose((e[j],n[j]),*thr) for j in range(len(test))];shared=choose((e.max(axis=0),n.max(axis=0)),*thr)
  assert all(verify_boundary(part) for part in [shared]+rawparts)
  # Geometric boundary zero after decoding and every perimeter grid point present in all LOD templates.
  ids=np.array(sorted(set(v for i in shared for v in meta[i][0])))
  boundary=np.unique(np.concatenate([np.arange(N+1),np.arange(N+1)+N*(N+1),np.arange(N+1)*(N+1),np.arange(N+1)*(N+1)+N]))
  # Force exact zero on authored boundary for all predictors, as canonical parameterization contract.
  p[:,boundary]=0;ins[:,boundary]=0
  c,d=share_selected(p,ref,shared,2*rank,thr,raw,test-p,tol)
  w,s=share_selected(ins,ref,shared,2,thr,raw,test-ins,bi['tol'])
  vcount,rawcost=bytes_mesh(shared);idxbytes=6*len(shared)+2*vcount
  d['bytes']=idxbytes+2*vcount*(rank+1)+d['payload']
  s['bytes']=idxbytes+2*vcount+s['payload']
  # separate raw shared or exact duplicate template with no scale when all represented heights equal.
  r=raw;re,rn=stats(r,ref,shared);assert (re<=thr[0]+1e-12).all() and (rn<=thr[1]+1e-9).all()
  rsi,rsh=vis(r,ref,shared)
  rr=dict(bytes=idxbytes+len(test)*(2*vcount+1),maxh=float(re.max()),maxnormal=float(rn.max()),silhouette=float(rsi.max()),shadow=float(rsh.max()),accepted=len(test))
  # ordinary exact instance can use only shared raw template if all selected height values identical
  if np.all(raw[:,ids]==raw[:1,ids]):rr['bytes']=idxbytes+2*vcount+len(test);rr['ordinary_identical']=True
  assert np.all(c[:,boundary]==0) and np.all(w[:,boundary]==0) and np.all(raw[:,boundary]==0)
  bestm=min([(d['bytes'],'dictionary',d,c),(s['bytes'],'instance_sparse',s,w),(rr['bytes'],'raw_shared',rr,r)],key=lambda x:x[0])
  modes.append(bestm);parts.append(shared)
  # flat normal-map/POM base has no displaced geometry. Full source normals can reproduce shading at chosen samples but not displaced silhouettes/shadows.
  flat_sil=float(np.max(np.abs(ref[0])))
  print(json.dumps(dict(kind=kind,level='near' if thr[0]<.001 else 'far',heldout=len(test),threshold=thr,rank=rank,tol=tol,instance_tol=bi['tol'],tris_shared=len(shared),tris_independent=sum(len(a) for a in rawparts),bytes_independent=sum(bytes_mesh(a)[1] for a in rawparts),vcount=vcount,dictionary=d,instance=s,raw=rr,chosen=bestm[1],flat_max_silhouette=flat_sil,boundary_points=len(boundary))),flush=True)
 nv,nm,nd,ng=modes[0];fv,fm,fd,fg=modes[1]
 # Actual authored dense half-grid contains all edge intersections of near and far RTIN meshes; exact real pointwise height difference extrema.
 diff=np.max(np.abs(render_samples(ng,parts[0])-render_samples(fg,parts[1])),axis=1)
 print(json.dumps(dict(kind=kind,transition=True,max_height_delta=float(diff.max()),max_px_at256=float(diff.max()*256),accepted_halfpixel=int(np.sum(diff*256<=.5)),near_to_far_normal_bound_deg=nd['maxnormal']+fd['maxnormal'])),flush=True)


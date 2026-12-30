from generate import *
import zlib,subprocess
def predictor(q,mode):
 # q shape [B+1,B+1,3]; support at 0,B or 0,B/2,B.
 t=np.arange(B+1,dtype=np.int64)
 if mode==1:
  w=np.stack([B-t,t],1);c=q[np.ix_([0,B],[0,B])];den=B*B
 else:
  m=B//2;w=np.stack([2*(t-m)*(t-B),-4*t*(t-B),2*t*(t-m)],1);c=q[np.ix_([0,m,B],[0,m,B])];den=B**4
 n=np.einsum('ia,jb,abc->ijc',w,w,c)
 assert np.max(np.abs(n))<2**31
 return (n+den//2)//den
def sw(r):
 out=[]
 for j in range(3):
  a=int(r[...,j].min());b=int(r[...,j].max())
  if a==b==0:out.append(0);continue
  for w in range(1,33):
   if a>=-(1<<(w-1)) and b<(1<<(w-1)):out.append(w);break
 return out
def payload(r,width):
 bit=0;count=0;by=bytearray()
 for v in r.reshape(-1,3):
  for j,w in enumerate(width):
   if not w:continue
   bit|=(int(v[j])&((1<<w)-1))<<count;count+=w
   while count>=8:by.append(bit&255);bit>>=8;count-=8
 if count:by.append(bit&255)
 by.extend(b'\0'*((-len(by))%4));return bytes(by)
def unpack(by,width,num,signed):
 p=0;buf=int.from_bytes(by,'little');out=np.zeros((num,3),np.int64)
 for i in range(num):
  for j,w in enumerate(width):
   if w:
    r=(buf>>p)&((1<<w)-1);p+=w
    if signed and r&(1<<(w-1)):r-=1<<w
    out[i,j]=r
 return out

def gridpack(q,bits,allowed):
 # q all vertices, side chart + two cap centers. Uniform global quantization per attribute.
 Qall=q[:(N+1)**2].reshape(N+1,N+1,3);caps=q[-2:]
 step=B//2 if 2 in allowed else B;control=Qall[::step,::step].astype('<u2')
 metadata=bytearray();data=bytearray();modes=[0,0,0];decoded=np.full_like(Qall,-1)
 for a in range(0,N,B):
  for b in range(0,N,B):
   uu=B+int(a+B==N);vv=B+int(b+B==N);Q=Qall[a:a+B+1,b:b+B+1]
   opts=[(0,[bits if np.any(Q[:uu,:vv,k]) else 0 for k in range(3)],Q[:uu,:vv])]
   for mode in allowed:
    r=(Q-predictor(Q,mode))[:uu,:vv];opts.append((mode,sw(r),r))
   mode,width,r=min(opts,key=lambda x:((uu*vv*sum(x[1])+31)//32*4,x[0]))
   by=payload(r,width);metadata.extend(struct.pack('<IBBBB',len(data),*width,mode));data.extend(by);modes[mode]+=1
 k=0
 for a in range(0,N,B):
  for b in range(0,N,B):
   uu=B+int(a+B==N);vv=B+int(b+B==N);off,w0,w1,w2,mode=struct.unpack_from('<IBBBB',metadata,8*k);k+=1
   end=struct.unpack_from('<I',metadata,8*k)[0] if k<len(metadata)//8 else len(data)
   r=unpack(data[off:end],[w0,w1,w2],uu*vv,mode!=0).reshape(uu,vv,3)
   if mode:
    ss=B if mode==1 else B//2;g=np.arange(0,B+1,ss);C=np.zeros((B+1,B+1,3),np.int64);C[np.ix_(g,g)]=control[np.ix_((a+g)//step,(b+g)//step)];r+=predictor(C,mode)[:uu,:vv]
   decoded[a:a+uu,b:b+vv]=r
 assert np.array_equal(decoded,Qall) and np.array_equal(decoded[0],decoded[-1])
 # Cap values are represented directly; header includes range metadata 24B for all channels even if redundant.
 capraw=caps.astype('<u2').tobytes()
 stream=struct.pack('<IIII',N,B,step,bits)+b'\0'*24+control.tobytes()+bytes(metadata)+bytes(data)+b'\0'*4+capraw
 return dict(bytes=len(stream),modes=modes,control=control.nbytes,meta=len(metadata),payload=len(data),caps=len(capraw),zlib=len(zlib.compress(stream,9)),allowed=allowed)
def stream(q,bits,channels):
 if channels<3:q=np.column_stack([q.reshape(len(q),channels),np.zeros((len(q),3-channels),np.int64)])
 # Strong raw tight baseline includes range metadata fixed24B, cap and seam included.
 raw=(len(q)*channels*bits+7)//8+24
 opts=[gridpack(q,bits,a) for a in [[1],[2],[1,2]]]
 best=min(opts,key=lambda a:a['bytes'])
 return dict(raw=raw,selected=min(raw,best['bytes']),mode='patch' if best['bytes']<raw else 'raw',options=opts)
TRAIN=[(0,0,0),(0,0,1),(45,0,.5),(85,0,1),(85,45,1),(85,-45,0),(0,45,.5),(0,-45,1),(60,30,.7)]
rng=np.random.default_rng(812)
HELD=[(float(rng.uniform(0,85)),float(rng.uniform(-45,45)),float(rng.uniform(0,1))) for _ in range(15)]
EXT=[(90,60,1),(90,-60,0),(110,60,1),(110,-60,.5)]
KAPPA=2*np.sin(np.radians(85+45)/2)
def position_bound(d,c):
 q0=d['P'];q1=q0+d['D'];dp=c['P']-q0;dm=c['D']-d['D'];dw=np.abs(c['W']-d['W'])
 return np.maximum(np.linalg.norm(dp,axis=1),np.linalg.norm(dp+dm,axis=1))+KAPPA*dw*np.maximum(np.linalg.norm(q0-pivot,axis=1),np.linalg.norm(q1-pivot,axis=1))
def pose_quality(d,c,poses,refcache=None):
 out=[]
 for i,pose in enumerate(poses):
  if refcache is None:p,n,t=skin(d,pose);fn,area=facen(p)
  else:p,n,t,fn,area=refcache[i]
  q,m,u=skin(c,pose);gn,ar=facen(q)
  out.append(dict(pose=pose,maxpos=float(np.max(np.linalg.norm(q-p,axis=1))),maxfacet=float(np.max(angles(fn,gn))),p95facet=float(np.quantile(angles(fn,gn),.95)),maxnormal=float(np.max(angles(n,m))),maxtangent=float(np.max(angles(t,u))),minsourcecross=float(area.min()),mincandidatecross=float(ar.min()),flipped=int(np.sum(np.sum(fn*gn,axis=1)<=0))))
 return out
def refs(d,poses):
 out=[]
 for pose in poses:
  p,n,t=skin(d,pose);f,a=facen(p);out.append((p,n,t,f,a))
 return out
def candidates(d):
 qp={b:quant(d['P'],b) for b in [10,12,14,16]};qm={b:quant(d['D'],b) for b in [8,10,12,14,16]};qw={}
 for b in [8,10,12,14,16]:
  q=np.clip(np.rint(d['W']*((1<<b)-1)),0,(1<<b)-1).astype(np.int64)
  qw[b]=(q,(q.astype(np.float32)/np.float32((1<<b)-1)).astype(float))
 normals={k:octencode(d[k]) for k in ['N','T','N1','T1']}
 ref=refs(d,TRAIN)
 opts=[]
 for bp in qp:
  for bm in qm:
   for bw in qw:
    c={**d,'P':qp[bp][1],'D':qm[bm][1],'W':qw[bw][1]}
    for k in normals:c[k]=normals[k][1]
    pb=float(position_bound(d,c).max())
    if pb>.00015:continue
    # strong global width choice; minimise total raw source data first, no pose cherry-picking.
    opts.append((3*bp+3*bm+bw,bp,bm,bw,pb,c))
 opts.sort(key=lambda a:a[:5])
 for _,bp,bm,bw,pb,c in opts:
  Q=pose_quality(d,c,TRAIN,ref)
  if max(x['maxfacet'] for x in Q)<=3 and max(x['maxnormal'] for x in Q)<=.25 and max(x['maxtangent'] for x in Q)<=.25 and not any(x['flipped'] for x in Q):
   return c,(bp,bm,bw),pb,Q,qp[bp][0],qm[bm][0],qw[bw][0],{k:v[0]for k,v in normals.items()}
 return None
def edge_data(d,c):
 # For each source reference triangle, edges from vertex0 to vertex1/2.
 j=F[:,[1,2]];i=F[:,0,None]
 def fields(d):
  Q0=d['P'];Q1=Q0+d['D'];W=d['W'][:,None]
  return Q0,Q1,W*(Q0-pivot),W*(Q1-pivot)
 r=fields(d);s=fields(c)
 def diff(x):return x[j]-x[i]
 R=[diff(x)for x in r];S=[diff(x)for x in s]
 D=[b-a for a,b in zip(R,S)]
 # Pose-wide edge error using normalized two-bone form E=ΔQ+(A−I)Δ(w(Q−pivot)).
 de=np.maximum(np.linalg.norm(D[0],axis=-1),np.linalg.norm(D[1],axis=-1))+KAPPA*np.maximum(np.linalg.norm(D[2],axis=-1),np.linalg.norm(D[3],axis=-1))
 return R,de
def cell_guard(d,c):
 R,de=edge_data(d,c)
 # Cell center exact source pose, bound edge motion over cell radius by analytic rotation and morph Lipschitz.
 # Grid cells cover bend0..85, twist−45..45, alpha0..1. Stage1 coarse; stage2 only subdivide unresolved.
 # Note conservative bounds may refuse despite actual sampled mesh being healthy.
 dq0,dq1,ds0,ds1=R
 dM=dq1-dq0;dS=ds1-ds0
 sv=np.maximum(np.linalg.norm(ds0,axis=-1),np.linalg.norm(ds1,axis=-1))
 av=np.linalg.norm(dM,axis=-1)+KAPPA*np.linalg.norm(dS,axis=-1)
 def check(cell):
  bl,bh,tl,th,al,ah=cell;b=(bl+bh)/2;t=(tl+th)/2;a=(al+ah)/2
  A=rotation(b,t);q=dq0+a*dM;s=ds0+a*dS;e=q+s@(A.T-np.eye(3))
  change=(np.radians((bh-bl+th-tl)/2))*sv+((ah-al)/2)*av
  norm=np.linalg.norm(e,axis=-1);area=np.linalg.norm(np.cross(e[:,0],e[:,1]),axis=-1)
  lower=area-norm[:,0]*change[:,1]-norm[:,1]*change[:,0]-change[:,0]*change[:,1]
  upper=norm+change
  ec=upper[:,0]*de[:,1]+upper[:,1]*de[:,0]+de[:,0]*de[:,1]
  # If ec ≤ sin(3°)*lower then normal angle≤3°, orientation preserved and noncollapse over full box.
  ok=(lower>0)&(ec<=np.sin(np.radians(3))*lower)
  return bool(np.all(ok)),float(lower.min()),float(np.max(np.where(lower>0,ec/np.maximum(lower,1e-30),np.inf)))
 cells=[]
 for b0,b1 in zip(np.linspace(0,85,7)[:-1],np.linspace(0,85,7)[1:]):
  for t0,t1 in zip(np.linspace(-45,45,7)[:-1],np.linspace(-45,45,7)[1:]):
   for a0,a1 in [(0,.5),(.5,1)]:cells.append((b0,b1,t0,t1,a0,a1))
 ok=0;unknown=0;refined=0;unknownvol=0.;acceptedvol=0.
 def vol(c):return (c[1]-c[0])*(c[3]-c[2])*(c[5]-c[4])/(85*90)
 for cell in cells:
  if check(cell)[0]:ok+=1;acceptedvol+=vol(cell);continue
  # Split into 8 subcells once; preserve unresolved regions instead of blanket approval.
  refined+=1;b0,b1,t0,t1,a0,a1=cell;bm=(b0+b1)/2;tm=(t0+t1)/2;am=(a0+a1)/2
  for x,y in [(b0,bm),(bm,b1)]:
   for z,w in [(t0,tm),(tm,t1)]:
    for r,s in [(a0,am),(am,a1)]:
     c2=(x,y,z,w,r,s)
     if check(c2)[0]:ok+=1;acceptedvol+=vol(c2)
     else:unknown+=1;unknownvol+=vol(c2)
 return dict(accepted_cells=ok,unresolved_cells=unknown,refined_coarse=refined,accepted_volume=acceptedvol,unresolved_volume=unknownvol)
def mesh_write(f,label,P,n,tri):
 used=np.unique(tri);remap=np.full(len(P),-1,int);remap[used]=np.arange(len(used))
 f.write(f'{label} {len(used)} {len(tri)}\n');np.savetxt(f,np.column_stack([P[used],n[used]]),fmt='%.10g');np.savetxt(f,remap[tri],fmt='%d')
if __name__=='__main__':
 for kind in ['smooth','wrinkle','sculpt','rough']:
  for seed in range(2):
   d=generate(kind,seed);s=candidates(d)
   if s is None:print(json.dumps(dict(kind=kind,seed=seed,refused=True)),flush=True);continue
   c,bits,pb,Q,qp,qm,qw,no=s;bp,bm,bw=bits
   test=pose_quality(d,c,HELD);ext=pose_quality(d,c,EXT)
   st={'P':stream(qp,bp,3),'D':stream(qm,bm,3),'W':stream(qw,bw,1)}
   for k,q in no.items():st[k]=stream(q,16,2)
   # UV and two tangent handedness bits per vertex are fully counted; constant skin bone IDs implicit.
   extra=4*len(qp)+(2*len(qp)+7)//8
   total=sum(x['selected'] for x in st.values())+extra;direct=sum(x['raw'] for x in st.values())+extra
   guard=cell_guard(d,c)
   # Store represented source/decoded positions for later exact-budget geometry controls.
   np.savez(f'packed_{kind}_{seed}.npz',**{k:c[k]for k in ['P','D','W','N','T','N1','T1','UV']})
   print(json.dumps(dict(kind=kind,seed=seed,bits=bits,verts=len(qp),tris=len(F),pos_bound=pb,train=Q,held=test,extreme=ext,streams=st,extra=extra,total=total,direct=direct,cell_guard=guard)),flush=True)

from generate import *
import math
def unit(v):
 n=np.linalg.norm(v,axis=-1,keepdims=True);return v/np.maximum(n,1e-30)
def ref_eval(P,p):
 a=np.minimum(np.floor(p[:,0]*N).astype(int),N-1);b=np.minimum(np.floor(p[:,1]*N).astype(int),N-1)
 u=(p[:,0]*N-a)[:,None];v=(p[:,1]*N-b)[:,None]
 A=P[a,b];B=P[a+1,b];C=P[a,b+1];D=P[a+1,b+1]
 return np.where(u>=v,A+(B-A)*u+(D-B)*v,A+(D-C)*u+(C-A)*v)
def ref_normal(P):
 A=P[:-1,:-1];B=P[1:,:-1];C=P[:-1,1:];D=P[1:,1:]
 return unit(np.stack([np.cross(B-A,D-A),np.cross(D-A,C-A)],2))
def dp_dir(P):
 n=len(P);C=np.zeros((n,n))
 for a in range(n-1):
  for b in range(a+1,n):
   t=np.arange(b-a+1)[:,None,None]/(b-a)
   C[a,b]=np.linalg.norm(P[a:b+1]-(P[a]*(1-t)+P[b]*t),axis=-1).max()
 D=np.full((n,n),np.inf);prev=np.full((n,n),-1,int);D[0,0]=0
 for k in range(1,n):
  for b in range(k,n):
   a=np.arange(k-1,b);vs=np.maximum(D[k-1,a],C[a,b]);u=np.argmin(vs);D[k,b]=vs[u];prev[k,b]=a[u]
 ans={}
 for k in range(1,n):
  j=n-1;knots=[j]
  for l in range(k,0,-1):
   j=prev[l,j];knots.append(int(j))
  ans[k]=(np.array(knots[::-1]),D[k,n-1])
 return ans
def cert(P,kx,ky,Z,refN):
 e=0.;ang=0.;sing=0
 for i,(ax,bx) in enumerate(zip(kx[:-1],kx[1:])):
  for j,(ay,by) in enumerate(zip(ky[:-1],ky[1:])):
   dx=bx-ax;dy=by-ay;A=Z[i,j];B=Z[i+1,j];C=Z[i,j+1];D=Z[i+1,j+1]
   xx,yy=np.meshgrid(np.arange(ax,bx+1),np.arange(ay,by+1),indexing='ij');u=((xx-ax)/dx)[...,None];v=((yy-ay)/dy)[...,None]
   pred=np.where(u>=v,A+(B-A)*u+(D-B)*v,A+(D-C)*u+(C-A)*v)
   e=max(e,float(np.linalg.norm(P[ax:bx+1,ay:by+1]-pred,axis=-1).max()))
   ts=list(np.arange(1,dx)/dx)+list(np.arange(1,dy)/dy)
   if dx!=dy:
    a=ax-ay;b=bx-by;ts.extend((np.arange(min(a,b)+1,max(a,b))-a)/(b-a))
   ts=np.array(ts)
   if len(ts):
    q=np.stack([(ax+dx*ts)/N,(ay+dy*ts)/N],1)
    e=max(e,float(np.linalg.norm(ref_eval(P,q)-(A+(D-A)*ts[:,None]),axis=-1).max()))
   ss=(xx[:-1,:-1]-ax)*dy-(yy[:-1,:-1]-ay)*dx
   pos=np.stack([np.maximum.reduce([ss,ss+dy,ss+dy-dx])>0,np.maximum.reduce([ss,ss+dy-dx,ss-dx])>0],2)
   neg=np.stack([np.minimum.reduce([ss,ss+dy,ss+dy-dx])<0,np.minimum.reduce([ss,ss+dy-dx,ss-dx])<0],2)
   rn=refN[ax:bx,ay:by]
   cn=np.array([np.cross(B-A,D-A),np.cross(D-A,C-A)])
   if np.any(np.linalg.norm(cn,axis=1)<1e-10):sing+=1;continue
   for mask,n in zip([pos,neg],unit(cn)):
    r=rn[mask]
    if len(r):ang=max(ang,float(np.degrees(np.arccos(np.clip((r@n).min(),-1,1)))))
 return e,ang,sing
def packed(r,C,a,b,kx,ky):
 # Actual represented float32 arithmetic with half profile and 2x frame vectors; axial centers fp32.
 rr=r[kx].astype(np.float16).astype(np.float32)
 aa=a[ky].astype(np.float16).astype(np.float32);bb=b[ky].astype(np.float16).astype(np.float32);cc=C[ky].astype(np.float32)
 P=(cc[None,:,:]+rr[:,None,0,None]*aa[None,:,:]+rr[:,None,1,None]*bb[None,:,:]).astype(np.float32).astype(float)
 P[-1]=P[0]
 return P
def idx_mesh(kx,ky):
 nx=len(kx);ny=len(ky);out=[]
 for i in range(nx-1):
  for j in range(ny-1):
   a=i*ny+j;b=(i+1)*ny+j;c=a+1;d=b+1;out.extend([(a,q,b) for q in [d]]+[(a,c,d)]) # outward Godot winding
 return np.array(out)
def candidates(P,r,C,a,b,budget,refN):
 dx=dp_dir(P);dy=dp_dir(P.transpose(1,0,2))
 opts=[]
 for nx,(kx,ex) in dx.items():
  for ny,(ky,ey) in dy.items():
   if nx>=8 and 2*nx*ny<=budget:opts.append((ex+ey,2*nx*ny,kx,ky))
 opts=sorted(opts,key=lambda a:(a[0],a[1]))[:5]
 out=[]
 for _,t,kx,ky in opts:
  z=P[np.ix_(kx,ky)];c=cert(P,kx,ky,z,refN)
  out.append((c,t,kx,ky,z))
 # strongest direct sample comparator among same five choices, height objective (normal separate).
 c,t,kx,ky,z=min(out,key=lambda q:(q[0][0],q[1]))
 pk=packed(r,C,a,b,kx,ky);pc=cert(P,kx,ky,pk,refN)
 return kx,ky,z,pk,c,pc,t
def mesh_write(f,label,P,n,tri):
 p=P.reshape(-1,3);nn=n.reshape(-1,3)
 # Compact referenced vertex subset; emitted triangle order preserved.
 used=np.unique(tri);remap=np.full(len(p),-1,int);remap[used]=np.arange(len(used))
 f.write(f'{label} {len(used)} {len(tri)}\n')
 np.savetxt(f,np.column_stack([p[used],nn[used]]),fmt='%.10g')
 np.savetxt(f,remap[tri],fmt='%d')
native={(x['kind'],int(x['seed'])):x['lods']for x in map(json.loads,open('native_lods.jsonl'))}
raw=[]
for kind in ['flute','grip','bend','rope','dent','irregular']:
 for seed in range(2):
  P,r,C,a,b=generate(kind,seed);nr=normals(P);refN=ref_normal(P)
  with open(f'mesh_{kind}_{seed}.txt','w') as f:
   mesh_write(f,'ref',P,nr,F[:,[0,2,1]])
   for budget in [128,512,2048]:
    kx,ky,z,pk,c,pc,t=candidates(P,r,C,a,b,budget,refN)
    tri=idx_mesh(kx,ky);nk=nr[np.ix_(kx,ky)]
    mesh_write(f,f'direct{budget}',z,nk,tri);mesh_write(f,f'packed{budget}',pk,nk,tri)
    # nearest <= budget, else closest available above, record fairness.
    lods=native[kind,seed];good=[q for q in lods if len(q['indices'])//3<=budget]
    q=max(good,key=lambda q:len(q['indices'])) if good else min(lods,key=lambda q:len(q['indices']))
    tr=np.array(q['indices']).reshape(-1,3)
    mesh_write(f,f'native{budget}',P,nr,tr)
    # storage for positions and axis knot indices only, no normals/material/index buffers (shared implicit topology).
    packed_bytes=5*len(kx)+25*len(ky) # two half profile+one index; 3 f32 center+6 half frame+one index
    raw_bytes=12*len(kx)*len(ky)+len(kx)+len(ky)
    row=dict(kind=kind,seed=seed,budget=budget,tri=t,native_tri=len(tr),native_lod_size=q['size'],knots=[len(kx),len(ky)],direct_bound=c[0],direct_normal=c[1],direct_singular=c[2],packed_bound=pc[0],packed_normal=pc[1],packed_singular=pc[2],packed_bytes=packed_bytes,raw_position_bytes=raw_bytes)
    print(json.dumps(row),flush=True)

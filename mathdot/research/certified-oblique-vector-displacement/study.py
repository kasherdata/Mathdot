import numpy as np,zlib,json
from fractions import Fraction
N=128;M=N+1;W=.44;H=.38;PI=np.pi
def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-30)
def source(kind):
 u,v=np.meshgrid(np.linspace(0,1,M),np.linspace(0,1,M),indexing='ij');e=np.sin(PI*u)**2*np.sin(PI*v)**2
 h=.046*e*(.55+.45*np.cos(2*PI*(5*u+.15*np.sin(2*PI*v))))*(.88+.12*np.cos(6*PI*v))
 kx=-1.8;ky=.25
 if kind in ('ornate','ornate_chip'):
  rng=np.random.default_rng(724);z=np.zeros_like(u)
  for j in range(38):
   a=rng.integers(3,29);b=rng.integers(-27,28);phase=rng.uniform(0,2*PI)
   x0=rng.uniform(.1,.9);y0=rng.uniform(.1,.9);width=rng.uniform(.10,.42);win=np.exp(-((u-x0)**2+(v-y0)**2)/width**2)
   z+=win*np.sin(2*PI*(a*u+b*v)+phase)/4
  h=.038*e*(.55+.45*np.tanh(1.5*z))
 dx=kx*h;dy=ky*h
 if kind in ('varying','chip','shear','rough'):
  dx=h*(kx+.18*(2*v-1)+.08*(2*u-1)+.06*(2*v-1)**2)
  dy=h*(ky+.12*(2*u-1)-.07*(2*v-1)+.03*(2*u-1)*(2*v-1))
 if kind in ('ornate','ornate_chip'):
  dx=h*(kx+.085*(2*v-1)+.06*(2*u-1)+.03*(2*v-1)**2)
  dy=h*(ky+.07*(2*u-1)-.045*(2*v-1)+.02*(2*u-1)*(2*v-1))
  if kind=='ornate_chip':
   dx+=.00035*e*np.sin(2*PI*(27*u+19*v));dy+=.00025*e*np.cos(2*PI*(11*u-29*v))
 if kind=='chip':
  dx+=.0007*e*np.sin(2*PI*(17*u+6*v));dy+=.0005*e*np.cos(2*PI*(7*u-13*v))
  h+=.002*e*np.sin(2*PI*(13*u+5*v))**2
 if kind=='shear':
  dx+=1.15*W*(v-.5);dy-=1.15*H*(u-.5)
 if kind=='rough':
  dx+=.008*e*np.sin(2*PI*(11*u+9*v));dy+=.007*e*np.cos(2*PI*(12*u-10*v))
 if kind=='height':dx=np.zeros_like(h);dy=np.zeros_like(h);kx=ky=0
 if kind=='bad_cross':
  dx=.105*np.sin(2*PI*u);dy=np.zeros_like(h);h=np.zeros_like(h);kx=ky=0
 B=np.stack([W*(u-.5),H*(v-.5),np.zeros_like(u)],-1);D=np.stack([dx,dy,h],-1);P=B+D
 F=[]
 for i in range(N):
  for j in range(N):
   a=i*M+j;b=(i+1)*M+j;c=(i+1)*M+j+1;d=i*M+j+1;F.extend([[a,b,c],[a,c,d]])
 return u,v,B,D,P,np.array(F,np.int32),np.array([kx,ky])
def geomnormal(P,F):
 X=P.reshape(-1,3)[F];A=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]);n=np.zeros((P.size//3,3))
 for i in range(3):np.add.at(n,F[:,i],A)
 return unit(n),A
def metrics(P,Q,F):
 e=np.linalg.norm(P-Q,axis=-1);_,A=geomnormal(P,F);_,B=geomnormal(Q,F);dot=np.sum(unit(A)*unit(B),axis=1);a=np.degrees(np.arccos(np.clip(dot,-1,1)))
 return dict(pos_rms=float(np.sqrt(np.mean(e*e))),pos_max=float(e.max()),normal_p95=float(np.percentile(a,95)),normal_max=float(a.max()),normal_nonpositive=int(np.count_nonzero(dot<=0)),eligible=bool(e.max()<=8e-5 and a.max()<=2))
def projection(P,k):
 q=P[...,:2]-P[...,2,None]*k
 a=q[1:,:-1]-q[:-1,:-1];b=q[1:,1:]-q[1:,:-1];c=q[1:,1:]-q[:-1,1:];d=q[:-1,1:]-q[:-1,:-1]
 J=np.stack([np.stack([a*N/W,b*N/H],-1),np.stack([c*N/W,d*N/H],-1)])
 S=(J+np.swapaxes(J,-1,-2))*.5;m=np.linalg.eigvalsh(S)[...,0]
 return dict(projected_mu=float(m.min()),frobenius=float(np.linalg.norm(J-np.eye(2),axis=(-2,-1)).max()),negative_xy=int(np.count_nonzero(np.linalg.det(np.stack([np.stack([P[1:,:-1,:2]-P[:-1,:-1,:2],P[1:,1:,:2]-P[1:,:-1,:2]],-1),np.stack([P[1:,1:,:2]-P[:-1,1:,:2],P[:-1,1:,:2]-P[:-1,:-1,:2]],-1)]))<0)))
def qs(A,b,scale=None):
 A=np.asarray(A,float)
 if scale is None:scale=np.max(abs(A),axis=(0,1)) if A.ndim==3 else float(np.max(abs(A)))
 scale=np.asarray(scale,np.float32).astype(float)
 scale=np.where(scale>0,scale,1.)
 if b==0:return np.zeros_like(A),np.zeros(A.shape,dtype=np.int32),scale
 high=(1<<(b-1))-1;q=np.clip(np.rint(A/scale*high),-high,high).astype(np.int32)
 return q.astype(float)*scale/high,q,scale
def bits(q,b):
 if b==0:return b''
 mod=(1<<b)-1;a=(q.astype(np.int64)&mod).reshape(-1);x=((a[:,None]>>np.arange(b))&1).astype(np.uint8)
 return np.packbits(x.ravel(),bitorder='little').tobytes()
def pred(q,b):
 if b==0:return b''
 x=q.astype(np.int64)
 if x.ndim>=2:x=np.diff(np.diff(x,axis=0,prepend=np.zeros_like(x[:1])),axis=1,prepend=np.zeros_like(x[:,:1]))
 else:x=np.diff(x,prepend=0)
 # modular differences reversible, same b bits
 return bits(x,b)
def sizes(parts,meta):
 raw=b''.join(bits(q,b)for q,b in parts)+meta;p=b''.join(pred(q,b)for q,b in parts)+meta
 return dict(raw=len(raw),zlib=min(len(zlib.compress(raw,9)),len(zlib.compress(p,9))),zlib_original=len(zlib.compress(raw,9)),zlib_predictive=len(zlib.compress(p,9)))
def gridpack(D,b):
 Q,q,s=qs(D,b);return Q,sizes([(q,b)],s.astype(np.float32).tobytes())
def design(u,v,h):
 return np.stack([np.ones_like(u),u,v,h,h*u,h*v,h*u*v,h*u*u,h*v*v],-1)
def candidate(u,v,D,b):
 h,hq,hs=qs(D[...,2],16);xy=D[...,:2];edge=np.ones((M,M),bool)
 # deterministic shared seam: borders and both chart crossing lines
 edge[1:N//2,1:N//2]=False;edge[1:N//2,N//2+1:N]=False;edge[N//2+1:N,1:N//2]=False;edge[N//2+1:N,N//2+1:N]=False
 sglob=np.max(abs(xy),axis=(0,1)).astype(np.float32);edgeQ,edgeI,es=qs(xy[edge].reshape(-1,1,2),16,sglob)
 out=np.zeros_like(D);out[...,2]=h;parts=[(hq,16),(edgeI.reshape(-1,2),16)];meta=[hs.astype(np.float32).tobytes(),es.astype(np.float32).tobytes()];before={}
 for i in [0,N//2]:
  for j in [0,N//2]:
   sl=(slice(i,i+N//2+1),slice(j,j+N//2+1));U=u[sl];V=v[sl]
   B=design(U,V,D[sl][...,2]);c=np.linalg.lstsq(B.reshape(-1,9),xy[sl].reshape(-1,2),rcond=1e-10)[0].astype(np.float32).astype(float)
   E=design(U,V,h[sl])@c;before[(i,j)]=E.copy()
   r=xy[sl][1:-1,1:-1]-E[1:-1,1:-1];R,I,s=qs(r,b);out[i+1:i+N//2,j+1:j+N//2,:2]=E[1:-1,1:-1]+R
   parts.append((I,b));meta.extend([c.astype(np.float32).tobytes(),s.astype(np.float32).tobytes()])
 out[edge,:2]=edgeQ.reshape(-1,2)
 seam_pre=max(np.max(np.linalg.norm(before[0,0][-1]-before[N//2,0][0],axis=-1)),np.max(np.linalg.norm(before[0,0][:,-1]-before[0,N//2][:,0],axis=-1)),np.max(np.linalg.norm(before[N//2,0][:,-1]-before[N//2,N//2][:,0],axis=-1)),np.max(np.linalg.norm(before[0,N//2][-1]-before[N//2,N//2][0],axis=-1)))
 return out,dict(**sizes(parts,b''.join(meta)),seam_before=float(seam_pre),seam_after=0.,residual_bits=b)
def pca(D,rank,b):
 m=D.reshape(-1,3).mean(0).astype(np.float32).astype(float);X=D-m;_,_,V=np.linalg.svd(X.reshape(-1,3),full_matrices=False);V=V[:rank].astype(np.float32).astype(float)
 q0=X@V.T;Z,q,s=qs(q0,b);return m+Z@V,sizes([(q,b)],m.astype(np.float32).tobytes()+V.astype(np.float32).tobytes()+s.astype(np.float32).tobytes())
def svd(D,rank,bits0):
 X=D.reshape(M,3*M);U,S,V=np.linalg.svd(X,full_matrices=False);A=U[:,:rank]*np.sqrt(S[:rank]);B=np.sqrt(S[:rank,None])*V[:rank]
 ty=np.float16 if bits0==16 else np.float32;A=A.astype(ty);B=B.astype(ty);p=A.tobytes()+B.tobytes();Q=(A.astype(float)@B.astype(float)).reshape(M,M,3)
 return Q,dict(raw=len(p),zlib=len(zlib.compress(p,9)),zlib_original=len(zlib.compress(p,9)),zlib_predictive=len(zlib.compress(p,9)))
def fullpos(P,b):
 Q,q,s=qs(P,b);return Q,sizes([(q,b)],s.astype(np.float32).tobytes())
def models(kind):
 u,v,B,D,P,F,k=source(kind);rows=[];model={}
 for r in [0,4,6,8,10,12,16]:
  X,z=candidate(u,v,D,r);name='director'+str(r);rows.append((name,B+X,z));model[name]=B+X
 for b in [8,10,12,16]:
  X,z=gridpack(D,b);rows.append(('vector'+str(b),B+X,z));model['vector'+str(b)]=B+X
  Q,z=fullpos(P,b);rows.append(('fullpos'+str(b),Q,z));model['fullpos'+str(b)]=Q
 for r in [1,2,3]:
  for b in [8,12,16]:
   X,z=pca(D,r,b);rows.append((f'pca{r}_{b}',B+X,z));model[f'pca{r}_{b}']=B+X
 for r in [2,4,8,16,32,64]:
  for b in [16,32]:
   X,z=svd(D,r,b);rows.append((f'svd{r}_{b}',B+X,z));model[f'svd{r}_{b}']=B+X
 h,hq,hs=qs(D[...,2],16);Q=B.copy();Q[...,2]=h;rows.append(('scalar',Q,sizes([(hq,16)],hs.astype(np.float32).tobytes())));model['scalar']=Q
 result=[]
 for name,Q,z in rows:
  a=metrics(P,Q,F);g=projection(Q,k);a['eligible']=bool(a['eligible'] and g['projected_mu']>.0625);result.append(dict(kind=kind,method=name,**z,**a,**g))
 return (u,v,B,D,P,F,k),model,result
def run(families=None):
 for kind in (families or ['constant','varying','chip','shear','height','rough','bad_cross','ornate','ornate_chip']):
  (u,v,B,D,P,F,k),m,z=models(kind);g=projection(P,k);print(json.dumps(dict(kind=kind,method='source',**g)),flush=True)
  for a in z:print(json.dumps(a),flush=True)
  # Save best qualifying representation by raw (GPU resident) and actual compressed transport.
  np.savez_compressed(kind+'.npz',P=P,F=F,B=B,k=k,**m)
if __name__=='__main__':
 import sys
 run(sys.argv[1:] or None)

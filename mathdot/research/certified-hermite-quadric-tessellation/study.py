import numpy as np,json,subprocess
from scipy.spatial import ConvexHull
PI=np.pi
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
def icosphere(level):
 a=(1+np.sqrt(5))/2;V=[]
 for u in [-1,1]:
  for v in [-a,a]:V.extend([[0,u,v],[u,v,0],[v,0,u]])
 P=unit(np.array(V,float));F=ConvexHull(P).simplices.copy()
 for i,f in enumerate(F):
  if np.dot(np.cross(P[f[1]]-P[f[0]],P[f[2]]-P[f[0]]),P[f[0]])<0:F[i,[1,2]]=F[i,[2,1]]
 for _ in range(level):
  out=[];D={};v=list(P)
  def mid(a,b):
   k=tuple(sorted([a,b]))
   if k not in D:D[k]=len(v);v.append(unit(P[a]+P[b]))
   return D[k]
  for a,b,c in F:
   d,e,g=mid(a,b),mid(b,c),mid(c,a);out.extend([[a,d,g],[d,b,e],[g,e,c],[d,e,g]])
  P=np.array(v);F=np.array(out)
 return P,F
def bary(n):
 B=[];idx={}
 for i in range(n+1):
  for j in range(n+1-i):idx[i,j]=len(B);B.append([1-(i+j)/n,i/n,j/n])
 F=[]
 for i in range(n):
  for j in range(n-i):
   F.append([idx[i,j],idx[i+1,j],idx[i,j+1]])
   if i+j<n-1:F.append([idx[i+1,j],idx[i+1,j+1],idx[i,j+1]])
 return np.array(B),np.array(F)
def transform_shape(q,k):
 if k in ('sphere','hidden'):return q*.25,q
 if k=='ellipsoid':
  # affine ellipsoid with rotation/shear (exact smooth source)
  M=np.array([[.31,.037,.012],[.018,.18,.021],[.011,-.017,.255]]);P=q@M.T+[.023,-.012,.018];N=unit(q@np.linalg.inv(M));return P,N
 x,y,z=q[...,0],q[...,1],q[...,2];r=.25*(1+.16*(x**3-3*x*y*y)+.16*z*z+.05*np.sin(7*z))
 grad=.25*np.stack([.48*(x*x-y*y),-.96*x*y,.32*z+.35*np.cos(7*z)],-1);g=grad-q*np.sum(grad*q,axis=-1,keepdims=True)
 return q*r[...,None],unit(r[...,None]*q-g)
def source_sphere(U,b,k):
 q=unit(np.einsum('...i,ij->...j',b,U));P,N=transform_shape(q,k)
 if k=='hidden':
  d=.013*(27*np.prod(b,axis=-1))**2
  P=q*(.25+d[...,None])
  # analytic derivative in local barycentric coordinates
  x=b[...,1];y=b[...,2];w=b[...,0];g=27*w*x*y;du=27*y*(w-x);dv=27*x*(w-y);ddx=.026*g*du;ddy=.026*g*dv
  Q=np.einsum('...i,ij->...j',b,U);r=np.linalg.norm(Q,axis=-1,keepdims=True);a=U[1]-U[0];c=U[2]-U[0];qx=(a-q*np.sum(q*a,axis=-1,keepdims=True))/r;qy=(c-q*np.sum(q*c,axis=-1,keepdims=True))/r
  X=(.25+d)[...,None]*qx+ddx[...,None]*q;Y=(.25+d)[...,None]*qy+ddy[...,None]*q;N=unit(np.cross(X,Y))
 return P,N
def torus_uv(uv):
 a,b=uv[...,0],uv[...,1];R=.22;r=.073;P=np.stack([(R+r*np.cos(b))*np.cos(a),(R+r*np.cos(b))*np.sin(a),r*np.sin(b)],-1);N=np.stack([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)],-1);return P,N
def make(k,lev=1):
 if k in ('sphere','ellipsoid','lobed','hidden'):
  U,F=icosphere(lev);P,N=transform_shape(U,k);groups=np.zeros(len(F),int);return P.astype(np.float32).astype(float),F,N[F].astype(np.float32).astype(float),groups,[U[f]for f in F]
 if k=='torus':
  na=12;nb=6;U=np.array([[a*2*PI/na,b*2*PI/nb]for a in range(na)for b in range(nb)]);P,N=torus_uv(U);F=[];params=[]
  for a in range(na):
   for b in range(nb):
    ids=[a*nb+b,((a+1)%na)*nb+b,((a+1)%na)*nb+(b+1)%nb,a*nb+(b+1)%nb];uv=np.array([[a,b],[a+1,b],[a+1,b+1],[a,b+1]])*[2*PI/na,2*PI/nb]
    for f in [[0,1,2],[0,2,3]]:F.append(np.array(ids)[f]);params.append(uv[f])
  F=np.array(F);return P.astype(np.float32).astype(float),F,N[F].astype(np.float32).astype(float),np.zeros(len(F),int),params
 # Cylinder with actual hard cap rim; positions shared but per-corner normals discontinuous.
 na=12;nz=4;rad=.20;L=.41;P=np.array([[rad*np.cos(a*2*PI/na),rad*np.sin(a*2*PI/na),-L/2+z*L/nz]for z in range(nz+1)for a in range(na)]);P=np.vstack([P,[0,0,-L/2],[0,0,L/2]])
 F=[];N=[];G=[];params=[]
 for z in range(nz):
  for a in range(na):
   j=(a+1)%na;ids=[z*na+a,z*na+j,(z+1)*na+j,(z+1)*na+a];uv=np.array([[a,z],[a+1,z],[a+1,z+1],[a,z+1]])*[2*PI/na,L/nz];uv[:,1]-=L/2
   for f in [[0,1,2],[0,2,3]]:
    F.append(np.array(ids)[f]);u=uv[f];N.append(np.stack([np.cos(u[:,0]),np.sin(u[:,0]),np.zeros(3)],1));G.append(0);params.append(u)
 for side in [0,1]:
  off=nz*na if side else 0;center=len(P)-2+side
  for a in range(na):
   j=(a+1)%na;f=[center,off+a,off+j]if side else[center,off+j,off+a]
   F.append(f);N.append(np.tile([0,0,1 if side else-1],(3,1)));G.append(1+side);params.append(P[f])
 return P.astype(np.float32).astype(float),np.array(F),np.array(N).astype(np.float32).astype(float),np.array(G),params
def ref(k,params,g,B):
 if k in ('sphere','ellipsoid','lobed','hidden'):return source_sphere(params,B,k)
 if k=='torus':return torus_uv(B@params)
 if g==0:
  z=B@params[:,1];q=unit(B@np.stack([np.cos(params[:,0]),np.sin(params[:,0])],1));return np.c_[.2*q,z],np.c_[q,np.zeros_like(z)]
 # radial cap sector exactly circular rim (center and two original endpoints).
 C=params[0];a=B[:,1]+B[:,2];q=B[:,1,None]*(params[1]-C)+B[:,2,None]*(params[2]-C);P=C+unit(q)*(.2*a[:,None]);N=np.tile([0,0,-1 if g==1 else 1],(len(B),1));return P,N
def fit(P,N,rank=3):
 c=P.mean(0);sc=max(np.linalg.norm(P-c,axis=1));X=(P-c)/sc
 rows=[]
 for x,n in zip(X,N):
  u,v,w=x;K=np.array([[u,0,0,v,w,0,1,0,0,0],[0,v,0,u,0,w,0,1,0,0],[0,0,w,0,u,v,0,0,1,0]])
  rows.append([u*u,v*v,w*w,2*u*v,2*u*w,2*v*w,2*u,2*v,2*w,1])
  rows.extend(np.cross(n,K.T).T)
 D=np.array(rows);_,S,V=np.linalg.svd(D,full_matrices=False);z=V[-1];A=np.array([[z[0],z[3],z[4]],[z[3],z[1],z[5]],[z[4],z[5],z[2]]]);b=z[6:9];k=z[9]
 if np.trace(A)<0:A=-A;b=-b;k=-k
 W,E=np.linalg.eigh(A);sel=W>max(W[-1]*1e-5,1e-12);ok=np.count_nonzero(sel)==rank and W[0]>-W[-1]*1e-5
 if not ok:return None,dict(reason='rank',eigs=W.tolist(),sratio=float(S[-1]/S[-2]))
 W1=np.where(sel,W,0);A=(E*W1)@E.T;ci=-np.linalg.pinv(A,rcond=1e-5)@b;lev=ci@A@ci-k
 if lev<=0:return None,dict(reason='level')
 C=c+sc*ci;Q=A/(lev*sc*sc);Proj=(E[:,sel]@E[:,sel].T);Y=P-C;g=np.sqrt(np.maximum(0,np.einsum('ni,ij,nj->n',Y,Q,Y)));M=unit(Y@Q);e=float(np.max(abs(g-1)));a=float(np.max(np.degrees(np.arccos(np.clip(np.sum(M*unit(N),axis=1),-1,1)))));ratio=float(S[-1]/max(S[-2],1e-30))
 stats=dict(gauge_error=e,normal_error=a,sratio=ratio,eigs=(W1/(lev*sc*sc)).tolist(),center=C.tolist())
 if e>2e-5 or a>.01 or ratio>1e-3:return None,stats
 return (C,Q,Proj),stats
def radial(p,B,fit):
 C,A,J=fit;Y=p-C;g=np.sqrt(np.maximum(0,np.einsum('ni,ij,nj->n',Y,A,Y)));q=B@Y;rad=q@J;gain=B@g;den=np.sqrt(np.maximum(1e-30,np.einsum('ni,ij,nj->n',q,A,q)));P=C+q-rad+rad*(gain/den)[:,None];N=unit((P-C)@A);return P,N
def incidence(P,F,N):
 E={}
 for i,f in enumerate(F):
  for a,b in [(0,1),(1,2),(2,0)]:
   x,y=f[a],f[b];k=tuple(sorted([x,y]));nr=np.stack([N[i,a],N[i,b]])if x<y else np.stack([N[i,b],N[i,a]])
   E.setdefault(k,[]).append((i,nr))
 return {k:len(v)!=2 or np.max(abs(v[0][1]-v[1][1]))>1e-4 for k,v in E.items()}
def pn(p,n,hard,B):
 q=B@p;C={}
 for i,j in [(0,1),(1,2),(2,0),(1,0),(2,1),(0,2)]:
  d=p[j]-p[i];C[i,j]=(2*p[i]+p[j]-(0 if hard[min(i,j),max(i,j)]else d@n[i])*n[i])/3
 E=np.mean(list(C.values()),0);V=p.mean(0);center=E+.5*(E-V)
 P=sum(B[:,i,None]**3*p[i]for i in range(3))+sum(3*B[:,i,None]**2*B[:,j,None]*v for (i,j),v in C.items())+6*np.prod(B,axis=1)[:,None]*center
 # Standard quadratic PN normals, edge correction known Vlachos method.
 A=sum(B[:,i,None]**2*n[i]for i in range(3))
 for i,j in [(0,1),(1,2),(0,2)]:
  d=p[j]-p[i];r=unit(n[i]+n[j]-d*(2*(d@(n[i]+n[j]))/max(d@d,1e-30)));A+=2*B[:,i,None]*B[:,j,None]*r
 return P,unit(A)
def phong(p,n,hard,B,alpha=1):
 P=B@p
 # pairwise expansion of ordinary weighted tangent projection, explicitly linear on hard edges
 C=np.zeros_like(P)
 for i,j in [(0,1),(0,2),(1,2)]:
  if not hard[i,j]:
   d=p[j]-p[i];C-=B[:,i,None]*B[:,j,None]*((d@n[i])*n[i]-(d@n[j])*n[j])
 return P+alpha*C,unit(B@n)
def nagata(p,n,hard,B):
 T=B@p
 for i,j in [(0,1),(0,2),(1,2)]:
  if hard[i,j]:continue
  d=p[j]-p[i];M=np.stack([n[i],n[j]]);v=np.array([n[i]@d,-n[j]@d]);c=np.linalg.pinv(M,rcond=1e-4)@v
  # Singular normal pairs or extreme curvature: conventional bounded fall back chord on edge.
  if np.linalg.norm(c)>2*np.linalg.norm(d)or np.linalg.norm(M@c-v)>1e-7:continue
  T-=B[:,i,None]*B[:,j,None]*c
 return T,unit(B@n)
def candidate(p,n,hard,B,fit,g,k,allow):
 if allow and fit is not None:
  if k=='cylinder' and g!=0:
   C=p[0];w=B[:,1]+B[:,2];Y=B[:,1,None]*(p[1]-C)+B[:,2,None]*(p[2]-C)
   # Canonical boundary uses same fitted cylindrical radial gauge as side; cap radial interpolation.
   U=(B[:,1:] / np.maximum(w[:,None],1e-30));Uv=np.where(w[:,None]>1e-30,U,np.array([1.,0.]))
   Rr,_=radial(p[1:],Uv,fit);P=C+(Rr-C)*w[:,None];return P,unit(B@n)
  return radial(p,B,fit)
 return pn(p,n,hard,B)
def evalpatch(k,p,n,hard,B,fit,g,allow,method):
 if method=='ref':raise RuntimeError
 if method=='linear':return B@p,unit(B@n)
 if method=='pn':return pn(p,n,hard,B)
 if method=='phong':return phong(p,n,hard,B,.75)
 if method=='phong1':return phong(p,n,hard,B,1.)
 if method=='nagata':return nagata(p,n,hard,B)
 if method=='candidate':return candidate(p,n,hard,B,fit,g,k,allow)
 raise ValueError(method)
def geomnormal(k,p,n,H,B,fit,g,allow,method):
 e=1e-5;dx=np.array([-e,e,0]);dy=np.array([-e,0,e]);X=evalpatch(k,p,n,H,B+dx,fit,g,allow,method)[0]-evalpatch(k,p,n,H,B-dx,fit,g,allow,method)[0];Y=evalpatch(k,p,n,H,B+dy,fit,g,allow,method)[0]-evalpatch(k,p,n,H,B-dy,fit,g,allow,method)[0];return unit(np.cross(X,Y))
def mesh(k,P,F,N,G,params,hard,fit,allow,n,method):
 B,T=bary(n);ps=[];ns=[];fs=[];off=0
 for i,f in enumerate(F):
  H=np.zeros((3,3),bool)
  for a,b in [(0,1),(0,2),(1,2)]:H[a,b]=hard[tuple(sorted([f[a],f[b]]))]
  if method=='ref':p,z=ref(k,params[i],G[i],B)
  else:
   m=method.replace('_geom','');p,z=evalpatch(k,P[f],unit(N[i]),H,B,fit,G[i],allow,m)
   if method.endswith('_geom'):z=geomnormal(k,P[f],unit(N[i]),H,B,fit,G[i],allow,m)
  ps.append(p);ns.append(z);fs.append(T+off);off+=len(B)
 return np.concatenate(ps),np.concatenate(ns),np.concatenate(fs)
def weld(M):
 P,N,F=M;K=np.round(np.c_[P,N],9);_,ids,inv=np.unique(K,axis=0,return_index=True,return_inverse=True);return P[ids],N[ids],inv[F]
def native(M,count,tag,locked=False):
 P,N,F=weld(M)
 with open(tag+'.in','wb')as f:np.array([len(P),F.size],np.uint32).tofile(f);P.astype(np.float32).tofile(f);N.astype(np.float32).tofile(f);F.astype(np.uint32).tofile(f)
 subprocess.run(['./native',tag+'.in',tag+'.out',str(count)]+(['lock']if locked else[]),check=True)
 with open(tag+'.out','rb')as f:n,m=np.fromfile(f,np.uint32,2);p=np.fromfile(f,np.float32,3*n).reshape(-1,3);N=np.fromfile(f,np.float32,3*n).reshape(-1,3);F=np.fromfile(f,np.uint32,m).reshape(-1,3)
 return p,N,F
def fields_error(R,M):
 P,N,_=R;Q,Nn,_=M;e=np.linalg.norm(P-Q,axis=1);a=np.degrees(np.arccos(np.clip(np.sum(unit(N)*unit(Nn),axis=1),-1,1)));return dict(rms=float(np.sqrt(np.mean(e*e))),max=float(e.max()),normal95=float(np.percentile(a,95)))
def transform(M,t):
 P,N,F=M;ang=.24*np.sin(2*PI*t);A=np.array([[1,.15*t,0],[0,.95+.14*t,.07*t],[.05*t,0,1.12-.12*t]]);R=np.array([[np.cos(ang),-np.sin(ang),0],[np.sin(ang),np.cos(ang),0],[0,0,1]])
 T=R@A;return P@T.T,unit(N@np.linalg.inv(T)),F
def camera(t,i):
 a=[.2,1.3,2.5][i]+.33*np.sin(2*PI*t);d=[1.1,.8,1.25][i]*(1+.1*np.cos(2*PI*t));eye=np.array([d*np.cos(a),d*np.sin(a),.2+.25*np.cos(PI*t)]);Z=unit(-eye);X=unit(np.cross(Z,[0,0,1]));Y=np.cross(X,Z);return eye,np.stack([X,Y,Z],1)
def run():
 for k in ['sphere','ellipsoid','lobed','hidden','torus','cylinder']:
  P,F,N,G,param=make(k);hard=incidence(P,F,N);Pv=P[F[G==0]].reshape(-1,3);Nv=N[G==0].reshape(-1,3)
  Q,st=fit(Pv,Nv,2 if k=='cylinder'else 3);allow=(k in ['sphere','ellipsoid','cylinder'])and Q is not None
  print(json.dumps(dict(kind='fit',k=k,coarse_tri=len(F),coarse_v=len(P),hard_edges=int(sum(hard.values())),accepted=allow,numerical_fit=Q is not None,**st)),flush=True)
  # dense reference at n=24, equal real triangulation n=8.
  R=mesh(k,P,F,N,G,param,hard,Q,allow,24,'ref');U=mesh(k,P,F,N,G,param,hard,Q,allow,8,'ref');models=[('ref',R)]
  for name in ['linear','pn','pn_geom','phong','phong1','nagata_geom','candidate']:
   M=mesh(k,P,F,N,G,param,hard,Q,allow,8,name);print(json.dumps(dict(kind='metric',k=k,method=name,tri=len(M[2]),**fields_error(U,M))),flush=True);models.append((name,M))
  # True native simplification at equal coarse stored-byte budget and dense submitted triangle oracle.
  M=native(R,len(F),k+'.native.low',locked=True);models.append(('native_low',M))
  p0,n0,f0=M;N0=n0[f0];H0=incidence(p0,f0,N0);G0=np.zeros(len(f0),int)
  for method in ['pn','linear']:
   V=mesh(k,p0,f0,N0,G0,[None]*len(f0),H0,None,False,8,method)
   if method=='linear':
    from scipy.spatial import cKDTree
    ids=cKDTree(R[0]).query(V[0])[1];V=(V[0],R[1][ids],V[2]);name='native_normal_oracle'
   else:name='native_pn'
   models.append((name,V))
  # Normal-only oracle: exact reference shading at corresponding patch param but linear geometry.
  M=mesh(k,P,F,N,G,param,hard,Q,allow,8,'linear');models.append(('normal_oracle',(M[0],U[1],M[2])))
  V=native(R,len(U[2]),k+'.native.dense',locked=True);models.append(('native_dense',V))
  for i in range(3):
   for j,t in enumerate(np.linspace(0,1,5)):
    eye,B=camera(t,i)
    with open(f'{k}.{i}.{j}.txt','w')as f:
     f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
     for name,M in models:
      pp,nn,ff=transform(M,t);f.write(f'{name} {len(pp)} {len(ff)}\n');np.savetxt(f,np.c_[pp,nn],fmt='%.10g');np.savetxt(f,ff[:,[0,2,1]],fmt='%d')
if __name__=='__main__':run()

import numpy as np,math,struct,json
from collections import defaultdict
from functools import lru_cache
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-30)
M=np.array([[1,4,1,0],[0,4,2,0],[0,2,4,0],[0,1,4,1]],float)/6
D=64
def shape(k):
 if k=='crease':
  C=np.empty((2,2,4,4,3))
  for i in range(2):
   for j in range(2):
    for a in range(4):
     for b in range(4):
      x=-.7+.7*(i+a/3);y=-.6+.6*(j+b/3);yl=-.6+.6*j
      z=.45*abs(x)+.08*(yl*yl+1.2*yl*b/3+.36*b*(b-1)/6)+.10*x*y
      C[i,j,a,b]=[x,y,z]
  return C,False,True,0.
 U,V={'organic':(8,6),'ribbed':(12,6),'blade':(8,6)}[k]
 a,t=np.meshgrid(np.arange(U)*2*np.pi/U,np.arange(V)*2*np.pi/V,indexing='ij')
 if k=='organic':R=.44+.06*np.cos(3*a)+.035*np.sin(3*a);r=.15+.045*np.cos(2*a);T=t+.35*np.sin(3*a);z=r*np.sin(T)+.10*np.sin(2*a)
 elif k=='ribbed':R=.40+.045*np.cos(4*a);r=.14+.04*np.cos(5*a);T=t;z=r*np.sin(T)+.035*np.sin(3*a)
 else:R=.38+.06*np.cos(2*a);r=.18+.015*np.sin(3*a);T=t;z=.044*np.sin(T)+.04*np.cos(2*a)
 rr=R+r*np.cos(T);P=np.stack([rr*np.cos(a),rr*np.sin(a),z],-1)
 dr=.015*np.sin(3*a+2*t)*np.cos(2*a-t);N=unit(np.stack([np.cos(a)*np.cos(t),np.sin(a)*np.cos(t),np.sin(t)],-1));O=N*dr[...,None];P+=O
 C=np.empty((U,V,4,4,3))
 for i in range(U):
  for j in range(V):C[i,j]=np.einsum('ia,jb,abk->ijk',M,M,P[np.ix_((i+np.arange(-1,3))%U,(j+np.arange(-1,3))%V)])
 return C,True,False,float(np.max(np.linalg.norm(O,axis=-1)))
def basis(u,n):return np.stack([math.comb(n,i)*u**i*(1-u)**(n-i)for i in range(n+1)],-1)
def ev(C,uv,normal=False):
 u,v=uv[...,0],uv[...,1];bu=basis(u,3);bv=basis(v,3);p=np.einsum('...i,...j,ijk->...k',bu,bv,C,optimize=True)
 if not normal:return p
 du=np.einsum('...i,...j,ijk->...k',basis(u,2),bv,3*np.diff(C,axis=0),optimize=True);dv=np.einsum('...i,...j,ijk->...k',bu,basis(v,2),3*np.diff(C,axis=1),optimize=True)
 return p,np.cross(du,dv)
def cams(k):
 out=[]
 for j in range(4):
  a=j*np.pi/2+.19;d=[1.45,1.45,2.3,.98][j];eye=np.array([d*np.cos(a),d*np.sin(a),(.45 if k=='crease' else .24)+.18*np.sin(2*a+j)])
  Z=unit(-eye);X=unit(np.cross(Z,[0,0,1]));Y=np.cross(X,Z);out.append((eye,np.stack([X,Y,Z],1)))
 return out
@lru_cache(None)
def bern(n):
 a=np.array([(i,j,n-i-j)for i in range(n+1)for j in range(n+1-i)]);l=a/n
 B=np.prod(l[:,None,:]**a[None,:,:],axis=2)*np.array([math.factorial(n)/math.prod(math.factorial(int(i))for i in q)for q in a]);I=np.linalg.inv(B)
 assert np.max(abs(B@I-np.eye(len(a))))<1e-6
 return a,l,I
@lru_cache(None)
def elevate(n):
 a,_,_=bern(n);b,_,_=bern(n+1);lookup={tuple(q):i for i,q in enumerate(a)};J=[];W=[]
 for i in range(3):
  q=b.copy();q[:,i]-=1;J.append(np.array([lookup.get(tuple(p),0)for p in q]));W.append(b[:,i]/(n+1))
 return np.array(J),np.array(W)
def coeff(C,T,norm=False):
 _,l,I=bern(10 if norm else 6);uv=np.einsum('ai,tij->taj',l,T)
 P=ev(C,uv,True)[1]if norm else ev(C,uv)
 return np.einsum('ab,tbk->tak',I,P)
def res(C,T):
 _,l,_=bern(6);V=ev(C,T);P=coeff(C,T);return P,V,P-np.einsum('ai,tik->tak',l,V)
def bounds(P,V,E,cam):
 eye,B=cam;p=(P-eye)@B;v=(V-eye)@B;e=E@B
 z=np.minimum(p[:,:,2].min(1),v[:,:,2].min(1));safe=z>.08;z=np.maximum(z,.08)
 xx=np.maximum(np.linalg.norm(p[:,:,:2],axis=2).max(1),np.linalg.norm(v[:,:,:2],axis=2).max(1));w=np.linalg.norm(e,axis=2).max(1)
 old=300*w/z*np.sqrt(1+(xx/z)**2);J,W=elevate(6);num=0
 for i in range(3):
  a=e[:,J[i],:];b=v[:,i,None,:];num=num+W[i][None,:,None]*(a[:,:,:2]*b[:,:,2:3]-a[:,:,2:3]*b[:,:,:2])
 direct=300*np.linalg.norm(num,axis=2).max(1)/np.maximum(p[:,:,2].min(1)*v[:,:,2].min(1),.08**2)
 return np.where(safe,old+1e-8,np.inf),np.where(safe,direct+1e-8,np.inf)
def normals(C,T):
 G=coeff(C,T,True);p,n=ev(C,T,True);n=unit(n);J,W=elevate(10);cross=0;dot=0
 for i in range(3):
  a=G[:,J[i],:];b=n[:,i,None,:];cross=cross+W[i][None,:,None]*np.cross(a,b);dot=dot+W[i][None,:]*np.sum(a*b,axis=-1)
 low=dot.min(1);hi=np.linalg.norm(cross,axis=2).max(1);ang=np.where(low>1e-12,np.degrees(np.arctan2(hi,low)),180.)+1e-6
 f=unit(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]));d=np.sum(G*f[:,None,:],-1).min(1);h=np.linalg.norm(np.cross(G,f[:,None,:]),axis=-1).max(1);fac=np.where(d>1e-12,np.degrees(np.arctan2(h,d)),180.)+1e-6
 return ang,fac
def grid(u,v):
 x,y=np.meshgrid(np.arange(u)/u,np.arange(v)/v,indexing='ij');a=np.stack([x,y],-1).reshape(-1,2);b=a+[1/u,0];c=a+[1/u,1/v];d=a+[0,1/v]
 return np.stack([np.stack([a,b,c],1),np.stack([a,c,d],1)],1).reshape(-1,3,2)
def edge(lv,period,i,j):
 U,V=lv.shape[:2];u,v=lv[i,j]
 def nb(a,b):
  if period:a%=U;b%=V
  return lv[a,b]if 0<=a<U and 0<=b<V else (u,v)
 return np.array([max(u,nb(i,j-1)[0]),max(v,nb(i+1,j)[1]),max(u,nb(i,j+1)[0]),max(v,nb(i-1,j)[1])])
def tris(lv,period,i,j):
 u,v=lv[i,j];du=D//u;dv=D//v;o=edge(lv,period,i,j);out=[]
 for a in range(u):
  for b in range(v):
   x,y=a*du,b*dv;A=(x,y);B=(x+du,y);C=(x+du,y+dv);E=(x,y+dv);r=[o[0]//u if b==0 else 1,o[1]//v if a==u-1 else 1,o[2]//u if b==v-1 else 1,o[3]//v if a==0 else 1]
   if max(r)==1:out.extend([[A,B,C],[A,C,E]]);continue
   loop=[]
   for f,g,n in zip([A,B,C,E],[B,C,E,A],r):
    for t in range(n):loop.append(((f[0]*(n-t)+g[0]*t)//n,(f[1]*(n-t)+g[1]*t)//n))
   ctr=(x+du//2,y+dv//2)
   for f,g in zip(loop,loop[1:]+loop[:1]):out.append([ctr,f,g])
 return np.array(out,int)
def count(lv,period):
 n=0
 for i in range(lv.shape[0]):
  for j in range(lv.shape[1]):
   u,v=lv[i,j];r=edge(lv,period,i,j)//[u,v,u,v];extra=(r[0]+r[2]-2)*u+(r[1]+r[3]-2)*v;m=np.zeros((u,v),bool)
   if r[0]>1:m[:,0]=1
   if r[1]>1:m[-1,:]=1
   if r[2]>1:m[:,-1]=1
   if r[3]>1:m[0,:]=1
   n+=2*u*v+extra+2*np.count_nonzero(m)
 return int(n)
def select(A,L,period,budget,iso):
 costs=2*np.prod(L,axis=1);mask=L[:,0]==L[:,1]if iso else np.ones(len(L),bool)
 def fit(t):
  valid=(A<=t)&mask;cost=np.where(valid,costs,np.inf);m=cost.min(2,keepdims=True);q=np.argmin(np.where(cost==m,A,np.inf),2);missing=~valid.any(2);q[missing]=np.argmin(np.where(mask,A,np.inf),2)[missing];return L[q]
 lo=1e-10;hi=max(100,float(np.max(A[np.isfinite(A)])));best=None;bn=-1
 for it in range(25):
  t=math.sqrt(lo*hi);lv=fit(t);n=count(lv,period)
  if n<=budget:
   hi=t
   if n>bn:best=lv;bn=n
  else:lo=t
 return best if best is not None else fit(hi)
def assemble(C,period,crease,lv,cam=None):
 U,V=C.shape[:2];P=[];N=[];F=[];geom={};keys={};edges=defaultdict(int);seam=0.;nseam=0.;rows=[];sv=nv=0;points=0
 for i in range(U):
  for j in range(V):
   T=tris(lv,period,i,j);uv=T/D;coords,idx=np.unique(T.reshape(-1,2),axis=0,return_inverse=True);p,n=ev(C[i,j],coords/D,True);n=unit(n);vid=[];gid=[]
   for a,(u,v) in enumerate(coords):
    g=(int((i*D+u)%(U*D)if period else i*D+u),int((j*D+v)%(V*D)if period else j*D+v))
    if g in geom:seam=max(seam,float(np.linalg.norm(p[a]-geom[g])))
    else:geom[g]=p[a]
    key=(*g,i if crease and g[0]==D else 0)
    if key in keys:x=keys[key];nseam=max(nseam,float(np.linalg.norm(n[a]-N[x])))
    else:x=len(P);keys[key]=x;P.append(geom[g]);N.append(n[a])
    vid.append(x);gid.append(g)
   F.extend(np.array(vid)[idx.reshape(-1,3)][:,[0,2,1]])
   for q in np.array(gid)[idx.reshape(-1,3)]:
    for a,b in zip(q,np.roll(q,-1,axis=0)):edges[tuple(sorted([tuple(a),tuple(b)]))]+=1
   if cam is not None:
    X,Q,E=res(C[i,j],uv);old,dr=bounds(X,Q,E,cam);nb,fb=normals(C[i,j],uv)
    L=np.array([[a/7,b/7,1-(a+b)/7]for a in range(8)for b in range(8-a)])
    pp,nn=ev(C[i,j],np.einsum('ai,tij->taj',L,uv),True);qq=np.einsum('ai,tik->tak',L,Q);eye,B=cam;pp=(pp-eye)@B;qq=(qq-eye)@B
    er=300*np.linalg.norm(pp[:,:,:2]/pp[:,:,2:3]-qq[:,:,:2]/qq[:,:,2:3],axis=2);sv+=np.count_nonzero(er.max(1)>np.minimum(old,dr)+1e-7)
    _,N0=ev(C[i,j],uv,True);an=np.degrees(np.arccos(np.clip(np.sum(unit(nn)*unit(np.einsum('ai,tik->tak',L,unit(N0))),axis=-1),-1,1)));nv+=np.count_nonzero(an.max(1)>nb+1e-5);points+=er.size
    rows.append([old.max(),dr.max(),er.max(),nb.max(),an.max(),fb.max()])
 bad=0;outer=0
 for (a,b),n in edges.items():
  o=not period and ((a[0]==b[0] and a[0]in[0,U*D])or(a[1]==b[1]and a[1]in[0,V*D]));outer+=o;bad+=n!=(1 if o else 2)
 assert bad==0 and seam<1e-10 and nseam<1e-8
 P=np.asarray(P,np.float32).astype(float);N=unit(np.asarray(N,np.float32).astype(float));F=np.array(F,np.int32)
 assert len(F)==count(lv,period)
 o=dict(vertices=len(P),triangles=len(F),bytes=24*len(P)+F.size*(2 if len(P)<=65535 else 4),seam=seam,normal_seam=nseam,outer_edges=int(outer))
 if rows:
  a=np.array(rows);o.update(world=float(a[:,0].max()),direct=float(a[:,1].max()),sample=float(a[:,2].max()),normal=float(a[:,3].max()),sample_normal=float(a[:,4].max()),facet=float(a[:,5].max()),points=int(points),screen_viol=int(sv),normal_viol=int(nv))
 return P,N,F,o
def save(k,P,N,F):
 open(k+'.src','wb').write(struct.pack('<II',len(P),F.size)+P.astype('<f4').tobytes()+N.astype('<f4').tobytes()+F.astype('<u4').tobytes())
def main(k):
 C,period,crease,disp=shape(k);U,V=C.shape[:2];cs=cams(k);L=np.array([(u,v)for u in [1,2,4,8]for v in [1,2,4,8]]);A=np.empty((U,V,len(L),len(cs),2))
 for i in range(U):
  for j in range(V):
   for q,(u,v)in enumerate(L):
    P,Q,E=res(C[i,j],grid(u,v))
    for z,c in enumerate(cs):a,b=bounds(P,Q,E,c);A[i,j,q,z]=[a.max(),b.max()]
 P,N,F,o=assemble(C,period,crease,np.full((U,V,2),16));save(k,P,N,F);np.savez(k+'.ref.npz',P=P,N=N,F=F);print(json.dumps(dict(kind=k,ref=o,patches=U*V,displacement_bound=disp)),flush=True)
 for z,c in enumerate(cs):
  for budget in [16,48]:
   for lab,m,iso in [('world_iso',0,True),('world_aniso',0,False),('direct_iso',1,True),('direct_aniso',1,False)]:
    lv=select(A[:,:,:,z,m],L,period,U*V*budget,iso);p,n,f,o=assemble(C,period,crease,lv,c);tag=f'{k}.{z}.{budget}.{lab}';np.savez(tag+'.npz',P=p,N=n,F=f,lv=lv);print(json.dumps(dict(kind=k,frame=z,budget=budget,method=lab,**o)),flush=True)
if __name__=='__main__':
 import sys
 for k in sys.argv[1:]or['organic','ribbed','blade','crease']:main(k)

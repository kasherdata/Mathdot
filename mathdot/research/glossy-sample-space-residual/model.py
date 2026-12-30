import numpy as np
from scipy.stats import qmc
from dataclasses import dataclass
from scipy.linalg import solve
rng=np.random.default_rng(826)
@dataclass
class Rect:
 axis:int;level:float;a:int;a0:float;a1:float;b:int;b0:float;b1:float;sign:int;rho:tuple;label:str;nu:int=0;nv:int=0;ids:object=None
def rect(axis,level,lo,hi,sign,rho,label):
 a,b=[i for i in range(3) if i!=axis];return Rect(axis,level,a,lo[a],hi[a],b,lo[b],hi[b],sign,tuple(rho),label)
def room():
 lo=np.zeros(3);hi=np.array([6.,4.,3.])
 colors=[[(.78,.20,.14),(.13,.34,.72)],[(.73,.72,.64),(.72,.72,.70)],[(.51,.36,.21),(.82,.81,.79)]]
 return [rect(i,z,lo,hi,sign,colors[i][j],['west','east','south','north','floor','ceiling'][i*2+j]) for i in range(3) for j,(z,sign) in enumerate([(lo[i],1),(hi[i],-1)])]
def box(lo,hi,rho,label):
 return [rect(i,z,lo,hi,sign,rho,label) for i in range(3) for z,sign in [(lo[i],-1),(hi[i],1)]]
def scene(name,step=.62):
 rects=room()
 if name=='furnished':
  rects+=box([2.1,1.0,.18],[3.95,2.3,1.05],[.24,.39,.19],'bench')
  rects+=box([4.6,2.8,.12],[5.25,3.45,2.65],[.62,.44,.24],'pillar')
 else:
  rects+=box([2.85,.03,.04],[3.13,1.7,2.95],[.70,.68,.63],'partition1')
  rects+=box([2.85,2.65,.04],[3.13,3.97,2.95],[.71,.69,.65],'partition2')
  rects+=box([4.4,.6,.15],[5.45,1.6,.93],[.32,.49,.35],'bench')
 A=[];P=[];N=[];R=[];G=[];surface=[];local=[];counter=0
 for k,r in enumerate(rects):
  r.nu=int(np.ceil((r.a1-r.a0)/step));r.nv=int(np.ceil((r.b1-r.b0)/step));r.ids=np.arange(counter,counter+r.nu*r.nv).reshape(r.nu,r.nv)
  da=(r.a1-r.a0)/r.nu;db=(r.b1-r.b0)/r.nv
  for i in range(r.nu):
   for j in range(r.nv):
    p=np.zeros(3);p[r.axis]=r.level;p[r.a]=r.a0+(i+.5)*da;p[r.b]=r.b0+(j+.5)*db;n=np.zeros(3);n[r.axis]=r.sign
    P.append(p);N.append(n);R.append(r.rho);A.append(da*db);G.append((k,i//4,j//4));surface.append(k);local.append((da,db,i,j));counter+=1
 g=np.array([list(dict.fromkeys(G)).index(x) for x in G])
 return dict(rects=rects,P=np.array(P),N=np.array(N),A=np.array(A),rho=np.array(R),group=g,surf=np.array(surface),local=local)
def hit(sc,x,d,skip=None):
 tmin=np.full(len(d),np.inf);idx=np.full(len(d),-1,int)
 for k,r in enumerate(sc['rects']):
  if k==skip:continue
  den=d[:,r.axis];t=np.divide(r.level-x[:,r.axis],den,out=np.full(len(d),np.inf),where=np.abs(den)>1e-13)
  good=(t>1e-7)&(t<tmin)&(den*r.sign<0)  # outward box/inward room front face
  if not np.any(good):continue
  j=np.flatnonzero(good);a=x[j,r.a]+d[j,r.a]*t[j];b=x[j,r.b]+d[j,r.b]*t[j]
  yes=(a>=r.a0)&(a<r.a1)&(b>=r.b0)&(b<r.b1);j=j[yes];a=a[yes];b=b[yes]
  if not len(j):continue
  i=np.minimum((r.nu*(a-r.a0)/(r.a1-r.a0)).astype(int),r.nu-1);q=np.minimum((r.nv*(b-r.b0)/(r.b1-r.b0)).astype(int),r.nv-1)
  idx[j]=r.ids[i,q];tmin[j]=t[j]
 return idx,tmin
def build(sc,pow2,seed):
 n=len(sc['P']);U=qmc.Sobol(4,scramble=True,seed=seed).random_base2(pow2);M=len(U)
 F=np.zeros((n,n));miss=0
 for i in range(n):
  k=sc['surf'][i];r=sc['rects'][k];da,db,_,_=sc['local'][i]
  x=np.broadcast_to(sc['P'][i],(M,3)).copy();x[:,r.a]+=da*(U[:,0]-.5);x[:,r.b]+=db*(U[:,1]-.5)
  d=np.empty((M,3));rr=np.sqrt(U[:,2]);ph=2*np.pi*U[:,3]
  d[:,r.a]=rr*np.cos(ph);d[:,r.b]=rr*np.sin(ph);d[:,r.axis]=r.sign*np.sqrt(1-U[:,2])
  idx,_=hit(sc,x,d,skip=k);miss+=np.count_nonzero(idx<0)
  F[i]=np.bincount(idx[idx>=0],minlength=n)/M
 A=sc['A'];K0=A[:,None]*F;K=(K0+K0.T)/2
 factors=np.minimum(1,A/np.maximum(1e-30,K.sum(1)));K1=K*factors[:,None]*factors
 print('build',n,M,'miss',miss,'reciprocity max normalized',np.max(np.abs(K0-K0.T))/np.mean(A),'precap row max',np.max(K.sum(1)/A),'removed relative mass',1-K1.sum()/K.sum(),'postcap rows min,max',np.min(K1.sum(1)/A),np.max(K1.sum(1)/A),flush=True)
 return K1
def direct(sc,lights,samples=4):
 p=sc['P'];N=sc['N'];rho=sc['rho'];n=len(p);E=np.zeros((n,3))
 # pair each patch sample uniformly in local grid, test ray to lamp via exact rectangles
 uv=qmc.Sobol(2,scramble=True,seed=17).random_base2(int(np.log2(samples)))
 for u in uv:
  xx=p.copy()
  for i,k in enumerate(sc['surf']):
   rect=sc['rects'][k];da,db,*_=sc['local'][i];xx[i,rect.a]+=(u[0]-.5)*da;xx[i,rect.b]+=(u[1]-.5)*db
  for pos,rgb in lights:
   d=np.array(pos)-xx;dist=np.linalg.norm(d,axis=1);dd=d/np.maximum(dist[:,None],1e-9);cos=np.maximum(0,np.sum(dd*N,axis=1))
   idx,t=hit(sc,xx,dd);visible=t>=dist-1e-6
   E+=rho*np.array(rgb)*((cos*visible/np.maximum(.01,dist*dist))[:,None])/len(uv)
 return E
def sources(sc,name):
 E=[]
 # moving lights, warm/cool, full room, partition
 for j in range(16):
  u=j/15;pos=[.7+4.6*u,2.03+.8*np.sin(2*np.pi*u),2.45]
  E.append(direct(sc,[(pos,[4.8,4.0,3.1]),([1.0,3.4,1.6],[.8,2.1,3.8])],8))
 # broad ceiling emitter and strongly local patch emitter (stress)
 mask=np.array([sc['rects'][k].label=='ceiling' for k in sc['surf']]);p=sc['P']
 broad=np.zeros_like(sc['rho']);broad[mask]=[2.1,1.8,1.4];E.append(broad)
 for x in [[.3,.3,2.95],[4.0,2.5,2.95],[1.2,1.4,.1]]:
  z=np.zeros_like(sc['rho']);j=np.argmin(np.sum((p-np.asarray(x))**2,axis=1));z[j]=[12.,5.,.5];E.append(z)
 return E
def exact(sc,K,E):
 F=K/sc['A'][:,None];rho=sc['rho'];return np.stack([solve(np.eye(len(F))-rho[:,i,None]*F,E[:,i],assume_a='gen') for i in range(3)],1)
def scene_data(name):
 sc=scene(name);print(name,'patches',len(sc['P']),'groups',len(np.unique(sc['group'])),flush=True)
 K0=build(sc,13,33);K1=build(sc,15,317);E=sources(sc,name)
 Bs=[exact(sc,K1,e) for e in E];B0=[exact(sc,K0,e) for e in E]
 print(name,'QMC reference convergence diffuse rel L2 mean,max',np.mean([np.linalg.norm(a-b)/np.linalg.norm(b) for a,b in zip(B0,Bs)]),max(np.linalg.norm(a-b)/np.linalg.norm(b) for a,b in zip(B0,Bs)),flush=True)
 return sc,K1,E,Bs

from scipy.special import sph_harm_y
def unit(v):return v/np.maximum(1e-30,np.linalg.norm(v,axis=-1,keepdims=True))
def vndf(N,V,a,u):
 # deterministic tangent frame and exact disk warp as Heitz 2018.
 N=np.broadcast_to(N,V.shape);a=np.broadcast_to(a,(len(V),))
 axis=np.eye(3)[np.argmin(abs(N),axis=1)]
 T=unit(np.cross(axis,N));B=np.cross(N,T)
 v=np.stack([np.sum(V*T,1),np.sum(V*B,1),np.sum(V*N,1)],1)
 vh=unit(v*np.stack([a,a,np.ones(len(a))],1))
 l=vh[:,0]**2+vh[:,1]**2
 t1=np.divide(np.stack([-vh[:,1],vh[:,0],np.zeros(len(vh))],1),np.sqrt(l)[:,None],out=np.broadcast_to([1.,0,0],(len(vh),3)).copy(),where=l[:,None]>1e-24)
 t2=np.cross(vh,t1)
 q=np.sqrt(u[:,0]);phi=2*np.pi*u[:,1];x=q*np.cos(phi);y=q*np.sin(phi)
 s=.5*(1+vh[:,2]);y=(1-s)*np.sqrt(np.maximum(0,1-x*x))+s*y
 h=x[:,None]*t1+y[:,None]*t2+np.sqrt(np.maximum(0,1-x*x-y*y))[:,None]*vh
 h=unit(h*np.stack([a,a,np.ones(len(a))],1));H=h[:,0,None]*T+h[:,1,None]*B+h[:,2,None]*N
 vh=np.maximum(0,np.sum(V*H,1));L=2*vh[:,None]*H-V
 lv=np.maximum(0,np.sum(L*N,1));vv=np.maximum(0,v[:,2]);lamv=.5*(np.sqrt(1+a*a*(1-vv*vv)/np.maximum(1e-30,vv*vv))-1);laml=.5*(np.sqrt(1+a*a*(1-lv*lv)/np.maximum(1e-30,lv*lv))-1)
 w=np.where(lv>0,(1+lamv)/(1+lamv+laml),0.)
 fres=(1-vh)**5
 return L,w,fres
def make_scene(delta=0):
 sc=scene('furnished');N=len(sc['P'])
 if delta:
  for k,r in enumerate(sc['rects']):
   if r.label!='bench':continue
   d=np.array([delta,0.,0.]);r.level+=d[r.axis];r.a0+=d[r.a];r.a1+=d[r.a];r.b0+=d[r.b];r.b1+=d[r.b];sc['P'][r.ids.ravel()]+=d
 labels=np.array([sc['rects'][k].label for k in sc['surf']]);P=sc['P']
 # Approximate mixed transport: diffuse-only energy split and fixed terminal field, omitting glossy-to-diffuse feedback and third+ glossy paths.
 sc['spec']=np.where(labels=='bench',.78,np.where(labels=='pillar',.72,0.))
 sc['rough']=np.where(labels=='bench',.16,.32)
 sc['rho']*=1-sc['spec'][:,None]
 K=build(sc,11,819)
 E=direct(sc,[([1.1,2,2.45],[3.8,3.3,2.5]),([4.2,3.2,1.6],[.6,1.2,2.2])],8)
 E[(labels=='ceiling')&(P[:,0]<2.5)&(P[:,0]>.8)&(P[:,1]>1.3)&(P[:,1]<2.3)]+=[6,4,2]
 E[(labels=='west')&(P[:,1]>.6)&(P[:,1]<2.3)&(P[:,2]>.6)&(P[:,2]<2.)]+=[.4,3.1,7.2]
 E[(labels=='north')&(P[:,0]>3.1)&(P[:,2]>1.7)]+=[4.1,.6,.2]
 sc['C']=exact(sc,K,E)/np.pi
 sc['spec']=np.where(labels=='bench',.78,np.where(labels=='pillar',.72,0.))
 sc['rough']=np.where(labels=='bench',.16,.32)
 return sc
def paths(sc,pos,view,a,u,stats=False):
 M=len(u);N=np.broadcast_to([0.,0,1.],(M,3));V=np.broadcast_to(unit(np.asarray(view)),(M,3));X=np.broadcast_to(np.asarray(pos,float),(M,3))
 L,w,f=vndf(N,V,a,u[:,:2]);j,t=hit(sc,X,L,skip=4);ok=(w>0)&(j>=0)
 c=np.zeros((M,3));c[ok]=sc['C'][j[ok]]
 q=np.flatnonzero(ok&(sc['spec'][np.maximum(j,0)]>0));k=np.maximum(j[q],0)
 if len(q):
  X2=X[q]+t[q,None]*L[q]
  L2,w2,f2=vndf(sc['N'][k],-L[q],sc['rough'][k],u[q,2:])
  j2,t2=hit(sc,X2,L2)
  ok2=(w2>0)&(j2>=0)
  # second direct/cached terminal shading; omit third glossy bounce, retain diffuse portion only.
  m=np.maximum(j2[ok2],0);f0=np.array([.88,.71,.53]);fc=f0+(1-f0)*f2[ok2,None]
  c[q[ok2]]+=sc['spec'][k[ok2],None]*w2[ok2,None]*fc*sc['C'][m]
 f0=np.array([.85,.89,.91]);F=f0+(1-f0)*f[:,None]
 out=c*w[:,None]*F
 return out,1+len(q)/M,L,j
def grid(B1,B2,seed,reps):
 rng=np.random.default_rng(seed)
 u1=np.stack(np.meshgrid(np.arange(B1),np.arange(B1),indexing='ij'),-1).reshape(-1,2);u2=np.stack(np.meshgrid(np.arange(B2),np.arange(B2),indexing='ij'),-1).reshape(-1,2)
 ij=np.c_[np.repeat(u1,len(u2),axis=0),np.tile(u2,(len(u1),1))]
 u=(np.repeat(ij,reps,axis=0)+rng.random((len(ij)*reps,4)))/np.array([B1,B1,B2,B2])
 return u
def ids(u,b1,b2):
 z=np.minimum(np.floor(u*np.array([b1,b1,b2,b2])).astype(int),np.array([b1-1,b1-1,b2-1,b2-1]))
 return z[:,0]*b1+z[:,1],z[:,2]*b2+z[:,3]
def cache(sc,pos,view,a,B1=16,B2=8,reps=8):
 u=grid(B1,B2,17,reps);val,cost,L,j=paths(sc,pos,view,a,u);T=val.reshape(B1*B1,B2*B2,reps,3).mean(2)
 # Full table, ANOVA additive row/column, rank-k interaction after independent half quantization.
 C={}
 def half(x):return x.astype(np.float16).astype(np.float64)
 C['full']=half(T)
 avg=T.mean((0,1));row=half(T.mean(1)-avg);col=half(T.mean(0)-avg);bias=half(avg)
 M=T-T.mean(1)[:,None,:]-T.mean(0)[None,:,:]+avg
 C['row']=np.broadcast_to(half(T.mean(1))[:,None,:],T.shape).copy()
 C['add']=bias+row[:,None,:]+col[None,:,:]
 U,S,V=np.linalg.svd(M.transpose(2,0,1),full_matrices=False)
 for rank in [1,2,4,8]:
  X=half(U[:,:,:rank]*np.sqrt(S[:,:rank])[:,None,:]);Y=half(V[:,:rank,:]*np.sqrt(S[:,:rank])[:,:,None])
  C['r'+str(rank)]=C['add']+(X@Y).transpose(1,2,0)
 print('anchor training samples',len(u),'average ray visits',cost,'cache mean',T.mean((0,1)),flush=True)
 return C
def cases(sc,move):
 anchor=[1.1,1.62,0.];view=[-.85,.05,.526];a=.18
 C=cache(sc,anchor,view,a)
 U=qmc.Sobol(4,scramble=True,seed=53).random_base2(17);i,j=ids(U,16,8)
 X=np.array([C[k][i,j] for k in C]);EX=np.array([C[k].mean((0,1)) for k in C])
 tests=[('anchor heldout',sc,anchor,view,a),('x .02',sc,[1.12,1.62,0],view,a),('x .10',sc,[1.2,1.62,0],view,a),('x .30',sc,[1.4,1.62,0],view,a),('x .80',sc,[1.9,1.62,0],view,a),('view small',sc,anchor,[-.84,.075,.54],a),('view large',sc,anchor,[-.55,.32,.77],a),('rough narrow',sc,anchor,view,.07),('rough wider',sc,anchor,view,.35),('occluder .12',move,anchor,view,a),('combined',move,[1.4,1.62,0],[-.55,.32,.77],.35)]
 for name,s,p,v,r in tests:
  y,ray,_,_=paths(s,p,v,r,U);mu=y.mean(0);var=y.var(0).sum();scale=np.sum(mu*mu)
  # Strong oracle per-roughness/view filter at the old center, current directions and actual second path.
  z,_,_,_=paths(sc,anchor,v,r,U)
  # Independent pilot regression using separate Sobol samples, final covariance evaluation on held-out test set.
  P=qmc.Sobol(4,scramble=True,seed=97).random_base2(9);pI,pJ=ids(P,16,8);Y,_,_,_=paths(s,p,v,r,P)
  XP=np.array([C[k][pI,pJ] for k in C]);coeff=np.clip(np.mean((XP-XP.mean(1)[:,None,:])*(Y-Y.mean(0))[None,:,:],axis=1)/np.maximum(1e-12,XP.var(1)),0,1.5)
  rat=(y[None,:,:]-X*coeff[:,None,:]).var(1).sum(1)/var
  r1=(y[None,:,:]-X).var(1).sum(1)/var
  bias=np.linalg.norm(EX[0]-mu)/np.sqrt(scale);ideal=np.linalg.norm(z.mean(0)-mu)/np.sqrt(scale)
  # QMC digital shift independent reference check.
  qr=qmc.Sobol(4,scramble=True,seed=218).random_base2(17);qy,_,_,_=paths(s,p,v,r,qr);conv=np.linalg.norm(qy.mean(0)-mu)/np.sqrt(scale)
  print(name,'mean',mu,'cost',ray,'cache-only bias',bias,'exact anchor current rough/view bias',ideal,'reference disagreement',conv,'full variance',var,'fixed CV',dict(zip(C,np.round(r1,5))),'pilot CV',dict(zip(C,np.round(rat,5))),'pilot coeff row/r4', coeff[1],coeff[5],flush=True)
if __name__=='__main__':
 s=make_scene();m=make_scene(.12);cases(s,m)

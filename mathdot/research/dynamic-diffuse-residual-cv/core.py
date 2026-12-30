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
if __name__=='__main__':
 for name in ['furnished','alcove']:scene_data(name)

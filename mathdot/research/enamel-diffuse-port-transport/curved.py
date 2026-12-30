from model import *
def local_lambert(rng,n):
 v=lambert(rng,len(n),1);ref=np.where((np.abs(n[:,2])>.9)[:,None],np.array([1.,0,0])[None,:],np.array([0.,0,1])[None,:]);T=unit(np.cross(ref,n));B=np.cross(n,T)
 return unit(v[:,0,None]*T+v[:,1,None]*B+v[:,2,None]*n)
def shell(S,R,mu,N=100000,seed=84,cap=1500):
 # concentric spherical enamel shell, Lambertian core. Source injected at north pole under directional illumination.
 assert 0<S.T<R
 rng=np.random.default_rng(seed);Ri=R-S.T;p=np.zeros((N,3));p[:,2]=R;d=np.zeros_like(p);F0,cz=fres(mu,1/S.eta)
 d[:]=[np.sqrt(1-mu*mu)/S.eta,0,-cz];w=np.full(N,1-F0);m=np.zeros(N,int);s=np.zeros(N,int);esc=np.zeros(N,bool);exitmu=np.zeros(N);alive=np.arange(N);bad=0
 for event in range(cap):
  if not len(alive):break
  ix=alive;pos=p[ix];di=d[ix];b=np.sum(pos*di,axis=1);pp=np.sum(pos*pos,axis=1)
  do=b*b-(pp-R*R);ti=b*b-(pp-Ri*Ri)
  outer=-b+np.sqrt(np.maximum(0,do));inner=-b-np.sqrt(np.maximum(0,ti));inner=np.where((ti>=0)&(inner>1e-8),inner,np.inf)
  outer=np.maximum(0,outer);tt=np.minimum(outer,inner);free=rng.exponential(1/S.ss,len(ix)) if S.ss>0 else np.full(len(ix),np.inf)
  vol=free<tt;dist=np.where(vol,free,tt);p[ix]+=dist[:,None]*d[ix];w[ix]*=np.exp(-S.sa*dist)
  j=ix[vol];s[j]+=1;d[j]=scatter(d[j],rng,S.g,S.mix)
  top=ix[~vol&(outer<=inner)];low=ix[~vol&(inner<outer)]
  if len(top):
   n=unit(p[top]);p[top]=n*R;co=np.sum(d[top]*n,axis=1);bad+=int(np.sum(co<=0));F,ct=fres(np.maximum(0,co),S.eta);re=rng.random(len(top))<F
   out=top[~re];esc[out]=True;exitmu[out]=ct[~re];d[out]=S.eta*(d[out]-co[~re,None]*n[~re])+ct[~re,None]*n[~re]
   d[top[re]]=d[top[re]]-2*co[re,None]*n[re]
  if len(low):
   n=unit(p[low]);p[low]=n*Ri;m[low]+=1;d[low]=local_lambert(rng,n)
  alive=ix[~esc[ix]]
 unresolved=w[alive].sum()/N if len(alive) else 0.
 return dict(p=p,d=d,w=w,order=m,scatter=s,escape=esc,exitmu=exitmu,unresolved=unresolved,N=N,direct=F0,bad=bad)
def shell_tests():
 for depth,c in [(.3,0),(1,1),(2,2)]:
  S=preset(depth,c)
  for mu in [.4,.8]:
   flat=trace(S,mu,100000,91,'full')
   sel=flat['escape'];fpos=flat['p'][sel,:2];fm=flat['order'][sel]
   for ratio in [50,15,5,2,1.35]:
    Y=shell(S,depth*ratio,mu,100000,141);es=Y['escape'];arc=depth*ratio*np.arccos(np.clip(Y['p'][es,2]/(depth*ratio),-1,1));ym=Y['order'][es]
    for rho in [.15,.75,.93]:
     f=flat['w'][sel]*rho**fm;y=Y['w'][es]*rho**ym;Eflat=f.sum()/flat['N'];Ecurve=y.sum()/Y['N']
     fi=np.bincount(np.minimum(11,np.floor(-flat['d'][sel,2]*12).astype(int)),f,minlength=12)/flat['N']
     yi=np.bincount(np.minimum(11,np.floor(Y['exitmu'][es]*12).astype(int)),y,minlength=12)/Y['N']
     print('curved',depth,c,mu,ratio,rho,'Eflat/curve/rel',Eflat,Ecurve,abs(Ecurve-Eflat)/max(1e-20,Eflat),'mu angular L2',np.linalg.norm(yi-fi)/max(1e-20,np.linalg.norm(fi)),'curve arc RMS',np.sqrt(np.average(arc*arc,weights=y)),'fraction outside .1R/.25R',np.average(arc>.1*depth*ratio,weights=y),np.average(arc>.25*depth*ratio,weights=y),'lost,bad',Y['unresolved'],Y['bad'],flush=True)
def delta_eddington(S):
 # Remove forward delta with fraction equal to second Legendre moment of phase.
 f=(1-S.mix)*S.g*S.g;g=(1-S.mix)*S.g
 return Slab(S.T,S.ss*(1-f),S.sa,(g-f)/(1-f),S.eta,0.)
def delta_tests():
 for depth,c in [(.3,0),(1,1),(2,2)]:
  S=preset(depth,c);D=delta_eddington(S)
  for mu in [.4,.8]:
   A=trace(S,mu,120000,71,'full');B=trace(D,mu,120000,171,'full');C=trace(S,mu,120000,271,'full')
   for rho in [.15,.75,.93]:
    E=hist(A,rho=rho);P=hist(B,rho=rho);Q=hist(C,rho=rho)
    e=lambda X:np.linalg.norm(X-E)/max(1e-20,np.linalg.norm(E))
    print('delta Eddington',depth,c,mu,rho,'original/reduced sigma,g',S.ss,D.ss,S.g,D.g,'angular L2 delta/independent',e(P),e(Q),'energy rel delta/independent',abs(P.sum()-E.sum())/E.sum(),abs(Q.sum()-E.sum())/E.sum(),'scatter mean original/delta',A['scatter'].mean(),B['scatter'].mean(),flush=True)
if __name__=='__main__':shell_tests();delta_tests()

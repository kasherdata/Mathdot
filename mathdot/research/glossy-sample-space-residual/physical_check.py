from model import *
def check():
 U=qmc.Sobol(2,scramble=True,seed=333).random_base2(19)
 W=qmc.Sobol(2,scramble=True,seed=558).random_base2(19)
 for a in [.07,.18,.35,.8]:
  for z in [.18,.526,.95]:
   V=np.broadcast_to([np.sqrt(1-z*z),0,z],(len(U),3));N=np.broadcast_to([0.,0,1.],V.shape)
   L,w,f=vndf(N,V,a,U);F=.85+.15*f
   # independent standard GGX NDF normal sampling
   tan2=a*a*W[:,0]/np.maximum(1e-30,1-W[:,0]);hz=1/np.sqrt(1+tan2);hr=np.sqrt(1-hz*hz);ph=2*np.pi*W[:,1];H=np.c_[hr*np.cos(ph),hr*np.sin(ph),hz]
   vh=np.sum(V*H,1);LL=2*vh[:,None]*H-V;lz=np.maximum(0,LL[:,2])
   lv=.5*(np.sqrt(1+a*a*(1-z*z)/(z*z))-1);ll=.5*(np.sqrt(1+a*a*(1-lz*lz)/np.maximum(1e-30,lz*lz))-1)
   p=np.where((vh>0)&(lz>0),vh/(z*hz)/(1+lv+ll),0);f2=.85+.15*(1-np.maximum(0,vh))**5
   # constant and nonconstant positive analytic radiance, independent normalization & weighting control.
   c1=np.array([np.mean(w*F),np.mean(w*F*(1+.4*L[:,0]+.3*L[:,2]))]);c2=np.array([np.mean(p*f2),np.mean(p*f2*(1+.4*LL[:,0]+.3*LL[:,2]))])
   print('GGX check',a,z,'VNDF',c1,'NDF',c2,'absolute max',np.max(abs(c1-c2)),flush=True)
 sc=make_scene();U=qmc.Sobol(4,scramble=True,seed=91).random_base2(17);pos=[1.1,1.62,0];v=[-.85,.05,.526];a=.18
 full,_,_,_=paths(sc,pos,v,a,U); sc['spec'][:]=0;one,_,_,_=paths(sc,pos,v,a,U)
 print('multibounce terminal mean',one.mean(0),'two-bounce mean',full.mean(0),'second fraction',1-one.mean(0)/full.mean(0),flush=True)
if __name__=='__main__':check()

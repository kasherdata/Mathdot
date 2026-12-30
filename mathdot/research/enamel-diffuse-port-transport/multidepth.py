from port import *
import time
def shared_depth(S,depths,mu,N=80000,seed=41,M=12,P=24,cap=1200):
 depths=np.asarray(depths,float);assert np.all(np.diff(depths)>0) and abs(depths[-1]-S.T)<1e-12
 rng=np.random.default_rng(seed);p=np.zeros((N,3));d=np.zeros_like(p);F0,cz=fres(mu,1/S.eta);d[:]=[np.sqrt(1-mu*mu)/S.eta,0,cz]
 w=np.full(N,1-F0);cross=np.zeros((len(depths),N),bool);T=np.zeros(len(depths));esc=np.zeros(N,bool);bottom=np.zeros(N,bool);alive=np.arange(N);events=0
 for event in range(cap):
  if not len(alive):break
  ix=alive;events+=len(ix);z=p[ix,2].copy();dz=d[ix,2]
  t=np.where(dz>0,(S.T-z)/np.maximum(dz,1e-30),-z/np.minimum(dz,-1e-30));t=np.maximum(0,t)
  free=rng.exponential(1/S.ss,len(ix)) if S.ss>0 else np.full(len(ix),np.inf)
  vol=free<t;dist=np.where(vol,free,t);z1=z+dist*dz
  for j,dep in enumerate(depths):
   q=(dz>0)&(z<dep)&(z1>=dep-1e-12)&(~cross[j,ix])
   a=ix[q];dd=(dep-z[q])/dz[q];T[j]+=np.sum(w[a]*np.exp(-S.sa*dd))/N;cross[j,a]=True
  p[ix]+=dist[:,None]*d[ix];w[ix]*=np.exp(-S.sa*dist);j=ix[vol];d[j]=scatter(d[j],rng,S.g,S.mix)
  b=ix[~vol];top=b[d[b,2]<0];low=b[d[b,2]>=0]
  if len(top):
   p[top,2]=0.;F,ct=fres(-d[top,2],S.eta);re=rng.random(len(top))<F
   out=top[~re];esc[out]=True;d[out,:2]*=S.eta;d[out,2]=-ct[~re];d[top[re],2]*=-1
  bottom[low]=True;alive=ix[~(esc[ix]|bottom[ix])]
 B=[]
 for j in range(len(depths)):
  sel=esc&(~cross[j]);v=d[sel];uv=np.abs(v[:,2]);phi=np.arctan2(v[:,1],v[:,0])%(2*PI)
  i=np.minimum(M-1,np.floor(uv*M).astype(int));k=np.floor(phi/(2*PI)*P).astype(int)%P
  B.append(np.bincount(i*P+k,w[sel],minlength=M*P).reshape(M,P)/N)
 return T,np.stack(B),w[alive].sum()/N,events
def run_depth():
 depths=np.array([.15,.3,.6,1.,1.5,2.,3.])
 for c in [0,1,2]:
  S=preset(depths[-1],c)
  for mu in [.25,.65,.9]:
   st=time.time();T,B,lost,events=shared_depth(S,depths,mu,70000,73);dur=time.time()-st
   print('shared',c,mu,'T',T,'Bsum',B.sum((1,2)),'monotonic violations',np.sum(np.diff(T)>1e-10),np.sum(np.diff(B,axis=0)<-1e-10),'lost',lost,'seconds',dur,'event count',events,flush=True)
   for depth in [.3,1.,2.]:
    Q=preset(depth,c);R=trace(Q,mu,70000,177,'black');i=np.flatnonzero(depths==depth)[0];O=hist(R);tt=bottom_mass(R)
    print('depth check',c,mu,depth,'T shared/ind',T[i],tt,'black energy shared/ind',B[i].sum(),O.sum(),'angular L2',np.linalg.norm(B[i]-O)/max(1e-20,np.linalg.norm(O)),flush=True)
   # Compare thickness interpolation on heldout values using full independent black simulation.
   for depth in [.45,.8,1.3,1.8]:
    Q=preset(depth,c);R=trace(Q,mu,70000,313,'black');tt=bottom_mass(R);O=hist(R);i=np.clip(np.searchsorted(depths,depth)-1,0,len(depths)-2);f=(depth-depths[i])/(depths[i+1]-depths[i]);z=(np.log(depth)-np.log(depths[i]))/(np.log(depths[i+1])-np.log(depths[i]))
    bt=(1-f)*T[i]+f*T[i+1];be=(1-f)*B[i]+f*B[i+1];tl=(1-z)*T[i]+z*T[i+1];bl=(1-z)*B[i]+z*B[i+1]
    print('depth holdout',c,mu,depth,'T linear/log abs error',abs(bt-tt),abs(tl-tt),'black energy linear/log rel',abs(be.sum()-O.sum())/max(1e-20,O.sum()),abs(bl.sum()-O.sum())/max(1e-20,O.sum()),'T endpoints',T[i+1],tt,T[i],'Bsum endpoints',B[i].sum(),O.sum(),B[i+1].sum(),flush=True)
if __name__=='__main__':run_depth()

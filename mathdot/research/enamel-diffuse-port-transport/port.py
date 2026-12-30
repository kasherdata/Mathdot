from model import *
def mu_phi(M,P):
 mu=(np.arange(M)+.5)/M;phi=(np.arange(P)+.5)*2*PI/P;return mu,phi
def single_bins(S,mu,M,P,K=6):
 x,w=np.polynomial.legendre.leggauss(K);mr=(np.arange(M)[:,None]+(x+1)/2)/M;ph=(np.arange(P)[:,None]+(x+1)/2)*2*PI/P
 v=single_density(S,mu,mr[:,:,None,None],ph[None,None,:,:])
 return np.einsum('ijkl,j,l->ik',v,w,w)*(2*PI/P/M)/4
def reciprocal_bins(mus,T,eta,M,P):
 x,w=np.polynomial.legendre.leggauss(10);mr=(np.arange(M)[:,None]+(x+1)/2)/M
 tt=np.interp(mr,mus,T);row=np.sum((mr*tt)/(PI*eta*eta)*w[None,:],axis=1)*(.5/M)*(2*PI/P)
 return np.repeat(row[:,None],P,axis=1)
def interp_hist(mu,mus,X):
 i=np.clip(np.searchsorted(mus,mu)-1,0,len(mus)-2);a=np.clip((mu-mus[i])/(mus[i+1]-mus[i]),0,1)
 return (1-a)*X[i]+a*X[i+1]
def poisson_fit(X):
 P=X.shape[1];phi=(np.arange(P)+.5)*2*PI/P;row=X.sum(1)
 r=np.divide(X@np.cos(phi),row,out=np.zeros(len(row)),where=row>0);r=np.clip(r,-.96,.96)
 model=(1-r[:,None]**2)/(1-2*r[:,None]*np.cos(phi)+r[:,None]**2)
 return model/np.sum(model,axis=1)[:,None]*row[:,None],r
def fourier(X,k):
 F=np.fft.rfft(X,axis=1);F[:,k+1:]=0;v=np.maximum(0,np.fft.irfft(F,n=X.shape[1],axis=1))
 return v*np.divide(X.sum(1),v.sum(1),out=np.zeros(len(v)),where=v.sum(1)>0)[:,None]
def make(S,N=50000,M=12,P=24):
 mus=np.array([0,.1,.25,.4,.55,.7,.85,1.]);T=[0.];Black=[np.zeros((M,P))];Multi=[Black[0].copy()];Single=[Black[0].copy()]
 Rb=trace(S,.5,N*2,seed=330,mode='bottom');r=bottom_mass(Rb);u=hist(Rb,M,P)
 for i,mu in enumerate(mus[1:]):
  R=trace(S,mu,N,seed=140+i,mode='black');T.append(bottom_mass(R));Black.append(hist(R,M,P));Multi.append(hist(R,M,P,minscatter=2));Single.append(hist(R,M,P,minscatter=1,maxscatter=1))
  ana=single_bins(S,mu,M,P)
  print('isolated top',S.T,S.ss,mu,'T',T[-1],'B',Black[-1].sum(),'one sample/analytic',Single[-1].sum(),ana.sum(),'multi',Multi[-1].sum(),'lost',R['unresolved'],flush=True)
 T=np.array(T);B=np.stack(Black);MM=np.stack(Multi);uu=reciprocal_bins(mus,T,S.eta,M,P)
 # Separate exact consistency checks: values naturally positive, T+B below entry flux; u+r<=1 ideal.
 maxmass=max(B[i].sum()+T[i]+fres(mu,1/S.eta)[0] for i,mu in enumerate(mus))
 print('bottom reciprocity',S.T,S.ss,'r',r,'u sample/reciprocal',u.sum(),uu.sum(),'L2 az avg',np.linalg.norm(uu.sum(1)-u.sum(1))/max(1e-20,np.linalg.norm(u.sum(1))),'cap unresolved',Rb['unresolved'],'energy max top/u+r',maxmass,uu.sum()+r,flush=True)
 # Conservative table repair for rounding/statistical overshoot; preserve reciprocity by not scaling T vs u separately.
 r_safe=min(r,max(0,1-uu.sum()))
 Bsafe=B.copy();Msafe=MM.copy()
 for i,mu in enumerate(mus):
  cap=max(0,1-fres(mu,1/S.eta)[0]-T[i]);scale=min(1.,cap/max(1e-20,B[i].sum()));Bsafe[i]*=scale;Msafe[i]*=scale
 return mus,T,Bsafe,Msafe,r_safe,uu
def predictions(S,bake,mu,rho,M=12,P=24):
 mus,T,B,MM,r,u=bake;ti=np.interp(mu,mus,T);multi=interp_hist(mu,mus,MM);black=interp_hist(mu,mus,B);one=single_bins(S,mu,M,P)
 port=rho*ti/(1-rho*r)*u;no_feedback=rho*ti*u
 uniform=np.repeat(multi.mean(1,keepdims=True),P,axis=1);poiss,rr=poisson_fit(multi);F2=fourier(multi,2)
 # Full physical direct ballistic transmission + up reciprocal ballistic, one scatter in top only;
 # analytic ballistic return coefficient can be included as stronger single path slab baseline.
 ba=ball_T(S,mu);ub=reciprocal_bins(mus,ball_T(S,mus),S.eta,M,P);rb=ballistic_return(S);pball=rho*ba*ub/(1-rho*rb)
 return {'ballistic_single':one+pball,'oracle_T_no_feedback':black+no_feedback,'single_port':one+port,'black_uniform':one+uniform+port,'black_poisson':one+poiss+port,'black_fourier2':one+F2+port,'black_full':black+port}
def run_port():
 for T,c,kind in [(0.3,0,'forward'),(1,0,'forward'),(1,1,'forward'),(1,2,'forward'),(2,2,'forward'),(1,1,'mixed')]:
  S=preset(T,c,kind);b=make(S)
  for mu in [.4,.63,.85]:
   # Independent full ray paths; pigment-only changes evaluated from same paths using order.
   R=trace(S,mu,100000,seed=840,mode='full');Q=trace(S,mu,100000,seed=941,mode='full')
   for rho in [.15,.45,.75,.93]:
    Y=hist(R,rho=rho);Z=hist(Q,rho=rho);pred=predictions(S,b,mu,rho)
    def metrics(P):
     return [np.linalg.norm(P-Y)/max(1e-20,np.linalg.norm(Y)),np.linalg.norm(P.sum(1)-Y.sum(1))/max(1e-20,np.linalg.norm(Y.sum(1))),abs(P.sum()-Y.sum())/max(1e-20,Y.sum())]
    print('comparison',T,c,kind,mu,rho,'true energy',Y.sum(),'MC L2/angular/energy',np.round(metrics(Z),6),'lost',R['unresolved'],Q['unresolved'],flush=True)
    for k,P in pred.items():print('candidate',T,c,kind,mu,rho,k,np.round(metrics(P),6),'energy',P.sum()+fres(mu,1/S.eta)[0],flush=True)
if __name__=='__main__':run_port()

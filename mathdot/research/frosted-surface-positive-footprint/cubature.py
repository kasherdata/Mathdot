"""Positive polynomial cubature on explicit transported receiver footprints."""
import numpy as np
from scipy.optimize import linprog
from model import trace,compact,gaussian,functions,hessian_bounds

def powers(d):return [(i,j) for k in range(d+1) for i in range(k+1) for j in [k-i]]
def features(x,p):
    return np.stack([x[:,0]**i*x[:,1]**j for i,j in p],axis=0)

def cubature(P,W,degree=4,R=2.5):
    mask=np.linalg.norm(P,axis=1)<=R
    p=P[mask];w=W[mask];mass=w.sum();tail=W[~mask].sum()
    center=(p*w[:,None]).sum(0)/mass
    # Partitions with large anisotropy need whitening for stable LP.
    q=p-center
    cov=(q.T*w)@q/mass
    val,V=np.linalg.eigh(cov);scale=np.sqrt(np.maximum(val,1e-12));A=V@np.diag(scale)
    z=q@V/scale
    ps=powers(degree);F=features(z,ps);target=F@(w/mass)
    row=np.maximum(np.max(abs(F),axis=1),1)
    F=F/row[:,None];target=target/row
    # Minimize higher radial moment in normalized coordinates; basic feasible solution sparse.
    obj=np.linalg.norm(q,axis=1)**(degree+1)
    obj/=max(obj.max(),1e-12)
    result=linprog(obj,A_eq=F,b_eq=target,bounds=(0,None),method='highs')
    if not result.success: return None
    ix=result.x>1e-12
    wr=result.x[ix]*mass;P2=p[ix]
    residual=(features(z[ix],ps)@wr-features(z,ps)@w)
    return P2,wr,tail,center,residual,np.array(ps),p,w

def run():
    rng=np.random.default_rng(99833);ph=rng.uniform(-1,1,(16,2))
    cases=[(.95,.06,.06,1.5,.15,1.,.02),(.8,.2,.2,1.5,.15,1.,.02),
           (.5,.2,.2,1.5,.15,1.,.02),(.25,.2,.2,1.5,.15,1.,.02),
           (.7,.3,.1,1.3,.5,.6,.05),(.5,.4,.4,1.5,.3,1.,.1)]
    for i,cfg in enumerate(cases):
        P,W,_,_=trace(cfg,15,110+i)
        pr,wr,_,_=trace(cfg,17,880+i)
        ref=np.stack([wr@functions(pr+s) for s in ph])
        finite=np.stack([W@functions(P+s) for s in ph])
        for degree,n in [(2,9),(4,16),(5,25)]:
            result=cubature(P,W,degree,2.5)
            if result is None:
                print('LP REFUSE',cfg,degree);continue
            p,w,t,c,r,ps,Pt,Wt=result
            pp=p.astype(np.float16).astype(float);ww=w.astype(np.float16).astype(float)
            pc,wc,C,_=compact(P,W,n,2.5)
            pg,wg,_=gaussian(P,W,n,'cov',2.5)
            pred=[np.stack([v@functions(q+s)+t*.5 for s in ph]) for q,v in [(pp,ww),(pc,wc),(pg,wg)]]
            # Rigorous real-arithmetic finite-model directional Taylor bound for sinusoids:
            # exact centered raw projected moments (quantized residual retained) + Taylor tails.
            B=[]
            for k in [.25,.6,1.2,2.4,4.8]:
                for v in [np.array([1.,0]),np.array([0.,1]),np.array([.7,.71414284])]:
                    aa=(Pt-c)@v;bb=(pp-c)@v
                    import math
                    resid=sum(k**j/math.factorial(j)*abs(Wt@(aa**j)-ww@(bb**j)) for j in range(degree+1))
                    rem=k**(degree+1)/math.factorial(degree+1)*(Wt@(abs(aa)**(degree+1))+ww@(abs(bb)**(degree+1)))
                    B.append(.45*(resid+rem)+.5*abs(Wt.sum()-ww.sum())+.5*t)
            B=np.array(B)
            print('case',cfg,'degree',degree,'taps',len(w),'mass residual',abs(w.sum()+t-W.sum()),
                'normalized max residual',max(abs(r)),'packed bytes',len(w)*6,
                'smooth relative RMS lp/compact/cov',*[np.linalg.norm(x[:,:15]-ref[:,:15])/np.linalg.norm(ref[:,:15]) for x in pred],
                'all relative RMS',*[np.linalg.norm(x-ref)/np.linalg.norm(ref) for x in pred],
                'bound violation',np.count_nonzero(abs(pred[0][:,:15]-finite[:,:15])>B[None,:]+1e-11),
                'admitted',np.count_nonzero(B<.01*W.sum())*len(ph),'/',len(ph)*15,flush=True)
if __name__=='__main__':run()

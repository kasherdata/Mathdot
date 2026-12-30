"""One positive ray-slope/path-length atlas reused across known thickness, gap and absorption."""
import numpy as np
from model import trace,compact,functions,hessian_bounds

def dynamic(P,W,n,box,R):
    t0,t1,g0,g1,kmax=box
    # This accept/refuse scope is independent of which receiver geometry is chosen inside box.
    inside=np.ones(len(P),bool)
    for t in [t0,t1]:
        for g in [g0,g1]:
            inside &= np.linalg.norm(t*P[:,:2]+g*P[:,2:4],axis=1)<=R
    tail=W[~inside].sum()
    p=P[inside];w=W[inside]
    # Metric scales directions by maximum displacement; absorption length dimension by max optical density.
    scale=np.array([t1,t1,g1,g1,kmax])
    def stats(ix):
        v=w[ix];m=v.sum();mean=(p[ix]*v[:,None]).sum(0)/m
        q=p[ix]-mean;C=(q.T*v)@q
        return ix,m,mean,C,np.dot(np.diag(C),scale**2)
    cells=[stats(np.arange(len(p)))]
    while len(cells)<n:
        ix,m,mean,C,var=cells.pop(max(range(len(cells)),key=lambda j:cells[j][-1]))
        d=np.linalg.eigh(C*scale[:,None]*scale[None,:])[1][:,-1]
        order=np.argsort(((p[ix]-mean)*scale)@d);k=np.searchsorted(np.cumsum(w[ix[order]]),m/2)+1
        k=max(1,min(k,len(order)-1))
        cells.extend([stats(ix[order[:k]]),stats(ix[order[k:]])])
    # positive exact weighted sum, pack actual centroids and weights separately.
    return np.stack([x[2] for x in cells]),np.array([x[1] for x in cells]),np.stack([x[3] for x in cells]),tail

def run():
    rng=np.random.default_rng(31212)
    H=hessian_bounds()[:15]
    G=np.repeat(.45*np.array([.25,.6,1.2,2.4,4.8]),3)
    materials=[(.95,.06,.06,1.5),(.8,.2,.2,1.5),(.7,.3,.1,1.3),(.5,.2,.2,1.5)]
    box=(.1,.8,.2,1.4,.24);R=5.
    for i,(mu,ax,ay,eta) in enumerate(materials):
        cfg=(mu,ax,ay,eta,.4,.8,0.)
        P,W=trace(cfg,15,20+i,components=True)
        Pr,Wr=trace(cfg,17,820+i,components=True)
        for n in [9,16,25]:
            p,w,C,tail=dynamic(P,W,n,box,R)
            q=p.astype(np.float16).astype(float);v=w.astype(np.float16).astype(float)
            err=[];ba=[];viol=0;admitted=0;count=0
            for j in range(15):
                # Same held-out geometry and lighting shifts for each n.
                g=np.random.default_rng(400+i*100+j)
                t=g.uniform(box[0],box[1]);gap=g.uniform(box[2],box[3]);kap=g.uniform(0,box[4]);s=g.uniform(-.6,.6,2)
                Q=np.column_stack([t*np.eye(2),gap*np.eye(2),np.zeros((2,1))])
                X=P@Q.T;Xr=Pr@Q.T;Xp=p@Q.T;Xq=q@Q.T
                ww=W*np.exp(-kap*P[:,4]);wr=Wr*np.exp(-kap*Pr[:,4]);wp=v*np.exp(-kap*q[:,4])
                F=wr@functions(Xr+s);finite=ww@functions(X+s)
                mid=.5*tail*np.exp(-kap) # bound-based midpoint only, [0,1] synthetic known fields
                approx=wp@functions(Xq+s)+mid
                # Fixed-geometry compact comparator at equal fetch budget; its per-case preprocessing is extra.
                b,bw,_,bt=compact(X,ww,n,R);best=bw@functions(b+s)+.5*bt
                # Stale geometry lookup with same shape no scaling: strong warning on geometry mismatch.
                oldp=P[:,:2]*.4+P[:,2:4]*.8
                old=ww@functions(oldp+s)
                err.append([np.linalg.norm(approx[:15]-F[:15]),np.linalg.norm(best[:15]-F[:15]),np.linalg.norm(old[:15]-F[:15]),np.linalg.norm(F[:15])])
                # Second derivative of exp(-kap L)f(X) along ray-cell segment:
                # directional derivative H||dX||²+2 kap G||dX|| |dL|+kap² |dL|².
                # C is unnormalized central covariance per cell, L>=1, f∈[0,1].
                sx=np.trace(Q@C@Q.T,axis1=1,axis2=2);sl=C[:,4,4]
                B=np.exp(-kap)*(.5*H*sx.sum()+kap*G*np.sqrt(sx*sl).sum()+.5*kap*kap*sl.sum())
                # Explicit quantization residual of offsets, inverse cosine lengths and weights.
                B+=abs(v-w).sum()+np.exp(-kap)*(v@(abs(q[:,4]-p[:,4]))*kap+G*(v@np.linalg.norm(Xq-Xp,axis=1)))+mid
                viol+=np.count_nonzero(abs(approx[:15]-finite[:15])>B+1e-11)
                admitted+=np.count_nonzero(B<.01*ww.sum());count+=15
            err=np.array(err)
            print('dynamic',mu,ax,ay,eta,'nodes',n,'bytes',12*n,'tail',tail/W.sum(),
                  'smooth relative RMS dynamic/fixed/oracle-stale-geometry',*np.sqrt((err[:,:3]**2).sum(0)/(err[:,3]**2).sum()),
                  'violations/admitted/total',viol,admitted,count,flush=True)
if __name__=='__main__':run()

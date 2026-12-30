"""Authored rough-entry/polished-exit planar glass, single-pass microfacet transport."""
import numpy as np
from scipy.stats import qmc
from numpy.polynomial.hermite import hermgauss
PI=np.pi

def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)

def normals(u,wi,ax,ay,vndf=True):
    if not vndf:
        t=np.sqrt(u[:,0]/np.maximum(1-u[:,0],1e-15));p=u[:,1]*2*PI
        return unit(np.stack([ax*t*np.cos(p),ay*t*np.sin(p),np.ones(len(t))],1))
    V=unit(np.array([ax*wi[0],ay*wi[1],wi[2]]))
    t1=np.array([-V[1],V[0],0.]);l=np.linalg.norm(t1);t1=t1/l if l>0 else np.array([1.,0,0])
    t2=np.cross(V,t1)
    r=np.sqrt(u[:,0]);p=u[:,1]*2*PI;x=r*np.cos(p);y=r*np.sin(p)
    s=.5*(1+V[2]);y=(1-s)*np.sqrt(np.maximum(0,1-x*x))+s*y
    m=x[:,None]*t1+y[:,None]*t2+np.sqrt(np.maximum(0,1-x*x-y*y))[:,None]*V
    return unit(np.stack([ax*m[:,0],ay*m[:,1],np.maximum(m[:,2],1e-15)],1))

def Lambda(w,ax,ay):
    m=np.abs(w[...,2]);return .5*(np.sqrt(1+((ax*w[...,0])**2+(ay*w[...,1])**2)/np.maximum(m*m,1e-30))-1)

def snell(d,m,ratio):
    c=-np.sum(d*m,axis=-1);t=1-ratio*ratio*(1-c*c)
    ct=np.sqrt(np.maximum(0,t))
    refr=ratio*d+(ratio*c-ct)[...,None]*m
    f=.5*((ratio*c-ct)/np.maximum(ratio*c+ct,1e-30))**2+.5*((c-ratio*ct)/np.maximum(c+ratio*ct,1e-30))**2
    return refr,np.where(t<=0,1,f),(t>0)&(c>0)

def trace(cfg,n=16,seed=123,vndf=True,components=False):
    # cfg=(incident cosine, ax, ay, IOR, plate thickness, receiver gap, absorption)
    mu,ax,ay,eta,t,gap,sigma=cfg
    wi=np.array([np.sqrt(1-mu*mu),0,mu])
    uv=qmc.Sobol(2,scramble=True,seed=seed).random_base2(n)
    h=normals(uv,wi,ax,ay,vndf)
    di,F1,ok=snell(-wi,h,1/eta)
    d2,F2,ok2=snell(di,np.array([0.,0,1.]),eta)
    lam=Lambda(wi,ax,ay)
    ratio=(1+lam)/(1+lam+Lambda(di,ax,ay))
    weight=ratio*(1-F1)*(1-F2)*np.exp(-sigma*t/np.maximum(-di[:,2],1e-15))
    if not vndf:
        weight*=np.maximum(h@wi,0)/(np.maximum(h[:,2],1e-15)*mu*(1+lam))
    keep=ok&ok2&(di[:,2]<-1e-12)&(d2[:,2]<-1e-12)
    weight=np.where(keep,weight,0.)
    # Chief ray, same two interfaces. Receiver displacement relative smooth ray.
    c,_,_=snell(-wi,np.array([0.,0,1.]),1/eta)
    c2,_,_=snell(c,np.array([0.,0,1.]),eta)
    cen=t*c[:2]/(-c[2])+gap*c2[:2]/(-c2[2])
    pos=t*di[keep,:2]/(-di[keep,2,None])+gap*d2[keep,:2]/(-d2[keep,2,None])-cen
    W=weight[keep]/len(uv)
    if components:
        # Caller uses sigma=0, then exact per-ray absorption after changing thickness.
        A=di[keep,:2]/(-di[keep,2,None])-c[:2]/(-c[2])
        B=d2[keep,:2]/(-d2[keep,2,None])-c2[:2]/(-c2[2])
        L=1/(-di[keep,2])
        return np.column_stack([A,B,L]),W
    return pos,W,cen,{'transmitted':W.sum(),'accepted fraction':keep.mean(),
        'tir fraction':np.mean(ok & ~ok2 & (di[:,2]<0))}
    
def compact(pos,W,n=9,R=5.):
    # Positive adaptive partition; exact centroid in each cell; prioritize its variance contribution.
    ins=np.linalg.norm(pos,axis=1)<=R
    tail=W[~ins].sum()
    P=pos[ins];V=W[ins]
    def stats(ix):
        w=V[ix];m=w.sum();c=(w[:,None]*P[ix]).sum(0)/m
        q=P[ix]-c;C=(q.T*w)@q
        return (ix,m,c,C,float(np.trace(C)))
    cells=[stats(np.arange(len(P)))]
    while len(cells)<n:
        j=max(range(len(cells)),key=lambda k:cells[k][4])
        ix,m,c,C,var=cells.pop(j);q=P[ix]-c
        d=np.linalg.eigh(C)[1][:,-1];s=q@d;order=np.argsort(s,kind='stable')
        k=np.searchsorted(np.cumsum(V[ix[order]]),m*.5)+1
        k=max(1,min(k,len(order)-1))
        cells.extend([stats(ix[order[:k]]),stats(ix[order[k:]])])
    return np.stack([c[2] for c in cells]),np.array([c[1] for c in cells]),np.stack([c[3] for c in cells]),tail

def gaussian(pos,W,n=9,mode='cov',R=5.):
    # Same exact support/known tail as compact method. Strong centroid-covariance baseline.
    ins=np.linalg.norm(pos,axis=1)<=R
    p=pos[ins];w=W[ins];mass=w.sum();c=(p*w[:,None]).sum(0)/mass
    q=p-c;C=(q.T*w)@q/mass
    if mode=='isotropic':C=np.eye(2)*np.trace(C)/2;c=np.zeros(2)
    val,U=np.linalg.eigh(C);A=U@np.diag(np.sqrt(np.maximum(val,0)))
    k=int(np.sqrt(n));u,v=hermgauss(k)
    xy=np.stack(np.meshgrid(u,u,indexing='ij'),-1).reshape(-1,2)
    wv=np.outer(v,v).ravel()/PI*mass
    return c+np.sqrt(2)*xy@A.T,wv,W[~ins].sum()

def functions(p):
    # Each value between 0 and 1. C2 sinusoids and smooth edged pattern plus hard edge controls.
    x,y=p[...,0],p[...,1];f=[]
    for k in [.25,.6,1.2,2.4,4.8]:
        f.extend([.5+.45*np.sin(k*x+.3),.5+.45*np.cos(k*y-.4),.5+.45*np.sin(k*(.7*x+.71414284*y)+1.)])
    f.extend([.4+.2*np.tanh((x+.25)*3)+.15*np.tanh((y-.1)*3),.1+.8*(x>.15),
              .15+.7*((np.floor(2*x)+np.floor(2*y))%2==0)])
    return np.stack(f,axis=-1)

def hessian_bounds():
    H=[]
    for k in [.25,.6,1.2,2.4,4.8]:H.extend([.45*k*k]*3)
    # Max abs tanh second derivative 4/(3sqrt3), componentwise Hessian.
    H.extend([.2*9*4/(3*np.sqrt(3)),np.inf,np.inf])
    return np.array(H)

def evaluate():
    rng=np.random.default_rng(2026)
    cases=[(.95,.06,.06,1.5,.15,1.,.02),(.8,.2,.2,1.5,.15,1.,.02),
           (.5,.2,.2,1.5,.15,1.,.02),(.25,.2,.2,1.5,.15,1.,.02),
           (.7,.3,.1,1.3,.5,.6,.05),(.7,.1,.3,1.6,.1,1.5,.05),
           (.5,.4,.4,1.5,.3,1.,.1),(.8,.4,.15,1.5,1.,.1,.1),
           (.95,.25,.25,1.12,.15,1.,.02)]
    H=hessian_bounds()
    for k,cfg in enumerate(cases):
        p,w,cen,info=trace(cfg,15,100+k)
        pr,wr,_,rinfo=trace(cfg,19,450+k)
        shift=rng.uniform(-1,1,(24,2))
        # train finite-reference and independent QMC reference; estimate numerical disagreement.
        r=np.stack([wr@functions(pr+s) for s in shift])
        rt=np.stack([w@functions(p+s) for s in shift])
        print('case',cfg,'train/ref',info['transmitted'],rinfo['transmitted'],'tir',rinfo['tir fraction'],
            'reference discrepancy',np.linalg.norm(rt-r)/np.linalg.norm(r),flush=True)
        for R in [2.5,5.]:
            for n in [9,16,25]:
                xc,wc,C,tail=compact(p,w,n,R)
                cg,wg,_=gaussian(p,w,n,'cov',R)
                ig,wi,_=gaussian(p,w,n,'isotropic',R)
                # Tail midpoint is just a bounded estimate on these known [0,1] fields, not inferred pixels.
                v=[np.stack([wt@functions(x+s)+tail*.5 for s in shift]) for x,wt in [(xc,wc),(cg,wg),(ig,wi)]]
                vals=[np.linalg.norm(a-r)/np.linalg.norm(r) for a in v]
                # Only a finite represented training measure certificate. H∞ hard edge deliberately refused.
                bound=.5*H*np.trace(C,axis1=1,axis2=2).sum()+tail*.5
                finite=np.isfinite(bound)
                dev=abs(v[0]-rt)
                accept=(bound[None,:]<=.01*info['transmitted'])&finite[None,:]
                print('  radius n tail/total',R,n,tail/w.sum(),'relative RMS compact/cov/iso',*vals,
                    'smooth RMS',*[np.linalg.norm(a[:,:15]-r[:,:15])/np.linalg.norm(r[:,:15]) for a in v],
                    'max subcell variance=',np.trace(C,axis1=1,axis2=2).sum(),
                    'bound violations/admission/total',np.count_nonzero((dev>bound[None,:]+1e-11)&finite[None,:]),
                    np.count_nonzero(accept)*len(shift),len(shift)*len(H),flush=True)
if __name__=='__main__':evaluate()

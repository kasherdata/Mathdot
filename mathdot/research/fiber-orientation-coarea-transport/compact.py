"""Compact positive local angular LUT and conditional normalizer/skip for coarea hair."""
import numpy as np
from model import *

def pack(tab,nm=33,np_=129,warp='angle'):
    u=np.linspace(0,1,nm)
    mu=(np.sin(u*np.arcsin(.999)) if warp=='angle' else u*.999)
    p=np.linspace(0,PI,np_)
    M,P=np.meshgrid(mu,p,indexing='ij');Y=sample(tab,M,P).sum(2)
    # exact summed RGB local response, separate optical palettes; channels positive.
    return Y.astype(np.float16),warp
def evaluate_pack(pack,mu,p):
    A,warp=pack;nm,np_=A.shape[:2]
    u=np.arcsin(np.minimum(mu,.999))/np.arcsin(.999) if warp=='angle' else mu/.999
    x=np.clip(u,0,1)*(nm-1);i=np.minimum(nm-2,np.floor(x).astype(int));s=x-i
    y=np.clip(p/PI,0,1)*(np_-1);j=np.minimum(np_-2,np.floor(y).astype(int));t=y-j
    A=A.astype(np.float32)
    a=(1-t)[...,None,None]*A[i,j]+t[...,None,None]*A[i,j+1]
    b=(1-t)[...,None,None]*A[i+1,j]+t[...,None,None]*A[i+1,j+1]
    return (1-s)[...,None,None]*a+s[...,None,None]*b

def approx_i0e(k):
    x=np.maximum(k,1e-8)
    # Stable positive asymptotic on K>=8; positive half LUT for the low range.
    a=(1+1/(8*x)+9/(128*x*x)+225/(3072*x*x*x))/np.sqrt(2*PI*x)
    grid=np.linspace(0,8,129);values=i0e(grid).astype(np.float16).astype(float)
    b=np.interp(k,grid,values)
    return np.where(k>=8,a,b)

def fast(D,V,kappa,tab,packed,n=5,rule='gh',skip=1e-5):
    e1,e2,K,S,q=circle(D,V,kappa)
    a=K/kappa if kappa>0 else np.zeros(len(K))
    # Exact upper bound for finite positive local LUT (s<=1, I0e<=1).
    u=(kappa*np.exp(kappa*(a-1))/(-np.expm1(-2*kappa))/np.maximum(q,1e-30)) if kappa else .5/np.maximum(q,1e-30)
    M=tab[1].sum(2).max((0,1))  # max over represented local table, per palette/channel
    bound=u[:,None,None]*M
    allowed=(bound.max((1,2))<=skip)
    psi,w=conditional_nodes(K,n,rule)
    T=np.cos(psi)[...,None]*e1[:,None,:]+np.sin(psi)[...,None]*e2[:,None,:]
    axial=T@D;mu=np.abs(axial);s=np.sqrt(np.maximum(0,1-mu*mu))
    phi=np.arccos(np.clip((-(D@V.T)[:,None]+axial*axial)/np.maximum(s*s,1e-20),-1,1))
    if packed is None:local=sample(tab,mu,phi).sum(2)
    else:local=evaluate_pack(packed,mu,phi)
    Sapprox=S*approx_i0e(K)/i0e(K)
    val=np.sum(w[...,None,None]*local*s[...,None,None],1)*Sapprox[:,None,None]
    # Conservative skip bound refers to original represented local LUT, not exact geometry or device.
    return np.where(allowed[:,None,None],0,val),allowed,bound

def run():
    tab=build()
    K=np.geomspace(.001,600,100000);print('normalizer cheap max relative',np.max(abs(approx_i0e(K)-i0e(K))/i0e(K)),flush=True)
    packs=[(f'{nm}x{np_}-{warp}',pack(tab,nm,np_,warp)) for nm,np_ in [(17,65),(33,129),(65,257)] for warp in ['angle','uniform']]
    rng=np.random.default_rng(771)
    for k,t in [(30,0),(120,35),(300,65),(10,50),(200,0)]:
        # Importance-stratified directions across the actual cone and hemisphere, include rough off-axis.
        D=np.array([np.cos(np.deg2rad(t)),0,np.sin(np.deg2rad(t))])
        z=np.r_[rng.uniform(-1,1,2048),np.clip(rng.normal(D[2],1/np.sqrt(k),2048),-.999,.999)]
        p=rng.uniform(-PI,PI,len(z));V=np.column_stack([np.sqrt(1-z*z)*np.cos(p),np.sqrt(1-z*z)*np.sin(p),z])
        V=V[np.linalg.norm(V-D,axis=1)>.20]
        ref,_=coarea(D,V,k,tab,192,'uniform');ref=ref.sum(1)
        # Point metric across authored queries, no claim uniform angular integration.
        for n,r in [(3,'gh'),(5,'gh'),(5,'uniform'),(9,'gh')]:
            y,a,b=fast(D,V,k,tab,None,n,r)
            viol=np.count_nonzero(abs(ref[a])>b[a]+1e-12)
            print('case',k,t,n,r,'full-table relative RMS',rel(y,ref),'skip',a.sum(),len(V),'bound violations',viol,flush=True)
        for name,p in packs:
            y,a,b=fast(D,V,k,tab,p,5,'gh')
            print(' ',name,'bytes / palette RGB',p[0][:,:,0].nbytes,'RMS',rel(y,ref),
                  'worst per-palette L2',max(rel(y[:,j],ref[:,j]) for j in range(len(PALETTES))),flush=True)
if __name__=='__main__':run()

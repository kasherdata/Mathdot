"""Plane-parallel isotropic dust layer; independently generated synthetic material benchmark."""
import numpy as np
from scipy.linalg import solve
from scipy.interpolate import RegularGridInterpolator
from numpy.polynomial.legendre import leggauss
from scipy.optimize import nnls
PI=np.pi

def nodes(n):
    x,w=leggauss(n);return (x+1)/2,w/2

def substrate(mi,mo,phi,alpha,kd,ks):
    # outward vectors. phi=pi means mirror direction. Isotropic GGX, constant conductor Fresnel.
    si=np.sqrt(np.maximum(0,1-mi*mi));so=np.sqrt(np.maximum(0,1-mo*mo))
    dot=mi*mo+si*so*np.cos(phi)
    hn2=(mi+mo)**2/np.maximum(2*(1+dot),1e-30)
    a2=alpha*alpha
    d=a2/(PI*(1+(a2-1)*hn2)**2)
    def g1(m): return 2*m/(m+np.sqrt(a2+(1-a2)*m*m))
    return kd/PI+ks*d*g1(mi)*g1(mo)/(4*mi*mo)

def bare_matrix(mu,w,alpha,kd,ks,nphi=256):
    phi=(np.arange(nphi)+.5)*2*PI/nphi
    brdf=substrate(mu[None,:,None],mu[:,None,None],phi,alpha,kd,ks).mean(axis=2)
    return brdf*(2*PI*mu*w)[None,:]

def slab(mu,w,tau,omega,m=128):
    # Exact double cell integral of transport kernel for piecewise-constant source.
    n=len(mu);d=np.exp(-tau/mu);D=np.diag(d)
    if tau==0: return np.zeros((n,n)),D,np.zeros((n,n)),np.zeros((n,n))
    dz=tau/m;z=np.arange(m)*dz
    e=-np.expm1(-dz/mu)
    u=np.exp(-z[:,None]/mu[None,:])*(mu*e/dz)[None,:]
    dzmu=dz/mu
    off=abs(np.arange(m)[:,None]-np.arange(m)[None,:])
    A=np.zeros((m,m))
    for j in range(n):
        v=np.exp(-np.maximum(off-1,0)*dzmu[j])*(e[j]*e[j]/dzmu[j])
        np.fill_diagonal(v,2*(1-e[j]/dzmu[j]))
        A+=w[j]*v
    rhs=omega*.5*u*w[None,:]
    src=solve(np.eye(m)-omega*.5*A,rhs,assume_a='pos')
    out=(dz/mu)[:,None]*u.T
    R=out@src;T=D+out[:,::-1]@src
    return R,T,out@rhs,out[:,::-1]@rhs

def layered(mu,w,tau,omega,alpha,kd,ks,m=128,nphi=256):
    S=bare_matrix(mu,w,alpha,kd,ks,nphi)
    R,T,R1,T1=slab(mu,w,tau,omega,m)
    D=np.diag(np.exp(-tau/mu));I=np.eye(len(mu))
    full=R+T@solve(I-S@R,S@T)
    ballistic=D@S@D
    correction=(full-ballistic)/(2*PI*mu*w)[None,:]
    first=(R1+T1@S@D+D@S@T1+D@S@R1@S@D)/(2*PI*mu*w)[None,:]
    return correction,first,full

def symmetric_table(mu,K,x,log=True):
    # Bilinear interpolation of symmetric table, no extrapolation. Both axes same grid.
    z=np.log(np.maximum(K,1e-30)) if log else K
    f=RegularGridInterpolator((mu,mu),z,bounds_error=True)
    p=f(x)
    return np.exp(p) if log else p

def coverage(mu_i,mu_o,phi,dust_tau,omega,alpha,kd,ks):
    return substrate(mu_i,mu_o,phi,alpha,kd,ks)*np.exp(-dust_tau*(1/mu_i+1/mu_o))

def rel(a,b):
    return np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-30)

def evaluate():
    mu,w=nodes(64);mu2,w2=nodes(40)
    phi=np.linspace(0,2*PI,65)
    rng=np.random.default_rng(250112)
    configs=[(.04,.36,.2,.55,.07),(.18,.65,.3,.55,.07),(.6,.8,.4,.55,.07),
             (.04,.7,.15,0,.85),(.18,.85,.25,0,.85),(.6,.9,.45,0,.85),
             (1.8,.7,.7,.4,.1),(3.2,.97,.3,.1,.65),(.3,.2,.5,.5,.3)]
    for tau,omega,a,kd,ks in configs:
        K,K1,M=layered(mu,w,tau,omega,a,kd,ks,m=160,nphi=384)
        Kref,_,_=layered(mu,w,tau,omega,a,kd,ks,m=320,nphi=768)
        Kcoarse,_,_=layered(mu2,w2,tau,omega,a,kd,ks,m=160,nphi=384)
        valid=(mu>mu2[0])&(mu<mu2[-1])
        q=np.stack(np.meshgrid(mu[valid],mu[valid],indexing='ij'),-1)
        coarse=symmetric_table(mu2,Kcoarse,q,False)
        print('scene',tau,omega,a,kd,ks,'minK reciprocity err albedo(max) convergence(depth/angle)',
              K.min(),np.max(abs(K-K.T)),np.max((mu*w)@M/(mu*w)),rel(K,Kref),rel(coarse,Kref[np.ix_(valid,valid)]),flush=True)
        # Midrange/oblique samples include aligned azimuth and off-specular.
        uv=rng.uniform(.04,.99,(4096,2));ph=rng.uniform(0,2*PI,4096)
        bare=substrate(uv[:,1],uv[:,0],ph,a,kd,ks)
        B=bare*np.exp(-tau*np.sum(1/uv,axis=1))
        true=B+symmetric_table(mu,Kref,uv)
        single=B+symmetric_table(mu,K1,uv)
        # Strong fitted two-term material blend: nonnegative bare + flat diffuse.
        # Fit on disjoint samples including angle dependence of bare.
        uv0=rng.uniform(.04,.99,(4096,2));ph0=rng.uniform(0,2*PI,4096)
        b0=substrate(uv0[:,1],uv0[:,0],ph0,a,kd,ks)
        y0=b0*np.exp(-tau*np.sum(1/uv0,axis=1))+symmetric_table(mu,Kref,uv0)
        coef=nnls(np.stack([b0,np.ones_like(b0)],1),y0)[0]
        blend=coef[0]*bare+coef[1]
        # Plain Beer attenuated bare + optimal constant diffuse dust (strong baseline).
        const=np.mean(y0-b0*np.exp(-tau*np.sum(1/uv0,axis=1)));beerc=B+const
        print('  baseline errors blend/beer+constant/single',rel(blend,true),rel(beerc,true),rel(single,true),flush=True)
        for n in [4,8,12,16]:
            # table samples from converged reference at Chebyshev-Lobatto angular coords in valid interval
            x=.035+.96*(1-np.cos(np.linspace(0,PI,n)))/2
            grid=np.stack(np.meshgrid(x,x,indexing='ij'),-1)
            tab=symmetric_table(mu,K,grid).astype(np.float16).astype(float)
            pred=B+symmetric_table(x,tab,uv)
            print('  LUT',n,'bytes',2*n*n,'relative/mean/worst',rel(pred,true),
                  np.mean(abs(pred-true)/true),np.max(abs(pred-true)/true),flush=True)
if __name__=='__main__':evaluate()

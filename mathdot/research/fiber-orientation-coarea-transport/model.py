"""Coarea integration of authored tangent orientation ensemble: positive local optical paths."""
import numpy as np
from scipy.special import i0e
from numpy.polynomial.hermite import hermgauss
from numpy.polynomial.legendre import leggauss
PI=np.pi
PALETTES=np.array([[.025,.035,.045],[.12,.28,.55],[.60,1.4,2.7],[2.5,3.2,4.0],[.08,1.5,.18]])
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
def fres(ci,ct,eta):
    return .5*((ci-eta*ct)/np.maximum(ci+eta*ct,1e-30))**2+.5*((eta*ci-ct)/np.maximum(eta*ci+ct,1e-30))**2
def build(eta=1.55,sigma=.10,N=32768,nmu=129,nphi=1024,maxp=12):
    # Uniform impact intervals, independently derived R/TT/TRT and higher-order circular ray paths.
    mu=np.linspace(0,.999,nmu)
    h=(np.arange(N)+.5)*2/N-1;gi=np.arcsin(h);cg=np.sqrt(1-h*h)
    freq=np.fft.rfftfreq(nphi,1/nphi);blur=np.exp(-.5*(freq*sigma)**2)
    table=np.zeros((nmu,nphi,4,len(PALETTES),3),np.float32);tail=0
    for i,u in enumerate(mu):
        s=np.sqrt(1-u*u);st=np.sqrt(1-(u/eta)**2);e=eta*st/s
        gt=np.arcsin(h/e);ct=np.cos(gt);F=fres(s*cg,st*ct,eta)
        length=ct/st
        idx=np.floor((-2*gi%(2*PI))/(2*PI)*nphi).astype(int)%nphi
        refl=np.bincount(idx,weights=F,minlength=nphi)/N*nphi/(2*PI)
        refl=np.fft.irfft(np.fft.rfft(refl)*blur,nphi);table[i,:,0,:,:]=np.maximum(refl[:,None,None],0)
        for p in range(1,maxp+1):
            az=(p*PI+2*p*gt-2*gi)%(2*PI);idx=np.floor(az/(2*PI)*nphi).astype(int)%nphi
            w0=(1-F)**2*F**(p-1)/N*nphi/(2*PI)
            W=w0[:,None]*np.exp(-p*length[:,None]*PALETTES.ravel())
            group=min(p,3)
            hist=np.stack([np.bincount(idx,weights=W[:,k],minlength=nphi) for k in range(W.shape[1])],1)
            val=np.fft.irfft(np.fft.rfft(hist,axis=0)*blur[:,None],nphi,axis=0)
            table[i,:,group]+=np.maximum(val.reshape(nphi,len(PALETTES),3),0).astype(np.float32)
        tail=max(tail,float(np.mean((1-F)*F**maxp)))
    print('LUT optical omitted high-order energy bound (unabsorbed per local intercepted flux)',tail,flush=True)
    return mu,table

def sample(tab,mu,phi):
    grid,A=tab;nm,nphi=A.shape[:2]
    x=np.clip(mu,grid[0],grid[-1])/grid[-1]*(nm-1);i=np.minimum(nm-2,np.floor(x).astype(int));s=x-i
    y=(phi%(2*PI))/(2*PI)*nphi-.5;j=np.floor(y).astype(int);t=y-j
    f0=(1-t)[...,None,None,None]*A[i,j%nphi]+t[...,None,None,None]*A[i,(j+1)%nphi]
    f1=(1-t)[...,None,None,None]*A[i+1,j%nphi]+t[...,None,None,None]*A[i+1,(j+1)%nphi]
    return (1-s)[...,None,None,None]*f0+s[...,None,None,None]*f1

def circle(D,V,kappa):
    # Unit sphere tangent p(T)=kappa exp(kappa*Tz)/(4pi sinh kappa).
    q=D[None,:]-V;normq=np.linalg.norm(q,axis=1);n=q/np.maximum(normq[:,None],1e-30)
    z=np.array([0.,0.,1.]);p=z-n*n[:,2:3];a=np.linalg.norm(p,axis=1)
    fallback=unit(np.cross(n,np.array([1.,0,0])))
    e1=np.where(a[:,None]>1e-10,p/np.maximum(a[:,None],1e-30),fallback)
    e2=np.cross(n,e1)
    K=kappa*a
    if kappa==0:scale=.5/np.maximum(normq,1e-30)
    else:scale=kappa*np.exp(kappa*(a-1))*i0e(K)/(-np.expm1(-2*kappa))/np.maximum(normq,1e-30)
    return e1,e2,K,scale,normq

def conditional_nodes(K,n,rule):
    if rule=='uniform':
        psi=np.broadcast_to((np.arange(n)+.5)*2*PI/n-PI,(len(K),n))
        w=np.exp(K[:,None]*(np.cos(psi)-1));w/=w.sum(1)[:,None]
        return psi,w
    if n==1:return np.zeros((len(K),1)),np.ones((len(K),1))
    x,w0=hermgauss(n)
    # Exact sine-half transform, treat Jacobian as positive quadrature weight.
    psi=np.zeros((len(K),n));w=np.zeros_like(psi)
    good=K>max(5.,(np.max(abs(x))**2)/2*1.15)
    if np.any(good):
        t=x[None,:]/np.sqrt(2*K[good,None]);psi[good]=2*np.arcsin(t)
        w[good]=w0[None,:]/np.sqrt(1-t*t);w[good]/=w[good].sum(1)[:,None]
    if np.any(~good):
        psi[~good],w[~good]=conditional_nodes(K[~good],n,'uniform')
    return psi,w

def coarea(D,V,kappa,tab,n=192,rule='uniform',chunk=384):
    out=[];bad=[]
    for b in range(0,len(V),chunk):
        P=V[b:b+chunk];e1,e2,K,S,q=circle(D,P,kappa);psi,w=conditional_nodes(K,n,rule)
        T=np.cos(psi)[...,None]*e1[:,None,:]+np.sin(psi)[...,None]*e2[:,None,:]
        axial=T@D;u=np.abs(axial);s=np.sqrt(np.maximum(0,1-u*u))
        dot=D@P.T;cp=np.clip((-dot[:,None]+axial*axial)/np.maximum(s*s,1e-20),-1,1)
        phi=np.arccos(cp)
        val=sample(tab,u,phi)
        local=s[...,None,None,None]*val
        v=np.sum(w[...,None,None,None]*local,1)*S[:,None,None,None]
        out.append(v);bad.append(np.max(u,axis=1)>.999)
    return np.concatenate(out),np.concatenate(bad)

def directions(nz=32,np_=64,nq=2):
    x,w=leggauss(nq)
    zs=(np.arange(nz)[:,None]+(x+1)[None,:]/2)*2/nz-1
    ps=(np.arange(np_)[:,None]+(x+1)[None,:]/2)*2*PI/np_
    Z=np.broadcast_to(zs[:,None,:,None],(nz,np_,nq,nq));P=np.broadcast_to(ps[None,:,None,:],Z.shape)
    V=np.stack([np.sqrt(1-Z*Z)*np.cos(P),np.sqrt(1-Z*Z)*np.sin(P),Z],-1)
    return V.reshape(-1,3),np.outer(w,w)/4*(4*PI/(nz*np_))
def raster(x,W,nz=32,np_=64,nq=2):
    return np.sum(x.reshape(nz,np_,nq,nq,*x.shape[1:])*W.reshape((1,1,nq,nq)+(1,)*(x.ndim-1)),axis=(2,3))
def vMF(N,k,rg):
    u=rg.random(N)
    z=2*u-1 if k==0 else 1+np.log(u+(1-u)*np.exp(-2*k))/k
    p=rg.uniform(0,2*PI,N)
    return np.column_stack([np.sqrt(np.maximum(0,1-z*z))*np.cos(p),np.sqrt(np.maximum(0,1-z*z))*np.sin(p),z])
def refract(d,n,ratio):
    ci=-np.sum(d*n,axis=1);t=1-ratio*ratio*(1-ci*ci);ct=np.sqrt(np.maximum(0,t))
    return ratio*d+(ratio*ci-ct)[:,None]*n,ci,ct,t>0
def reflect(d,n):return d-2*np.sum(d*n,axis=1)[:,None]*n

def mc(D,kappa,sigma,N,seed,eta=1.55,nz=32,np_=64,chord=False):
    # Independent explicit entry/exit intersection directions in 3D (not histogram formula).
    rg=np.random.default_rng(seed);T=vMF(N,kappa,rg);incident=np.broadcast_to(D,(N,3))
    mu=T@D;proj=incident-mu[:,None]*T;s=np.linalg.norm(proj,axis=1)
    a=unit(proj);b=np.cross(T,a);h=rg.uniform(-1,1,N)
    pos=-np.sqrt(1-h*h)[:,None]*a+h[:,None]*b
    refr,ci,ct,valid=refract(incident,pos,1/eta);F=fres(ci,ct,eta)
    R=rg.random(N)<F;V=reflect(incident,pos);length=np.zeros(N);order=np.zeros(N,int);alive=np.flatnonzero(~R);d=refr.copy()
    for _ in range(256):
        if not len(alive):break
        tt=T[alive];ud=d[alive];P=pos[alive]
        dz=ud-np.sum(ud*tt,axis=1)[:,None]*tt
        dt=-2*np.sum(P*dz,axis=1)/np.maximum(np.sum(dz*dz,axis=1),1e-30)
        dt=np.maximum(0,dt);length[alive]+=dt/2;order[alive]+=1
        P=unit(P+dt[:,None]*dz);pos[alive]=P
        tr,ci,ct,ok=refract(ud,-P,eta);f=np.where(ok,fres(ct,ci,eta),1.)
        R=rg.random(len(alive))<f
        V[alive[~R]]=tr[~R];d[alive[R]]=reflect(ud[R],P[R]);alive=alive[R]
    keep=np.ones(N,bool);keep[alive]=False
    # Circular azimuth roughness, rotate outgoing direction around actual fibre axis.
    p=rg.normal(0,sigma,N);u=np.sum(V*T,axis=1);P=V-u[:,None]*T
    V=u[:,None]*T+np.cos(p)[:,None]*P+np.sin(p)[:,None]*np.cross(T,P)
    if chord:
        U=unit(np.array([0.,0.,1.])-D*D[2]);W=np.cross(D,U)
        radius=np.sqrt(np.maximum(0,2*(1-V@D)))
        iz=np.clip((radius*nz/2).astype(int),0,nz-1)
        ip=np.floor((np.arctan2(V@W,V@U)%(2*PI))/(2*PI)*np_).astype(int)%np_
    else:
        iz=np.clip(((V[:,2]+1)*nz/2).astype(int),0,nz-1)
        ip=np.floor((np.arctan2(V[:,1],V[:,0])%(2*PI))/(2*PI)*np_).astype(int)%np_
    group=np.minimum(order,3);index=(iz*np_+ip)*4+group
    W=s[:,None]*np.exp(-length[:,None]*PALETTES.ravel())*keep[:,None]
    H=np.stack([np.bincount(index,weights=W[:,i],minlength=nz*np_*4)/N for i in range(W.shape[1])],1)
    print('MC unresolved',len(alive),'mass',H.sum(0).reshape(len(PALETTES),3),flush=True)
    return H.reshape(nz,np_,4,len(PALETTES),3)

def rel(a,b):return np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-30)
def sep_oracle(R):
    # Strong nonnegative separable rank-1 per lobe/pigment/channel, with oracle exact marginals.
    # R shape [z,az,order,palette,channel].
    total=R.sum((0,1),keepdims=True)
    return R.sum(1,keepdims=True)*R.sum(0,keepdims=True)/np.maximum(total,1e-30)
def rank1(R):
    Z=R.reshape(R.shape[0],R.shape[1],-1);Y=np.zeros_like(Z)
    for i in range(Z.shape[-1]):
        u,s,v=np.linalg.svd(Z[:,:,i],full_matrices=False);Y[:,:,i]=abs(u[:,0,None]*v[None,0,:])*s[0]
    return Y.reshape(R.shape)
def run():
    tab=build();nz,np_=32,64;V,W=directions(nz,np_,2)
    for k,tilt in [(30,0),(120,35),(300,65),(10,50),(200,0)]:
        D=np.array([np.cos(np.deg2rad(tilt)),0,np.sin(np.deg2rad(tilt))])
        ref,bad=coarea(D,V,k,tab,192,'uniform')
        ref=raster(ref,W)
        mc0=mc(D,k,.1,2**19,810+k+tilt)
        vc=np.sum(V.reshape(nz,np_,2,2,3)*W[None,None,:,:,None],axis=(2,3))/(4*PI/(nz*np_))
        # q small bins need angular integration around genuine forward singularity (explicit refusal).
        safe=np.linalg.norm(vc-D,axis=2)>.20
        ref2,_=coarea(D,V[::17],k,tab,384,'uniform')
        ref1,_=coarea(D,V[::17],k,tab,192,'uniform')
        print('case',k,tilt,'reference angular convergence',rel(ref1,ref2),'q-masked/total',safe.sum(),safe.size,
              'ref/MC rel safe',rel(ref[safe].sum(1),mc0[safe].sum(1)),
              'ref/MC rel incl singular',rel(ref.sum(2),mc0.sum(2)),flush=True)
        cand={'sep-oracle':sep_oracle(ref),'rank1-L2-oracle':rank1(ref)}
        for n in [1,3,5,9,17]:
            p,_=coarea(D,V,k,tab,n,'gh')
            cand['gh'+str(n)]=raster(p,W)
        for name,Y in cand.items():
            print('  ',name,'safe total by pigment',*[round(rel(Y[safe].sum(1)[:,j,:],ref[safe].sum(1)[:,j,:]),6) for j in range(len(PALETTES))],
                  'safe all-lobes',rel(Y[safe],ref[safe]),'global mass error',np.max(abs(Y.sum((0,1,2))-ref.sum((0,1,2)))/np.maximum(ref.sum((0,1,2)),1e-30)),flush=True)
        print('reference projected escaped mass vs MC',ref.sum((0,1,2)),mc0.sum((0,1,2)),flush=True)
if __name__=='__main__':run()

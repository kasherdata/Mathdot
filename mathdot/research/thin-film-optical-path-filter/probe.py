import numpy as np,json
DATA=json.loads("{\"Au\":[[0.3542,1.5,1.866],[0.3679,1.48,1.895],[0.3815,1.46,1.933],[0.3974,1.47,1.952],[0.4133,1.46,1.958],[0.4305,1.45,1.948],[0.4509,1.38,1.914],[0.4714,1.31,1.849],[0.4959,1.04,1.833],[0.5209,0.62,2.081],[0.5486,0.43,2.455],[0.5821,0.29,2.863],[0.6168,0.21,3.272],[0.6595,0.14,3.697],[0.7045,0.13,4.103],[0.756,0.14,4.542],[0.8211,0.16,5.083]],\"Ag\":[[0.3542,0.1,1.419],[0.3679,0.07,1.657],[0.3815,0.05,1.864],[0.3974,0.05,2.07],[0.4133,0.05,2.275],[0.4305,0.04,2.462],[0.4509,0.04,2.657],[0.4714,0.05,2.869],[0.4959,0.05,3.093],[0.5209,0.05,3.324],[0.5486,0.06,3.586],[0.5821,0.05,3.858],[0.6168,0.06,4.152],[0.6595,0.05,4.483],[0.7045,0.04,4.838],[0.756,0.03,5.242],[0.8211,0.04,5.727]],\"Cu\":[[0.3542,1.37,1.916],[0.3679,1.36,1.975],[0.3815,1.33,2.045],[0.3974,1.32,2.116],[0.4133,1.28,2.207],[0.4305,1.25,2.305],[0.4509,1.24,2.397],[0.4714,1.25,2.483],[0.4959,1.22,2.564],[0.5209,1.18,2.608],[0.5486,1.02,2.577],[0.5821,0.7,2.704],[0.6168,0.3,3.205],[0.6595,0.22,3.747],[0.7045,0.21,4.205],[0.756,0.24,4.665],[0.8211,0.26,5.18]]}")
PROFILES=[('glass_lowfilm',1.38,1.52),('glass_midfilm',1.65,1.45),('glass_highfilm',2.10,1.50),('gold_measured',1.50,'Au'),('silver_measured',1.45,'Ag'),('copper_measured',1.65,'Cu'),('metal_fixed',1.80,[.35,3.]),('highcontrast_glass',2.40,1.20)]
DMAX=1200.;MU_MIN=.05
def specgrid(step=2.):
    wl=np.arange(380.,780.+.5*step,step)
    def g(c,a,b):t=(wl-c)*np.where(wl<c,a,b);return np.exp(-.5*t*t)
    xyz=np.stack([.362*g(442,.0624,.0374)+1.056*g(599.8,.0264,.0323)-.065*g(501.1,.049,.0382),.821*g(568.8,.0213,.0247)+.286*g(530.9,.0613,.0322),1.217*g(437,.0845,.0278)+.681*g(459,.0385,.0725)])
    w=np.ones(len(wl));w[[0,-1]]=.5
    c=np.array([[3.2404542,-1.5371385,-.4985314],[-.969266,1.8760108,.041556],[.0556434,-.2040259,1.0572252]])@(xyz*w[None,:])
    c/=np.sum(c,axis=1,keepdims=True)
    return wl,c
WL,C=specgrid()
def material(p,wl):
    sub=p[2]
    if isinstance(sub,str):
        d=np.array(DATA[sub]);return np.interp(wl/1000,d[:,0],d[:,1])+1j*np.interp(wl/1000,d[:,0],d[:,2])
    if isinstance(sub,(list,tuple)):return np.ones(len(wl))*complex(*sub)
    return np.ones(len(wl))*complex(sub)
def interfaces(p,mu,wl=WL):
    mu=np.asarray(mu);n1=p[1];n2=material(p,wl)
    q=1-mu[...,None]**2;kz0=np.broadcast_to(mu[...,None],np.broadcast_shapes(mu[...,None].shape,n2.shape))
    kz1=np.sqrt(n1*n1-q);kz2=np.sqrt(n2*n2-q+0j)
    aS=(kz0-kz1)/(kz0+kz1);bS=(kz1-kz2)/(kz1+kz2)
    y0=kz0;y1=kz1/(n1*n1);y2=kz2/(n2*n2)
    aP=(y0-y1)/(y0+y1);bP=(y1-y2)/(y1+y2)
    a=np.stack([aS,aP],axis=-1);b=np.stack([bS,bP],axis=-1)
    return a,b,kz1[...,0]
def optical_tau(p,mu,d):return 2*np.sqrt(p[1]**2-1+np.asarray(mu)**2)*np.asarray(d)
def airy_tau(p,mu,tau,wl=WL,C0=C,spectral=False):
    a,b,kz=interfaces(p,mu,wl);x=np.exp(2j*np.pi*np.asarray(tau)[...,None]/wl)[...,None]
    r=(a+b*x)/(1+a*b*x);R=np.mean(np.abs(r)**2,axis=-1)
    return R if spectral else R@C0.T
def airy(p,mu,d,wl=WL,C0=C,spectral=False):return airy_tau(p,mu,optical_tau(p,mu,d),wl,C0,spectral)
def transfer_check(p,mu,d,wl=WL):
    # Independent characteristic-matrix admittance method, not the Airy Möbius expression.
    m=np.asarray(mu);q=1-m[...,None]**2;n1=p[1];n2=material(p,wl)
    k0=np.broadcast_to(m[...,None],np.broadcast_shapes(m[...,None].shape,n2.shape));k1=np.sqrt(n1*n1-q);k2=np.sqrt(n2*n2-q+0j)
    o=[]
    phase=2*np.pi*k1*np.asarray(d)[...,None]/wl
    co=np.cos(phase);si=-1j*np.sin(phase)
    for y0,y1,y2 in [(k0,k1,k2),(k0,k1/n1**2,k2/n2**2)]:
        yin=(si*y1+co*y2)/(co+si*y2/y1)
        rr=(y0-yin)/(y0+yin);o.append(np.abs(rr)**2)
    return .5*(o[0]+o[1])
def nofilm(p,mu,wl=WL,C0=C):
    m=np.asarray(mu);q=1-m[...,None]**2;n2=material(p,wl);k0=np.broadcast_to(m[...,None],np.broadcast_shapes(m[...,None].shape,n2.shape));k2=np.sqrt(n2*n2-q+0j)
    rS=(k0-k2)/(k0+k2);rP=(k0-k2/(n2*n2))/(k0+k2/(n2*n2))
    return .5*(np.abs(rS)**2+np.abs(rP)**2)
def harmonics(p,mu,tau,halfwidth,K,wl=WL,C0=C,return_spectral=False):
    a,b,kz=interfaces(p,mu,wl);q=a*b;rho=np.abs(q)
    coef=(1-a*a)*(1-np.abs(b)**2)/(1-rho*rho)
    F=1-coef
    z=-q*np.exp(2j*np.pi*np.asarray(tau)[...,None]/wl)[...,None]
    zpow=z.copy()
    for k in range(1,K+1):
        # numpy sinc(x)=sin(pi*x)/(pi*x); width is optical-path half-width.
        damp=np.sinc(2*k*np.asarray(halfwidth)[...,None]/wl)[...,None]
        F-=2*coef*np.real(zpow)*damp;zpow*=z
    R=np.mean(F,axis=-1)
    tail=np.mean(2*coef*rho**(K+1)/np.maximum(1-rho,1e-30),axis=-1)
    return (R,tail) if return_spectral else (R@C0.T,tail@np.abs(C0).T)
def DC(p,mu,wl=WL,C0=C):
    a,b,_=interfaces(p,mu,wl);q=a*b
    coef=(1-a*a)*(1-np.abs(b)**2)/(1-np.abs(q)**2)
    return np.mean(1-coef,axis=-1)@C0.T
def box_reference(p,mu,tau,halfwidth,n=64,wl=WL,C0=C,spectral=False):
    x,w=np.polynomial.legendre.leggauss(n);out=0.
    for t,a in zip(x,w):out=out+a*.5*airy_tau(p,mu,tau+t*halfwidth,wl,C0,spectral=spectral)
    return out
def fit_native(mu,target):
    h=(1-mu)**5;best=None
    # Generous same-microfacet isolated Fresnel control, independent per thickness RGB F0 and coat strength.
    for strength in np.linspace(0,1,101):
        fr=strength*(.04+.96*h);base=fr+(1-fr)*h;sc=(1-fr)*(1-h)
        f=np.clip(np.sum(sc[:,None]*(target-base[:,None]),axis=0)/max(1e-30,np.dot(sc,sc)),0,1)
        pred=base[:,None]+sc[:,None]*f[None,:]
        score=np.sum((pred-target)**2)
        if best is None or score<best[0]:best=(score,strength,f)
    return best[1:]
def native(mu,strength,f):
    h=(1-mu)**5;fr=strength*(.04+.96*h);return (fr+(1-fr)*h)[:,None]+((1-fr)*(1-h))[:,None]*np.asarray(f)[None,:]
def metric(pred,ref):
    e=pred-ref
    return dict(rel_L2=float(np.linalg.norm(e)/max(np.linalg.norm(ref),1e-30)),max_abs=float(np.max(np.abs(e))),MAE=float(np.mean(np.abs(e))),negative=int(np.sum(pred<0)),above_one=int(np.sum(pred>1)))
def base_suite():
    rng=np.random.default_rng(21);m=np.concatenate([np.linspace(.05,1,51),rng.uniform(.05,1,512)]);d=np.concatenate([np.linspace(0,1200,51),rng.uniform(0,1200,512)])
    rows=[];controls=[];harm=[];convergence=[]
    for pi,p in enumerate(PROFILES):
        S=airy(p,m,d,spectral=True);T=transfer_check(p,m,d)
        C0=airy(p,m,np.zeros_like(d),spectral=True);N=noFilm=nofilm(p,m)
        # Film matches surrounding air -> a=0, uniform unobservable phase; and zero film thickness recovers bare substrate.
        p_air=(p[0],1.,p[2]);AR=airy(p_air,m,d,spectral=True)
        controls.append(dict(profile=pi,TMM_max=float(np.max(np.abs(S-T))),zero_max=float(np.max(np.abs(C0-N))),matched_air=float(np.max(np.abs(AR-N))),min=float(np.min(S)),max=float(np.max(S))))
        # Before spectral color projection, physical energy interval; 1nm quadrature convergence on held-out.
        w1,c1=specgrid(1);ref=airy(p,m,d);fine=airy(p,m,d,w1,c1)
        convergence.append(dict(profile=pi,metric=metric(ref,fine)))
        # Pointwise angular fit for each chosen thickness, held out view angle.
        tr=np.array([.06,.18,.32,.48,.68,.84,1.]);te=np.array([.09,.25,.40,.57,.75,.94])
        D=np.array([0,57,117,183,281,389,511,673,887,1107,1191.])
        y=[];pred=[];bare=[];three=[]
        for dd in D:
            target=airy(p,tr,np.full_like(tr,dd));strength,f0=fit_native(tr,target)
            y.append(airy(p,te,np.full_like(te,dd)));pred.append(native(te,strength,f0));bare.append(nofilm(p,te)@C.T)
            rr=airy(p,te,np.full_like(te,dd),np.array([620.,540.,450.]),C,spectral=True);three.append(rr)
        rows.append(dict(profile=pi,native_fitted=metric(np.array(pred),np.array(y)),bare=metric(np.array(bare),np.array(y)),threeband=metric(np.array(three),np.array(y))))
        # Uniform thickness footprint sampled over valid interval; center alone is independent control.
        n=320;mu=rng.uniform(.05,1,n);d0=rng.uniform(80,1120,n);dw=rng.uniform(0,300,n);dw=np.minimum(dw,np.minimum(d0,1200-d0))
        tau=optical_tau(p,mu,d0);half=optical_tau(p,mu,dw)
        box=box_reference(p,mu,tau,half,64);check=box_reference(p,mu,tau,half,96)
        hh=[]
        for K in [1,2,3,4,6,8,12,16,32,64]:
            v,b=harmonics(p,mu,tau,half,K);e=np.abs(v-box);bound=np.max(b,axis=-1)
            hh.append(dict(K=K,metric=metric(v,box),max_bound=float(np.max(bound)),admit005=int(np.sum(bound<=.005)),admit01=int(np.sum(bound<=.01)),bound_violations=int(np.sum(np.any(e>b+1e-10,axis=-1)))))
        harm.append(dict(profile=pi,count=n,mean_only=metric(airy_tau(p,mu,tau),box),quadrature=metric(box,check),harmonic=hh))
    return dict(profiles=PROFILES,rows=rows,controls=controls,convergence=convergence,harmonics=harm)
if __name__=='__main__':print(json.dumps(base_suite(),separators=(',',':')))

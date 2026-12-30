import numpy as np,json
N=4096;PI=np.pi;DTH=2*PI/N
EDGES=np.linspace(-PI,PI,N+1);PHI=(EDGES[1:]+EDGES[:-1])/2
TAUS=[(.05,.05,.05),(.15,.45,1.2),(.6,1.2,2.5),(1.8,3.2,6.)]
ETAS=[1.45,1.55,1.65];SIGMAS=[.006,.02,.08,.25]
def dot(a,b):return np.sum(a*b,axis=-1)
def refr(d,n,n1,n2):
    ci=-dot(d,n);eta=n1/n2;k=1-eta*eta*(1-ci*ci);ct=np.sqrt(np.maximum(k,0));out=eta*d+(eta*ci-ct)[...,None]*n
    return out,ci,ct,(k>=0)&(ci>0)
def fres(ci,ct,n1,n2):
    rs=(n1*ci-n2*ct)/(n1*ci+n2*ct);rp=(n2*ci-n1*ct)/(n2*ci+n1*ct)
    return .5*(rs*rs+rp*rp)
def wrap(a):return (a+PI)%(2*PI)-PI
def ray_geo(mu,eta=1.55,M=2**18,ratio=1.):
    # Independent 3D ray tracing on circular or elliptical cross section.
    h=(np.arange(M)+.5)*2/M-1;s=np.sqrt(1-mu*mu)
    P=np.stack([-np.sqrt(1-h*h),ratio*h,np.zeros(M)],axis=-1)
    E=np.array([1,1/(ratio*ratio),0])
    n=P*E;n/=np.linalg.norm(n,axis=-1,keepdims=True)
    D=np.broadcast_to([s,0,mu],P.shape)
    R=D-2*dot(D,n)[...,None]*n
    Dt,ci,ct,ok=refr(D,n,1,eta);F=fres(ci,ct,1,eta)
    def hit(p,d):
        t=-2*dot(p*E,d)/dot(d*E,d);q=p+t[...,None]*d
        nn=q*E;nn/=np.linalg.norm(nn,axis=-1,keepdims=True)
        return t,q,nn
    t1,Q,n1=hit(P,Dt);Dtt,c1,ct1,v1=refr(Dt,-n1,eta,1)
    F1=fres(c1,ct1,eta,1);F1=np.where(v1,F1,1.)
    reflect=Dt-2*dot(Dt,n1)[...,None]*n1
    t2,X,n2=hit(Q,reflect);Dtrt,c2,ct2,v2=refr(reflect,-n2,eta,1);F2=fres(c2,ct2,eta,1)
    # TIR survives internal reflection but cannot leave after the second interface.
    ETT=np.where(ok&v1,(1-F)*(1-F1),0);ETRT=np.where(ok&v2,(1-F)*F1*(1-F2),0)
    idx=lambda d:np.clip(np.floor((wrap(np.arctan2(d[:,1],d[:,0])-PI)+PI)/DTH).astype(int),0,N-1)
    return dict(Ridx=idx(R),TRTidx=idx(Dtrt),TTidx=idx(Dtt),R=F,TT=ETT,TRT=ETRT,TTpath=t1/2,TRTpath=(t1+t2)/2,tir=float(np.mean(~v2)),axial=float(np.max(np.abs(Dtrt[v2,2]-mu))) if np.any(v2) else None)
def ray_hist(geo,tau):
    M=len(geo['R']);r=np.bincount(geo['Ridx'],weights=geo['R'],minlength=N)/(M*DTH)
    trt=np.stack([np.bincount(geo['TRTidx'],weights=geo['TRT']*np.exp(-t*geo['TRTpath']),minlength=N)/(M*DTH) for t in tau],axis=-1)
    tt=np.stack([np.bincount(geo['TTidx'],weights=geo['TT']*np.exp(-t*geo['TTpath']),minlength=N)/(M*DTH) for t in tau],axis=-1)
    return np.column_stack([trt,r]),tt
def eprime(mu,eta):
    s=np.sqrt(1-mu*mu);st=np.sqrt(1-(mu/eta)**2);return eta*st/s
def caustic(mu,eta):
    e=eprime(mu,eta)
    h=np.sqrt(np.maximum(0,(4-e*e)/3))
    gi=np.arcsin(h);gt=np.arcsin(h/e)
    return np.maximum(0,4*gt-2*gi)
def branches(mu,eta,p):
    e=eprime(mu,eta)
    if p==2 and e<2:
        g=np.arcsin(np.sqrt((4-e*e)/3));return [(-PI/2,-g),(-g,g),(g,PI/2)]
    return [(-PI/2,PI/2)]
def mapping(g,e,p):return 2*p*np.arcsin(np.sin(g)/e)-2*g
def energy_g(g,mu,eta,tau,p):
    e=eprime(mu,eta);s=np.sqrt(1-mu*mu);st=np.sqrt(1-(mu/eta)**2);h=np.sin(g);ci=s*np.cos(g);ct=st*np.sqrt(np.maximum(0,1-(h/e)**2))
    F=fres(ci,ct,1,eta);path=np.sqrt(np.maximum(0,1-(h/e)**2))/st
    if p==0:return F[...,None]
    return ((1-F)**2*F)[...,None]*np.exp(-(2*path)[...,None]*np.asarray(tau))
def invert(target,a,b,e,p):
    fa=mapping(a,e,p);fb=mapping(b,e,p);inc=fb>fa;t=np.clip(target,min(fa,fb),max(fa,fb));lo=np.full_like(t,a);hi=np.full_like(t,b)
    for _ in range(45):
        mid=(lo+hi)/2;v=mapping(mid,e,p);go=(v<t) if inc else (v>t)
        lo=np.where(go,mid,lo);hi=np.where(go,hi,mid)
    return (lo+hi)/2
def integrated(mu,eta,tau,p,quad=12):
    # Conservative mass per azimuth bin: exact monotone branch inverse, then energy integral in gamma.
    e=eprime(mu,eta);out=np.zeros((N,1 if p==0 else 3));x,w=np.polynomial.legendre.leggauss(quad)
    for a,b in branches(mu,eta,p):
        g=invert(EDGES,a,b,e,p);lo=np.minimum(g[:-1],g[1:]);hi=np.maximum(g[:-1],g[1:]);mid=(lo+hi)/2;hh=(hi-lo)/2
        for z,q in zip(x,w):
            gg=mid+hh*z;out+=energy_g(gg,mu,eta,tau,p)*(np.cos(gg)*hh*q/(2*DTH))[:,None]
    return out
def jacobian(mu,eta,tau,p):
    e=eprime(mu,eta);out=np.zeros((N,1 if p==0 else 3))
    for a,b in branches(mu,eta,p):
        fa=mapping(a,e,p);fb=mapping(b,e,p);valid=(PHI>min(fa,fb))&(PHI<max(fa,fb))
        g=invert(PHI,a,b,e,p);d=2*p*np.cos(g)/(e*np.sqrt(1-(np.sin(g)/e)**2))-2
        value=energy_g(g,mu,eta,tau,p)*(np.cos(g)/(2*np.maximum(np.abs(d),1e-300)))[:,None]
        out+=np.where(valid[:,None],value,0)
    return out
def exact(mu,eta,tau,quad=12):return np.column_stack([integrated(mu,eta,tau,2,quad),integrated(mu,eta,tau,0,quad)])
def pointjac(mu,eta,tau):return np.column_stack([jacobian(mu,eta,tau,2),jacobian(mu,eta,tau,0)])
def blur(y,sigma):
    f=np.fft.fftfreq(N,d=1/N);return np.fft.ifft(np.fft.fft(y,axis=0)*np.exp(-.5*f*f*sigma*sigma)[:,None],axis=0).real
def metric(a,b):
    d=a-b;ea=np.sum(a,axis=0)*DTH;eb=np.sum(b,axis=0)*DTH
    return dict(rel_L2=float(np.linalg.norm(d)/max(np.linalg.norm(b),1e-30)),max_abs=float(np.max(np.abs(d))),peak_rel=float(np.max(np.abs(d))/max(np.max(b),1e-30)),energy_rel=float(np.max(np.abs(ea-eb)/np.maximum(eb,1e-30))),MAE=float(np.mean(np.abs(d))))
def native_ggx(mu,rough,anis):
    # Source-style viewing card: N faces projected observer, T axial; evaluate actual anisotropic GGX D/V/Schlick shape.
    s=np.sqrt(1-mu*mu);nl=s*np.cos(PHI);ok=nl>0;nv=s
    Bv=0.;Tv=mu;Bl=s*np.sin(PHI);Tl=-mu
    hnorm=np.sqrt(np.maximum((nl+nv)**2+Bl*Bl,1e-30));nh=(nl+nv)/hnorm;bh=Bl/hnorm;th=0.
    lh=np.sqrt(np.maximum(0,(1-np.array(mu)**2+s*s*np.cos(PHI))/2))
    aa=rough*rough;asp=np.sqrt(1-.9*anis);ax=aa/asp;ay=aa*asp;z=(ay*th)**2+(ax*bh)**2+(ax*ay*nh)**2
    DD=(ax*ay)*((ax*ay)/np.maximum(z,1e-30))**2/PI
    nl0=np.maximum(nl,0)
    LV=nl0*np.sqrt((ax*Tv)**2+nv*nv);LL=nv*np.sqrt((ax*Tl)**2+(ay*Bl)**2+nl0*nl0)
    G=.5/np.maximum(LV+LL,1e-30);F=.04+.96*(1-lh)**5
    return np.where(ok,DD*G*F*nl0,0)
def best_native(mu,ref):
    best=None
    for r in np.linspace(.22,1.,12):
      for anis in [-.7,0.,.5,.85]:
        y=native_ggx(mu,r,anis);amp=np.maximum(0,y@ref/max(np.dot(y,y),1e-30))
        pred=y[:,None]*amp[None,:];score=np.linalg.norm(pred-ref)
        if best is None or score<best[0]:best=(score,pred,r,anis)
    return best[1]
def periodic_gauss(x,sigma):
    return np.exp(-x*x/(2*sigma*sigma))+np.exp(-(x+2*PI)**2/(2*sigma*sigma))+np.exp(-(x-2*PI)**2/(2*sigma*sigma))
def best_glints(mu,eta,sigma,ref):
    c=caustic(mu,eta);best=None
    for sg in sorted(set([sigma,2*sigma,4*sigma,8*sigma,.04,.08,.16,.32,.64])):
      g=periodic_gauss(PHI-c,sg)+periodic_gauss(PHI+c,sg)
      for bg in [.10,.25,.5,.9,1.4]:
        h=periodic_gauss(PHI,bg);gg=np.dot(g,g);hh=np.dot(h,h);gh=np.dot(g,h);gy=g@ref;hy=h@ref
        det=max(gg*hh-gh*gh,1e-30);a=(gy*hh-hy*gh)/det;b=(hy*gg-gy*gh)/det
        ok=(a>=0)&(b>=0);onlyg=(gy*gy/gg>hy*hy/hh);a=np.where(ok,a,np.where(onlyg,gy/gg,0));b=np.where(ok,b,np.where(onlyg,0,hy/hh))
        pred=g[:,None]*a+h[:,None]*b;score=np.linalg.norm(pred-ref)
        if best is None or score<best[0]:best=(score,pred)
    return best[1]
def suite():
    rows=[];convergence=[];energy=[]
    for eta in ETAS:
        crit=np.sqrt((4-eta*eta)/3)
        mus=[0.,.3,.55,max(0,crit-.025),crit-.001,crit+.001,min(.95,crit+.025),.85,.95]
        for mu in mus:
            geo=ray_geo(mu,eta)
            for jj,tau in enumerate(TAUS):
                rh,tt=ray_hist(geo,tau);a=exact(mu,eta,tau);j=pointjac(mu,eta,tau)
                energy.append(dict(eta=eta,mu=mu,tau=jj,energy_R=float(np.sum(rh[:,3])*DTH),energy_TRT=(np.sum(rh[:,:3],axis=0)*DTH).tolist(),energy_total=(np.sum(rh[:,:3]+rh[:,3,None]+tt,axis=0)*DTH).tolist(),tir=geo['tir']))
                for sig in SIGMAS:
                    rr=blur(rh,sig);ref=blur(a,sig);jac=blur(j,sig)
                    total=ref[:,:3]+ref[:,3,None]
                    rows.append(dict(eta=eta,mu=mu,tau=jj,sigma=sig,caustic=float(caustic(mu,eta)),independent=metric(ref,rr),jacobian=metric(jac,ref),jacobian_TRT=metric(jac[:,:3],ref[:,:3]),native=metric(best_native(mu,total),total),twin=metric(best_glints(mu,eta,sig,ref[:,:3]),ref[:,:3])))
    for eta in [1.45,1.55,1.65]:
      for mu in [0.,np.sqrt((4-eta*eta)/3)-.001,.95]:
        lo=ray_geo(mu,eta,M=2**18);hi=ray_geo(mu,eta,M=2**20)
        for jj in [0,1]:
            a,_=ray_hist(lo,TAUS[jj]);b,_=ray_hist(hi,TAUS[jj]);c=exact(mu,eta,TAUS[jj],24);d=exact(mu,eta,TAUS[jj],12)
            convergence.append(dict(eta=eta,mu=mu,tau=jj,ray=metric(blur(a,.006),blur(b,.006)),branch=metric(blur(c,.006),blur(d,.006))))
    return dict(rows=rows,energy=energy,convergence=convergence)
if __name__=='__main__':print(json.dumps(suite(),separators=(',',':')))

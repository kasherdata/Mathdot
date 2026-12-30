from probe import *
UMAX=48000.
def universal_tables(n):
    u=np.linspace(0,UMAX,n);phase=2*np.pi*u[:,None]/WL[None,:]
    K=np.cos(phase)@C.T
    J=(np.sin(phase)*WL[None,:]/(2*np.pi))@C.T
    K16=K.astype(np.float16);J16=(J/160).astype(np.float16)
    # Enclosure for piecewise-linear interpolation of the fixed discrete spectral function,
    # ideal interpolation weights, plus actual node quantization and tiny numerical margin.
    h=UMAX/(n-1);m2=np.abs(C)@(2*np.pi/WL)**2;m1=np.abs(C)@(2*np.pi/WL)
    qk=np.max(np.abs(K16.astype(float)-K),axis=0);qj=np.max(np.abs(J16.astype(float)*160-J),axis=0)
    ek=qk+h*h*m2/8+1e-10;ej=qj+h*h*m1/8+1e-8
    m4=np.abs(C)@(2*np.pi/WL)**4
    return K16,J16,ek,ej,m4
def interp1(tab,x,scale=1.):
    return np.stack([np.interp(x,np.linspace(0,UMAX,len(tab)),tab[:,j].astype(float)*scale) for j in range(3)],axis=-1)
def universal(p,mu,tau,half,K,tables):
    kt,jt,ek,ej,m4=tables
    a,b,_=interfaces(p,mu,np.array([550.]));a=a[:,0,:];b=b[:,0,:].real
    q=a*b;rho=np.abs(q);co=(1-a*a)*(1-b*b)/(1-q*q)
    res=np.mean(1-co,axis=-1)[:,None]*np.ones((len(mu),3));err=np.zeros_like(res)
    valid=np.ones(len(mu),bool)
    qp=(-q).copy()
    for k in range(1,K+1):
        u=k*tau;w=k*half;v=(u+w<=UMAX)&(u-w>=-1e-8);valid&=v
        # narrow Gauss-2 cos transform table. Wide: difference of integral lookup.
        vv=interp1(kt,u-w/np.sqrt(3))*.5+interp1(kt,u+w/np.sqrt(3))*.5
        eb=ek[None,:]+m4[None,:]*w[:,None]**4/270
        ww=(interp1(jt,u+w,160)-interp1(jt,u-w,160))/np.maximum(2*w[:,None],1e-30)
        ew=ej[None,:]/np.maximum(w[:,None],1e-30)
        usewide=np.max(ew,axis=-1)<np.max(eb,axis=-1)
        z=np.where(usewide[:,None],ww,vv);ez=np.where(usewide[:,None],ew,eb)
        D=-np.sum(co*qp,axis=-1);# two polarization weights .5*2
        res+=D[:,None]*z
        # coefficients combine exactly for real q and identical nondispersive phase.
        err+=np.abs(D)[:,None]*ez
        qp*=(-q)
    tail=np.sum(co*rho**(K+1)/np.maximum(1-rho,1e-30),axis=-1)[:,None]*np.sum(np.abs(C),axis=-1)[None,:]
    return res,err+tail,valid
def universal_suite():
    rng=np.random.default_rng(44);rows=[];table_info=[]
    # Known dielectric palettes plus held-out random nondispersive IOR pairs, no material-specific LUT.
    ps=[p for p in PROFILES if isinstance(p[2],(int,float))]+[('random'+str(i),float(rng.uniform(1.25,2.45)),float(rng.uniform(1.1,2.2))) for i in range(12)]
    tables={n:universal_tables(n) for n in [4097,8193,16385]}
    for n,(_,__,ek,ej,m4) in tables.items():table_info.append(dict(n=n,point_error_bound=ek.tolist(),integral_error_bound=ej.tolist(),M4=m4.tolist()))
    for i,p in enumerate(ps):
      mu=rng.uniform(.05,1,128);d=rng.uniform(100,1100,128);dw=np.minimum(rng.uniform(0,350,128),np.minimum(d,1200-d))
      t=optical_tau(p,mu,d);w=optical_tau(p,mu,dw);ref=box_reference(p,mu,t,w,128)
      for n,tables0 in tables.items():
        admitted=np.zeros(len(mu),bool);output=np.zeros_like(ref);err_bound=np.zeros(len(mu));degree=np.zeros(len(mu),int)
        for K in [1,2,4,8]:
          pred,b,v=universal(p,mu,t,w,K,tables0);B=np.max(b,axis=-1);use=(~admitted)&v&(B<=.005)
          output[use]=pred[use];err_bound[use]=B[use];degree[use]=K;admitted|=use
        e=np.max(np.abs(output-ref),axis=-1)
        rows.append(dict(profile=i,ior=[p[1],p[2]],n=n,count=len(mu),accepted=int(np.sum(admitted)),degree_hist=[int(np.sum(degree==K)) for K in [1,2,4,8]],max_error=float(np.max(e[admitted])) if np.any(admitted) else None,bound_violations=int(np.sum(admitted&(e>err_bound+1e-9)))))
    return dict(rows=rows,table_info=table_info)
if __name__=='__main__':print(json.dumps(universal_suite(),separators=(',',':')))

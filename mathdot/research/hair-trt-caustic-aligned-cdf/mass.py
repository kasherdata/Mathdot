from corrected import *
def mass_correction(shape,en,eta,sig,mm='critical',am='aligned',n=257,quad=8):
    mus=mu_grid(n,eta,mm);u=np.linspace(0,1,shape.shape[1]);a,w=np.polynomial.legendre.leggauss(quad)
    out=[];mass=[]
    for mu in mus:
        d=warp_inverse(u,mu,eta,sig,am);z=mu_coord(mu,eta,mm)*(shape.shape[0]-1);i=int(np.floor(z));j=min(i+1,shape.shape[0]-1);f=z-i
        yy=shape[i].astype(float)*(1-f)+shape[j].astype(float)*f
        lo=d[:-1];hi=d[1:];mid=(lo+hi)/2;half=(hi-lo)/2;integ=np.zeros(shape.shape[-1])
        for q,t in zip(a,w):
            u0=warp_forward(mid+half*q,mu,eta,sig,am);v=np.clip((u0-u[:-1])*(len(u)-1),0,1)
            y=yy[:-1]*(1-v[:,None])+yy[1:]*v[:,None]
            integ+=np.sum(y*(half*t)[:,None],axis=0)
        e=interp_cols(np.array([mu_coord(mu,eta,mm)]),np.linspace(0,1,len(en)),en)[0]
        out.append(e/np.maximum(integ,1e-30));mass.append(integ)
    return np.asarray(out,dtype=np.float32),np.asarray(mass)
def mass_suite():
    configs=[(1.55,0,.006),(1.55,1,.006),(1.55,3,.006),(1.55,1,.08),(1.45,1,.006),(1.65,0,.006)]
    cache={};rows=[];rng=np.random.default_rng(213)
    for eta,j,sig in configs:
      c=crit_mu(eta);mus=np.concatenate([rng.uniform(0,.95,15),np.clip(c+np.array([-.04,-.015,-.005,-.001,.001,.005,.015,.04]),0,.95)])
      for nm,nx in [(33,257),(65,513)]:
        de,_,en=build_table(eta,TAUS[j],sig,nm,nx,'critical','aligned',cache)
        sh=(de[:,:,:3]/np.maximum(en[:,None,:3],1e-35)).astype(np.float16);E=en[:,:3].astype(np.float32)
        un=[];corr=[];mass=[]
        for n in [129,257]:
          ec,m=mass_correction(sh,E,eta,sig,n=n);vals=[];plain=[]
          for mu in mus:
            key=(round(float(mu),14),eta,tuple(TAUS[j]))
            if key not in cache:cache[key]=exact(mu,eta,TAUS[j])
            ref=np.maximum(blur(cache[key],sig),0)[:,:3]
            p=norm_lookup(sh,E,PHI,mu,eta,sig,'critical','aligned');q=norm_lookup(sh,ec,PHI,mu,eta,sig,'critical','aligned')
            vals.append(metric(q,ref));plain.append(metric(p,ref))
          rows.append(dict(eta=eta,tau=j,sig=sig,size=[nm,nx],mass_nodes=n,uncorrected=mean_metric(plain),corrected=mean_metric(vals),mass_min=float(np.min(m)),mass_max=float(np.max(m))))
    return rows
if __name__=='__main__':print(json.dumps(mass_suite(),separators=(',',':')))

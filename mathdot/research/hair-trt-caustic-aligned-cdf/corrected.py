from lookup import *
def R_smooth(delta,mu,eta):
    q=wrap(delta);h=-np.sin(q/2);s=np.sqrt(1-mu*mu);st=np.sqrt(1-(mu/eta)**2);e=eprime(mu,eta)
    ci=s*np.maximum(0,np.cos(q/2));ct=st*np.sqrt(np.maximum(0,1-(h/e)**2))
    return fres(ci,ct,1,eta)*np.maximum(0,np.cos(q/2))/4
def R_gh(delta,mu,eta,sig,k):
    x,w=np.polynomial.hermite.hermgauss(k)
    return sum(a*R_smooth(delta+np.sqrt(2)*sig*t,mu,eta)/np.sqrt(PI) for t,a in zip(x,w))
def norm_lookup(tab,en,delta,mu,eta,sig,mm,am):
    z=mu_coord(np.broadcast_to(mu,np.shape(delta)),eta,mm);u=warp_forward(wrap(delta),mu,eta,sig,am)
    v=bilinear(tab,z,u);e=interp_cols(z,np.linspace(0,1,len(en)),en)
    return v*e
def mean_metric(rr):
    return dict(mean_L2=float(np.mean([x['rel_L2'] for x in rr])),max_L2=float(np.max([x['rel_L2'] for x in rr])),max_abs=float(np.max([x['max_abs'] for x in rr])),max_energy=float(np.max([x['energy_rel'] for x in rr])),mean_MAE=float(np.mean([x['MAE'] for x in rr])))
def corrected():
    configs=[(1.55,j,s) for j in [0,1,3] for s in [.006,.02,.08]]+[(1.45,1,s) for s in [.006,.02]]+[(1.65,0,s) for s in [.006,.02]]
    cache={};rows=[];rgroups=[];rng=np.random.default_rng(81)
    for eta,j,sig in configs:
        c=crit_mu(eta);mus=np.concatenate([rng.uniform(0,.95,10),np.clip(c+np.array([-.04,-.015,-.005,-.001,.001,.005,.015,.04]),0,.95)])
        y=[]
        for mu in mus:
            key=(round(float(mu),14),eta,tuple(TAUS[j]))
            if key not in cache:cache[key]=exact(mu,eta,TAUS[j])
            y.append(np.maximum(blur(cache[key],sig),0))
        for nm,nx in [(33,257),(65,513)]:
          for mm,am in [('uniform','chord'),('critical','aligned')]:
            de,cf,en=build_table(eta,TAUS[j],sig,nm,nx,mm,am,cache)
            shape=(de[:,:,:3]/np.maximum(en[:,None,:3],1e-35)).astype(np.float16)
            E=en[:,:3].astype(np.float32)
            vals=[];raws=[]
            for mu,ref in zip(mus,y):
                a=norm_lookup(shape,E,PHI,mu,eta,sig,mm,am);vals.append(metric(a,ref[:,:3]))
                raws.append(metric(lookup_density(de.astype(np.float16),PHI,mu,eta,sig,mm,am)[:,:3],ref[:,:3]))
            rows.append(dict(eta=eta,tau=j,sig=sig,size=[nm,nx],mu_mode=mm,az_mode=am,n=len(vals),normalized=mean_metric(vals),raw=mean_metric(raws),max_shape=float(np.max(shape))))
        # Separate R angle table with fixed small memory; compare exact source-side smooth formula and GH blur.
        for nm,nx in [(17,129),(33,257)]:
          de,_,_=build_table(eta,TAUS[j],sig,nm,nx,'uniform','angle',cache);tab=de[:,:,3:].astype(np.float16)
          q={m:[] for m in ['angle','smooth','GH3','GH5','GH9']}
          for mu,ref in zip(mus,y):
            q['angle'].append(metric(lookup_density(tab,PHI,mu,eta,sig,'uniform','angle'),ref[:,3:]))
            q['smooth'].append(metric(R_smooth(PHI,mu,eta)[:,None],ref[:,3:]))
            for k in [3,5,9]:q['GH'+str(k)].append(metric(R_gh(PHI,mu,eta,sig,k)[:,None],ref[:,3:]))
          rgroups.append(dict(eta=eta,tau=j,sig=sig,size=[nm,nx],n=len(mus),methods={m:mean_metric(v) for m,v in q.items()}))
    return dict(normalized=rows,separate_R=rgroups)
if __name__=='__main__':print(json.dumps(corrected(),separators=(',',':')))

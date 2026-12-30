from probe import *
def crit_mu(eta):return np.sqrt((4-eta*eta)/3)
def mu_grid(n,eta,mode):
    u=np.linspace(0,1,n)
    if mode=='uniform':return .95*u
    if mode=='slope':
        t=.95/np.sqrt(1-.95**2)*u;return t/np.sqrt(1+t*t)
    c=crit_mu(eta);return np.where(u<=.5,c*(1-(1-2*u)**2),c+(.95-c)*(2*u-1)**2)
def mu_coord(mu,eta,mode):
    if mode=='uniform':return mu/.95
    if mode=='slope':return mu/np.sqrt(1-mu*mu)/(.95/np.sqrt(1-.95**2))
    c=crit_mu(eta);return np.where(mu<=c,.5*(1-np.sqrt(np.maximum(0,(c-mu)/c))),.5+.5*np.sqrt(np.maximum(0,(mu-c)/(.95-c))))
def caustic_chord(mu,eta):
    e=eprime(mu,eta);h=np.sqrt(np.maximum(0,(4-e*e)/3));st=h/e;ct=np.sqrt(np.maximum(0,1-st*st));ci=np.sqrt(np.maximum(0,1-h*h))
    return np.maximum(0,2*st*ct*ci-(1-2*st*st)*h)
def warp_info(mu,eta,sig):
    c=caustic_chord(mu,eta);s=np.maximum(1e-6,.5*sig*np.sqrt(np.maximum(0,1-c*c)));u0=.35*c/(c+s)
    return c,s,u0
def warp_forward(delta,mu,eta,sig,mode):
    x=np.sqrt(np.maximum(0,(1-np.cos(np.abs(delta)))*.5))
    if mode=='angle':return np.abs(delta)/PI
    if mode=='chord':return x
    c,s,u0=warp_info(mu,eta,sig)
    l=np.maximum(0,c-x);r=np.maximum(0,x-c);lm=c/(c+s);rm=(1-c)/(1-c+s)
    left=u0*(1-(l/(l+s))/np.maximum(lm,1e-30));right=u0+(1-u0)*(r/(r+s))/rm
    return np.where((x<=c)&(c>1e-12),left,right)
def warp_inverse(u,mu,eta,sig,mode):
    if mode=='angle':return PI*u
    if mode=='chord':return 2*np.arcsin(u)
    c,s,u0=warp_info(mu,eta,sig);lm=c/(c+s);rm=(1-c)/(1-c+s)
    rl=lm*(1-u/max(u0,1e-30));rr=rm*(u-u0)/(1-u0)
    x=np.where((u<=u0)&(c>1e-12),c-s*rl/np.maximum(1e-12,1-rl),c+s*rr/np.maximum(1e-12,1-rr))
    return 2*np.arcsin(np.clip(x,0,1))
def cdf_ref(y):
    # Discrete bin masses on half domain, no density singularity.
    return np.concatenate([np.zeros((1,4)),np.cumsum(np.maximum(y[N//2:],0)*DTH,axis=0)],axis=0)
def interp_cols(query,grid,val):
    return np.stack([np.interp(query,grid,val[:,i]) for i in range(val.shape[1])],axis=-1)
def build_table(eta,tau,sig,nm,nx,mm,am,cache):
    mus=mu_grid(nm,eta,mm);u=np.linspace(0,1,nx);den=[];cdf=[];energy=[]
    for mu in mus:
        key=(round(float(mu),14),eta,tuple(tau))
        if key not in cache:cache[key]=exact(mu,eta,tau)
        y=np.maximum(blur(cache[key],sig),0);d=warp_inverse(u,mu,eta,sig,am)
        den.append(interp_cols(d,PHI,y));co=cdf_ref(y);e=co[-1]
        cdf.append(interp_cols(d,np.linspace(0,PI,N//2+1),co)/np.maximum(e,1e-30));energy.append(e)
    return np.asarray(den),np.asarray(cdf),np.asarray(energy)
def bilinear(tab,z,u):
    a=np.clip(z,0,1)*(tab.shape[0]-1);b=np.clip(u,0,1)*(tab.shape[1]-1)
    i=np.minimum(np.floor(a).astype(int),tab.shape[0]-1);j=np.minimum(i+1,tab.shape[0]-1);f=a-i
    k=np.minimum(np.floor(b).astype(int),tab.shape[1]-1);l=np.minimum(k+1,tab.shape[1]-1);t=b-k
    return (tab[i,k].astype(float)*(1-t[...,None])+tab[i,l].astype(float)*t[...,None])*(1-f[...,None])+(tab[j,k].astype(float)*(1-t[...,None])+tab[j,l].astype(float)*t[...,None])*f[...,None]
def lookup_density(tab,delta,mu,eta,sig,mm,am):
    z=mu_coord(np.broadcast_to(mu,np.shape(delta)),eta,mm);u=warp_forward(wrap(delta),mu,eta,sig,am)
    return bilinear(tab,z,u)
def lookup_cdf(tab,energy,delta,mu,eta,sig,mm,am):
    z=mu_coord(np.broadcast_to(mu,np.shape(delta)),eta,mm);q=wrap(delta);cy=np.floor((delta+PI)/(2*PI))
    u=warp_forward(q,mu,eta,sig,am);c=bilinear(tab,z,u)
    e=interp_cols(z,np.linspace(0,1,len(energy)),energy)
    return e*(1+np.sign(q)[...,None]*c+2*cy[...,None])
def uniform_ref(y,width):
    co=cdf_ref(y);e=co[-1];grid=np.linspace(0,PI,N//2+1)
    def F(d):
        q=wrap(d);cy=np.floor((d+PI)/(2*PI));return e[None,:]+np.sign(q[:,None])*interp_cols(np.abs(q),grid,co)+2*cy[:,None]*e[None,:]
    return (F(PHI+width)-F(PHI-width))/(2*width)
def suite_lut():
    configs=[(1.55,j,s) for j in [0,1,3] for s in [.006,.02,.08]]+[(1.45,1,s) for s in [.006,.02]]+[(1.65,0,s) for s in [.006,.02]]
    cache={};rows=[];rng=np.random.default_rng(81)
    for eta,j,sig in configs:
        c=crit_mu(eta);mus=np.concatenate([rng.uniform(0,.95,10),np.clip(c+np.array([-.04,-.015,-.005,-.001,.001,.005,.015,.04]),0,.95)])
        for nm,nx in [(17,129),(33,257),(65,513)]:
          for mm,am in [('uniform','chord'),('critical','chord'),('uniform','aligned'),('critical','aligned')]:
            de,cf,en=build_table(eta,TAUS[j],sig,nm,nx,mm,am,cache);de=de.astype(np.float16);cf16=cf.astype(np.float16);cf32=cf.astype(np.float32);en=en.astype(np.float32)
            for mu in mus:
                key=(round(float(mu),14),eta,tuple(TAUS[j]))
                if key not in cache:cache[key]=exact(mu,eta,TAUS[j])
                y=np.maximum(blur(cache[key],sig),0)
                a=lookup_density(de,PHI,mu,eta,sig,mm,am)
                row=dict(eta=eta,tau=j,sigma=sig,size=[nm,nx],mu_mode=mm,az_mode=am,mu=mu,caustic=float(caustic(mu,eta)),TRT=metric(a[:,:3],y[:,:3]),R=metric(a[:,3:],y[:,3:]))
                # Finite-footprint method for representative width (other controls separate).
                for w in [.01,.05,.2]:
                    ref=uniform_ref(y,w);q=lookup_cdf(cf16,en,PHI+w,mu,eta,sig,mm,am);r=lookup_cdf(cf16,en,PHI-w,mu,eta,sig,mm,am);v=(q-r)/(2*w)
                    q2=lookup_cdf(cf32,en,PHI+w,mu,eta,sig,mm,am);r2=lookup_cdf(cf32,en,PHI-w,mu,eta,sig,mm,am);v2=(q2-r2)/(2*w)
                    row['cdf'+str(w)]=dict(TRT=metric(v[:,:3],ref[:,:3]),R=metric(v[:,3:],ref[:,3:]),negative=int(np.sum(v<-1e-12)),float32_TRT=metric(v2[:,:3],ref[:,:3]),mean_only=metric(a[:,:3],ref[:,:3]))
                rows.append(row)
    return rows

def summarize(rows):
    groups={}
    for r in rows:
        k=(r['eta'],r['tau'],r['sigma'],*r['size'],r['mu_mode'],r['az_mode']);groups.setdefault(k,[]).append(r)
    def sum_metric(seq):
        return dict(mean_L2=float(np.mean([v['rel_L2'] for v in seq])),max_L2=float(np.max([v['rel_L2'] for v in seq])),max_abs=float(np.max([v['max_abs'] for v in seq])),max_energy=float(np.max([v['energy_rel'] for v in seq])),mean_MAE=float(np.mean([v['MAE'] for v in seq])))
    out=[]
    for k,rr in groups.items():
        r=dict(key=list(k),n=len(rr),TRT=sum_metric([v['TRT'] for v in rr]),R=sum_metric([v['R'] for v in rr]))
        for w in [.01,.05,.2]:
            q=[v['cdf'+str(w)] for v in rr];r['cdf'+str(w)]=dict(TRT=sum_metric([v['TRT'] for v in q]),R=sum_metric([v['R'] for v in q]),float32_TRT=sum_metric([v['float32_TRT'] for v in q]),mean_only=sum_metric([v['mean_only'] for v in q]),negative=sum(v['negative'] for v in q))
        out.append(r)
    return dict(group_columns=['eta','tau','sigma','axial_nodes','azimuth_nodes','mu_mode','az_mode'],groups=out,count=len(rows))

if __name__=='__main__':
    import sys
    rows=suite_lut()
    print(json.dumps(rows if len(sys.argv)>1 and sys.argv[1]=='raw' else summarize(rows),separators=(',',':')))

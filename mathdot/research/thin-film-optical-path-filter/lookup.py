from probe import *
def mu_nodes(n):u=np.linspace(0,1,n);return MU_MIN+(1-MU_MIN)*u*u
def mu_coord(mu):return np.sqrt(np.maximum(0,(mu-MU_MIN)/(1-MU_MIN)))
def bilinear(tab,mu,x):
    a=np.clip(mu_coord(mu),0,1)*(tab.shape[0]-1);b=np.clip(x,0,1)*(tab.shape[1]-1)
    i=np.minimum(np.floor(a).astype(int),tab.shape[0]-1);j=np.minimum(i+1,tab.shape[0]-1);f=a-i
    k=np.minimum(np.floor(b).astype(int),tab.shape[1]-1);l=np.minimum(k+1,tab.shape[1]-1);t=b-k
    return (tab[i,k].astype(float)*(1-t[...,None])+tab[i,l].astype(float)*t[...,None])*(1-f[...,None])+(tab[j,k].astype(float)*(1-t[...,None])+tab[j,l].astype(float)*t[...,None])*f[...,None]
def table_point(p,na,nx,mode):
    mu=mu_nodes(na);x=np.linspace(0,1,nx)
    out=[]
    for m in mu:
        if mode=='optical':out.append(airy_tau(p,np.full_like(x,m),x*(2*p[1]*DMAX)))
        else:out.append(airy(p,np.full_like(x,m),x*DMAX))
    return np.array(out)
def point_lookup(p,tab,mu,d,mode):
    x=optical_tau(p,mu,d)/(2*p[1]*DMAX) if mode=='optical' else d/DMAX
    return bilinear(tab,mu,x)
def point_suite():
    rng=np.random.default_rng(83);rows=[]
    for pi,p in enumerate(PROFILES):
        mu=MU_MIN+(1-MU_MIN)*rng.random(1000)**1.5;d=rng.uniform(0,DMAX,1000);ref=airy(p,mu,d)
        for na,nx in [(9,129),(17,129),(17,257),(33,257),(33,513)]:
          for mode in ['thickness','optical']:
            t=table_point(p,na,nx,mode).astype(np.float16);v=point_lookup(p,t,mu,d,mode)
            rows.append(dict(profile=pi,size=[na,nx],mode=mode,metric=metric(v,ref)))
    return rows
def dense_tables(p,na=33,ndense=4097):
    x=np.linspace(0,1,ndense);mu=mu_nodes(na);dm=2*p[1]*DMAX
    raw=[];absint=[];resint=[];dc=[]
    for m in mu:
        y=airy_tau(p,np.full_like(x,m),x*dm);z=DC(p,np.array([m]))[0]
        raw.append(y);dc.append(z)
        absint.append(np.concatenate([np.zeros((1,3)),np.cumsum((y[1:]+y[:-1])*.5/(ndense-1),axis=0)],axis=0))
        r=y-z;resint.append(np.concatenate([np.zeros((1,3)),np.cumsum((r[1:]+r[:-1])*.5/(ndense-1),axis=0)],axis=0))
    return np.array(raw),np.array(absint),np.array(resint),np.array(dc)
def dc_interp(tab,mu):
    x=mu_coord(mu)*(len(tab)-1);i=np.floor(x).astype(int);j=np.minimum(i+1,len(tab)-1);a=x-i
    return tab[i].astype(float)*(1-a[:,None])+tab[j].astype(float)*a[:,None]
def lookup_average(p,tab,mu,tau,half,mode,dc=None):
    dm=2*p[1]*DMAX;a=(tau-half)/dm;b=(tau+half)/dm
    v=(bilinear(tab,mu,b)-bilinear(tab,mu,a))/np.maximum((b-a)[:,None],1e-20)
    return v+(dc_interp(dc,mu) if mode=='residual' else 0.)
def quad_table(p,raw,mu,tau,half,n):
    x,w=np.polynomial.legendre.leggauss(n);dm=2*p[1]*DMAX
    return sum(a*.5*bilinear(raw,mu,(tau+t*half)/dm) for t,a in zip(x,w))
def filter_suite():
    rng=np.random.default_rng(91);rows=[];bounds=[];conv=[]
    widths=np.array([.1,1.,3.,8.,16.,30.,60.,120.,250.,400.])
    for pi,p in enumerate(PROFILES):
        # Uniform box support within authored thickness range; no wrapping or extrapolation.
        d0=rng.uniform(30,1170,320);half_d=np.repeat(widths,32);half_d=np.minimum(half_d,np.minimum(d0,1200-d0))
        mu=MU_MIN+(1-MU_MIN)*rng.random(320)**1.3;tau=optical_tau(p,mu,d0);half=optical_tau(p,mu,half_d)
        ref=box_reference(p,mu,tau,half,64)
        rawd,ad,gd,dc=dense_tables(p,33,4097)
        for na,nx in [(17,257),(33,257),(33,513)]:
            step=32//(na-1);stride=4096//(nx-1)
            raw0=rawd[::step,::stride];a0=ad[::step,::stride];g0=gd[::step,::stride];dc0=dc[::step]
            raw=raw0.astype(np.float16);aa=a0.astype(np.float16);gg=g0.astype(np.float16);dd=dc0.astype(np.float16)
            point=bilinear(raw,mu,tau/(2*p[1]*DMAX));q2=quad_table(p,raw,mu,tau,half,2);q4=quad_table(p,raw,mu,tau,half,4)
            va=lookup_average(p,aa,mu,tau,half,'abs');vg=lookup_average(p,gg,mu,tau,half,'residual',dd)
            va0=lookup_average(p,a0,mu,tau,half,'abs');vg0=lookup_average(p,g0,mu,tau,half,'residual',dc0)
            qa=float(np.max(np.abs(aa.astype(float)-a0)));qg=float(np.max(np.abs(gg.astype(float)-g0)));qd=float(np.max(np.abs(dd.astype(float)-dc0)))
            width=2*half/(2*p[1]*DMAX);ba=2*qa/width;bg=2*qg/width+qd
            bounds.append(dict(profile=pi,size=[na,nx],quant_abs=qa,quant_residual=qg,quant_dc=qd,abs_violations=int(np.sum(np.any(np.abs(va-va0)>ba[:,None]+1e-10,axis=-1))),res_violations=int(np.sum(np.any(np.abs(vg-vg0)>bg[:,None]+1e-10,axis=-1)))))
            for windex in range(len(widths)):
                sl=slice(windex*32,(windex+1)*32);s=ref[sl]
                methods=dict(mean=point[sl],q2=q2[sl],q4=q4[sl],abs=va[sl],residual=vg[sl],abs_exacttex=va0[sl],res_exacttex=vg0[sl])
                for threshold in [10,25,50,100,180]:
                    methods['hybrid'+str(threshold)]=np.where((half[sl]<threshold)[:,None],q2[sl],vg[sl])
                rows.append(dict(profile=pi,size=[na,nx],half_d_target=widths[windex],min_optical_half=float(np.min(half[sl])),max_optical_half=float(np.max(half[sl])),methods={k:metric(v,s) for k,v in methods.items()}))
        # Integration-grid convergence; compare 4097 cumulative construction to coarsened 2049 (same exact samples).
        x=np.linspace(0,1,2049);y=rawd[:,::2];z=(y-dc[:,None,:]);g2=np.concatenate([np.zeros((len(y),1,3)),np.cumsum((z[:,1:]+z[:,:-1])*.5/2048,axis=1)],axis=1)
        conv.append(dict(profile=pi,max_normalized_residual_integral_diff=float(np.max(np.abs(g2-gd[:,::2])))))
    return dict(rows=rows,quantization=bounds,integral_convergence=conv)
def distribution_control():
    rng=np.random.default_rng(19);rows=[]
    for pi,p in enumerate(PROFILES):
        mu=rng.uniform(.08,1,200);d=rng.uniform(300,900,200);a=rng.uniform(20,240,200);t=optical_tau(p,mu,d);b=optical_tau(p,mu,a)
        box=box_reference(p,mu,t,b,64)
        # Two atomic film patches have same mean and variance as uniform box [-b,b], different higher moments.
        z=.5*(airy_tau(p,mu,t-b/np.sqrt(3))+airy_tau(p,mu,t+b/np.sqrt(3)))
        rows.append(dict(profile=pi,metric=metric(box,z)))
    return rows
if __name__=='__main__':print(json.dumps(dict(point=point_suite(),filter=filter_suite(),distribution=distribution_control()),separators=(',',':')))

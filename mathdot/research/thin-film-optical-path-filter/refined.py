from probe import *
def refined_harmonics():
    rng=np.random.default_rng(21);rng.uniform(.05,1,512);rng.uniform(0,1200,512)
    rows=[]
    for pi,p in enumerate(PROFILES):
        n=320;mu=rng.uniform(.05,1,n);d0=rng.uniform(80,1120,n);dw=np.minimum(rng.uniform(0,300,n),np.minimum(d0,1200-d0))
        tau=optical_tau(p,mu,d0);half=optical_tau(p,mu,dw)
        a=box_reference(p,mu,tau,half,160);b=box_reference(p,mu,tau,half,320);unc=np.abs(a-b)
        hh=[]
        for K in [1,2,3,4,6,8,12,16,32,64]:
            v,tail=harmonics(p,mu,tau,half,K);e=np.abs(v-b);ad=np.max(tail,axis=-1)<=.005
            hh.append(dict(K=K,admitted=int(np.sum(ad)),admitted_max_error=float(np.max(e[ad])) if np.any(ad) else None,all_max_error=float(np.max(e)),raw_violations=int(np.sum(np.any(e>tail+1e-10,axis=-1))),uncertainty_violations=int(np.sum(np.any(e>tail+4*unc+1e-9,axis=-1)))))
        rows.append(dict(profile=pi,quad_convergence=float(np.max(unc)),harmonics=hh))
    return rows
def effective_index():
    rng=np.random.default_rng(34);rows=[]
    for i,p in enumerate(PROFILES):
        mu=rng.uniform(.05,1,500);d=rng.uniform(0,1200,500);r=airy(p,mu,d)
        f0=np.clip(nofilm(p,np.array([1.]))[0]@C.T,0,.9999);eta=(1+np.sqrt(f0))/(1-np.sqrt(f0))
        col=[]
        for k,e in enumerate(eta):
            v=airy((p[0],p[1],float(e)),mu,d);col.append(v[:,k])
        q=np.stack(col,axis=-1)
        if isinstance(p[2],str):
            n=material(p,np.array([550.]))[0];sur=airy((p[0],p[1],[n.real,n.imag]),mu,d)
            constant=metric(sur,r)
        else:constant=None
        rows.append(dict(profile=i,eta_rgb=eta.tolist(),effective_dielectric=metric(q,r),constant_550=constant))
    return rows
if __name__=='__main__':print(json.dumps(dict(refined=refined_harmonics(),effective=effective_index()),separators=(',',':')))

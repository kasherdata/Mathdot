from lookup import *
def solve_angles(p,thicks,n=12,phase=None,phase_g=None):
    ae,ad,s,e=optical(p)
    if phase_g is not None:s=s/(1-phase_g)
    EA=transport(ae,s,n,phase);DA=transport(ad,s,n,phase);u,w,_,_=ordinates(n);f=u*w
    cache={};out=[]
    for d in np.atleast_1d(thicks):
        k=min(e,d/2);mid=max(0,d-2*k)
        if k not in cache:cache[k]=slab(EA,k,n)
        A=cache[k];B=slab(DA,mid,n)
        tl=combine(combine(A,B),A)[1]
        out.append((f[None,None,:]@tl)[:,0,:]/f[None,:])
    return u,np.array(out) # thickness × wavelength × incident direction
def direction_sample(nodes,values,cosines):
    # Discrete-ordinate directional interpolation, not a continuous exact cone solution.
    out=np.empty((values.shape[0],len(cosines),values.shape[1]))
    for t in range(values.shape[0]):
      for w in range(values.shape[1]):out[t,:,w]=np.interp(cosines,nodes,values[t,w])
    return out
def interp2(tab,thicks,cosines):
    x=np.sqrt(thicks/TMAX)*(tab.shape[0]-1);y=(cosines-.08)/(.98-.08)*(tab.shape[1]-1)
    lo=np.floor(x).astype(int);hi=np.minimum(lo+1,tab.shape[0]-1);a=x-lo
    ji=np.floor(y).astype(int);jj=np.minimum(ji+1,tab.shape[1]-1);b=y-ji
    return (tab[lo[:,None],ji[None,:]].astype(float)*(1-b[None,:,None])+tab[lo[:,None],jj[None,:]].astype(float)*b[None,:,None])*(1-a[:,None,None])+(tab[hi[:,None],ji[None,:]].astype(float)*(1-b[None,:,None])+tab[hi[:,None],jj[None,:]].astype(float)*b[None,:,None])*a[:,None,None]
def angular_suite():
    rows=[];angles=np.array([.097,.19,.35,.57,.76,.93,.977])
    for i in [0,2,3,5]:
        p=PROFILES[i];u,ref=solve_angles(p,TEST,24);r=rgb(direction_sample(u,ref,angles))
        u0,val=solve_angles(p,TEST,12);lo=rgb(direction_sample(u0,val,angles))
        diffuse=rgb(solve_profile(p,TEST,12)[0]);d=np.broadcast_to(diffuse[:,None,:],r.shape)
        # Strong thickness-path approximation, calibrated scalar exponent to training angle samples.
        refang=np.array([.10,.25,.45,.65,.85,.97]);u1,trainref=solve_angles(p,TRAIN,12);tr=rgb(direction_sample(u1,trainref,refang))
        thick=np.linspace(0,TMAX,97);rgbgrid=rgb(solve_profile(p,thick,8)[0])
        def eff(t,ang,k):
            q=t[:,None]/ang[None,:]**k
            # Outside authored thickness range refuses; comparison clamps only for a generous finite approximation.
            return np.stack([np.interp(np.minimum(TMAX,q),thick,rgbgrid[:,c]) for c in range(3)],axis=-1)
        opt=minimize_scalar(lambda k:np.mean((eff(TRAIN,refang,k)-tr)**2),bounds=(-.5,1.5),method='bounded').x
        for n,m in [(16,8),(32,16),(64,24)]:
            ts=TMAX*np.linspace(0,1,n)**2;angs=np.linspace(.08,.98,m);nodes,values=solve_angles(p,ts,12)
            tab=rgb(direction_sample(nodes,values,angs)).astype(np.float16)
            pred=interp2(tab,TEST,angles)
            rows.append(dict(profile=i,size=[n,m],directional_n12=metric(lo,r),diffuse=metric(d,r),effective_fit=metric(eff(TEST,angles,opt),r),effective_exponent=opt,table=metric(pred,r)))
    return dict(rows=rows,angles=angles.tolist())
def hg_phase(n,g):
    _,_,mu,w=ordinates(n);p=np.sqrt(1-mu*mu)
    c=np.cos((np.arange(256)+.5)*2*np.pi/256)
    cost=mu[:,None,None]*mu[None,:,None]+p[:,None,None]*p[None,:,None]*c[None,None,:]
    P=np.mean((1-g*g)/(1+g*g-2*g*cost)**1.5,axis=-1)
    initial=float(np.max(np.abs(P@w/2-1)))
    # Symmetric scaling preserves reciprocity and conserves quadrature-scattered flux; report original deviation.
    x=np.ones(len(mu))
    for _ in range(50):x/=np.sqrt(np.maximum(x*(P@(w*x)/2),1e-30))
    Q=P*x[:,None]*x[None,:]
    return Q,initial,float(np.max(np.abs(Q@w/2-1)))
def anis_controls():
    rows=[]
    for g in [.6,.8]:
        n=24;phase,dev,final=hg_phase(n,g)
        for i in [0,3,5]:
            p=PROFILES[i];ts=np.array([.17,.55,1.2,4.])
            exact,R=solve_profile(p,ts,n,phase,g);reduced,_=solve_profile(p,ts,n)
            rows.append(dict(g=g,profile=i,phase_norm_before=dev,phase_norm_after=final,energy_max=float(np.max(exact+R)),spectral=metric(reduced,exact),rgb=metric(rgb(reduced),rgb(exact))))
    return rows
if __name__=='__main__':print(json.dumps(dict(angular=angular_suite(),anis=anis_controls()),separators=(',',':')))

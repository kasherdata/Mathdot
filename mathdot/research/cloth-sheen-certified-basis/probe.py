import numpy as np,json,math
PI=np.pi
MS=np.array([.5,.61,.73,.89,1.,1.14,1.38,1.62,1.91,2.,2.27,2.51,2.87,3.,3.18,3.47,3.76,4.,4.24,4.53,4.89,5.,5.21,5.61,5.88,6.,6.15,6.46,6.83,7.,7.29,7.64,7.93,8.])
def ndf(m,x):return (m+1)/PI*x**m
def bounds(m):
    if m<1:return .5,1.
    return int(np.floor(m)),min(8,int(np.floor(m))+1)
def mixweight(m,kind='ls'):
    a,b=bounds(m)
    if a==b:return a,b,0.
    if kind=='linear':w=(m-a)/(b-a)
    elif kind=='moment':
        mean=lambda k:(k+1)/(k+2)
        w=(mean(m)-mean(a))/(mean(b)-mean(a))
    else:
        inn=lambda x,y:(x+1)*(y+1)/(x+y+1)
        w=(inn(m,b)-inn(m,a)-inn(a,b)+inn(a,a))/(inn(b,b)-2*inn(a,b)+inn(a,a))
    return a,b,float(np.clip(w,0,1))
def poly_ndf(m,x,kind='ls'):
    a,b,w=mixweight(m,kind)
    # For integer a>=1, b=a+1: compute x^a*(A+B*x) via fixed multiply ladder.
    return (1-w)*ndf(a,x)+w*ndf(b,x)
def sample(n,seed):
    r=np.random.default_rng(seed);q=r.random((n,4))
    # Deliberately mix uniform and near-grazing angles; not an actual pixel distribution.
    mu_v=np.where(np.arange(n)%2,q[:,0],q[:,0]**3);mu_l=np.where(np.arange(n)%3,q[:,1],q[:,1]**3)
    mu_v=np.maximum(mu_v,1e-5);mu_l=np.maximum(mu_l,1e-5)
    av=q[:,2]*2*PI;al=q[:,3]*2*PI
    V=np.stack([np.sqrt(1-mu_v**2)*np.cos(av),np.sqrt(1-mu_v**2)*np.sin(av),mu_v],axis=-1)
    L=np.stack([np.sqrt(1-mu_l**2)*np.cos(al),np.sqrt(1-mu_l**2)*np.sin(al),mu_l],axis=-1)
    return geom(V,L)
def geom(V,L):
    H=V+L;H=H/np.maximum(np.linalg.norm(H,axis=-1,keepdims=True),1e-30)
    nv=V[:,2];nl=L[:,2];nh=np.clip(H[:,2],0,1);lh=np.clip(np.sum(L*H,axis=-1),0,1)
    x=np.maximum(0,1-nh*nh);vis=nl/(4*(nv+nl-nv*nl))
    return V,L,H,nv,nl,nh,lh,x,vis
def sheen(m,g,kind='exact'):
    x,vis=g[-2:]
    return (ndf(m,x) if kind=='exact' else poly_ndf(m,x,kind))*vis
def ggx(g,r,anis):
    V,L,H,nv,nl,nh,lh,x,vis=g;a=r*r
    if anis==0:
        dd=(a/(1-nh*nh+(nh*a)**2))**2/PI
        vv=.5/(2*nl*nv*(1-a)+(nl+nv)*a)
    else:
        asp=np.sqrt(1-anis*.9);ax=a/asp;ay=a*asp;aa=ax*ay
        z=(ay*H[:,0])**2+(ax*H[:,1])**2+(aa*nh)**2
        dd=aa*(aa/z)**2/PI
        lv=nl*np.sqrt((ax*V[:,0])**2+(ay*V[:,1])**2+nv*nv)
        ll=nv*np.sqrt((ax*L[:,0])**2+(ay*L[:,1])**2+nl*nl)
        vv=.5/(lv+ll)
    F=.04+.96*(1-lh)**5
    return dd*vv*F*nl
def rim(g,p):return (1-g[3])**p
def fit_baselines(g,Y):
    # Independent roughness/anisotropy and rim exponent give the original approximation extra freedom.
    grid=[(r,a) for r in np.linspace(.3,1,15) for a in [0.,.4,.8,-.6]]
    exps=np.array([0,.25,.5,1.,1.5,2.,3.,4.,6.,8.,12.,16.])
    G=np.stack([ggx(g,r,a) for (r,a) in grid],axis=-1);R=np.stack([rim(g,p) for p in exps],axis=-1)
    gg=np.sum(G*G,axis=0)[:,None,None];rr=np.sum(R*R,axis=0)[None,:,None];gr=(G.T@R)[:,:,None]
    gy=(G.T@Y)[:,None,:];ry=(R.T@Y)[None,:,:]
    det=gg*rr-gr*gr;wg=(gy*rr-ry*gr)/np.maximum(det,1e-30);wr=(ry*gg-gy*gr)/np.maximum(det,1e-30)
    both=(wg>=0)&(wr>=0)
    g1=gy/gg;r1=ry/rr
    betterG=gy*gy/gg>ry*ry/rr
    wg=np.where(both,wg,np.where(betterG,g1,0));wr=np.where(both,wr,np.where(betterG,0,r1))
    improvement=2*(wg*gy+wr*ry)-(wg*wg*gg+wr*wr*rr+2*wg*wr*gr)
    fit=[]
    for j in range(Y.shape[1]):
        i,k=np.unravel_index(np.argmax(improvement[:,:,j]),improvement[:,:,j].shape)
        fit.append(dict(rough=float(grid[i][0]),anis=grid[i][1],rim=float(exps[k]),ggx_amp=float(wg[i,k,j]),rim_amp=float(wr[i,k,j])))
    return fit
def err(a,b):
    d=a-b
    return dict(rel_L2=float(np.linalg.norm(d)/np.linalg.norm(b)),peak_rel=float(np.max(np.abs(d))/np.max(b)),MAE=float(np.mean(np.abs(d))),min=float(np.min(a)))
def angular():
    train=sample(25000,17);test=sample(50000,29);yt=np.stack([sheen(m,train) for m in MS],axis=-1);fit=fit_baselines(train,yt)
    rows=[]
    for m,f in zip(MS,fit):
        ref=sheen(m,test)
        baseline=f['ggx_amp']*ggx(test,f['rough'],f['anis'])+f['rim_amp']*rim(test,f['rim'])
        row=dict(m=m,fit=f,baseline=err(baseline,ref))
        for kind in ['linear','moment','ls']:row[kind]=err(sheen(m,test,kind),ref)
        rows.append(row)
    return rows
# Offline azimuth integration for integer exponents. Averages exactly over azimuth in real arithmetic.
def avg_integer(m,v,l):
    A=(v+l)/2
    # B/sqrt(B^2-C^2) = (1+v*l)/(v+l); stable scaled Legendre recurrence.
    # Q_k = A^k P_{k-1}(Z), Z=(1+v*l)/(v+l).
    # Q1=A; Q2=A^2 Z; thereafter Q_{k+1}=[(2k-1)*AZ*Q_k-(k-1)*A^2*Q_{k-1}]/k.
    total=np.ones_like(A);AZ=(1+v*l)/2
    Qprev=np.ones_like(A);Q=A.copy()
    for k in range(1,m+1):
        total+=(-1)**k*math.comb(m,k)*Q
        if k==1:Qnext=A*AZ
        else:Qnext=((2*k-1)*AZ*Q-(k-1)*A*A*Qprev)/k
        Qprev,Q=Q,Qnext
    return np.maximum(total,0)
def E_integer(m,mu,n=256):
    a,w=np.polynomial.legendre.leggauss(n);l=(a+1)/2;w=w/2
    v=np.atleast_1d(mu)[:,None];l=l[None,:]
    av=avg_integer(m,v,l)
    return (m+1)/2*np.sum(w*l/(v+l-v*l)*av,axis=-1)
def E_numeric(m,mu,n=160,az=384):
    a,w=np.polynomial.legendre.leggauss(n);l=(a+1)/2;w=w/2
    c=np.cos((np.arange(az)+.5)*2*PI/az)
    v=np.atleast_1d(mu)[:,None,None];l=l[None,:,None];c=c[None,None,:]
    x=1-(v+l)**2/np.maximum(2*(1+v*l+np.sqrt(1-v*v)*np.sqrt(1-l*l)*c),1e-30)
    return (m+1)/2*np.sum(w[None,:]*(l[...,0]/(v[...,0]+l[...,0]-v[...,0]*l[...,0]))*np.mean(np.maximum(x,0)**m,axis=-1),axis=-1)
def energy_profiles():
    # Held-out points include near-grazing; no exact zero singular exposure.
    train=np.linspace(1e-5,1,257)
    test=np.unique(np.concatenate((np.linspace(1e-5,1,213),np.geomspace(1e-5,.05,53),np.random.default_rng(4).uniform(1e-5,1,64))))
    rows=[]
    for m in [.5,1,2,3,4,5,6,7,8]:
        F=(lambda x:E_numeric(m,x,96,256)) if m==.5 else (lambda x:E_integer(int(m),x))
        y=F(train);target=F(test)
        # Compare separate 2D quadrature at sparse held-out directions.
        check=np.array([1e-5,.001,.01,.08,.19,.42,.7,.95,1.])
        cross=E_numeric(m,check,192,768);cerr=float(np.max(np.abs(F(check)-cross)))
        fit=[]
        for warp in ['linear','sqrt']:
          for degree in [2,3,4,5,6]:
            xx=train if warp=='linear' else np.sqrt(train);tt=test if warp=='linear' else np.sqrt(test)
            coef=np.polynomial.polynomial.polyfit(xx,y,degree);est=np.polynomial.polynomial.polyval(tt,coef)
            # Record error; a sampled margin cannot certify the continuum, see report.
            fit.append(dict(warp=warp,degree=degree,coeff=coef.tolist(),max_abs=float(np.max(np.abs(est-target))),max_under=float(np.max(target-est))))
        rows.append(dict(m=m,E_max=float(np.max(target)),E_at_normal=float(target[-1]),E_at_graze=float(target[0]),cross_abs=cerr,fit=fit))
    return rows
if __name__=='__main__': print(json.dumps(dict(angular=angular(),energy=energy_profiles()),separators=(',',':')))

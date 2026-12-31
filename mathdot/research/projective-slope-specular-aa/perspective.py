"""True screen-triangle perspective interpolation and actual view/light controls.
Independent high-order screen quadrature, analytic chart identity and perspective guard.
"""
from witness import *
from numpy.polynomial.legendre import leggauss
rng=np.random.default_rng(671)
def qpoints(n):
    q,w=leggauss(n);q=q*.5;w=w*.5
    x,y=np.meshgrid(q,q)
    return np.column_stack((x.ravel(),y.ravel(),np.ones(n*n))),np.outer(w,w).ravel()
def spherical(poly,alpha):
    # Independent projected spherical polygon formula (public Loubet/Lambert).
    p=poly/alpha
    p=unit(np.column_stack((p,np.ones(4))))
    val=0.
    for k in range(4):
        a,b=p[k],p[(k+1)%4]
        cr=np.cross(a,b);sn=np.linalg.norm(cr);co=np.dot(a,b)
        val+=cr[2]*(np.arctan2(sn,co)/sn if sn>1e-22 else 1.)
    return val/(2*np.pi)
def one(kind,k):
    f=float(rng.choice([250,500,1000,2200,4500]))
    off=np.array([rng.uniform(-.25,.25)*f,rng.uniform(-.25,.25)*f])
    if kind=="grazing":off[0]=2.0*f
    V0=unit(np.array([-off[0]/f,-off[1]/f,1.]))
    L=unit(np.array([rng.uniform(-.3,.3),rng.uniform(-.3,.3),1.]))
    if kind=="grazing":L=unit(np.array([.98,.04,.08]))
    H0=unit(L+V0)
    T=unit(np.cross([0.,1.,0.],H0));B=np.cross(H0,T)
    # True projected screen triangle; per-vertex depth differs, vertex normals unit.
    xy=np.array([[-3.2,-3.1],[5.2,-3.0],[-3.1,5.4]])
    if kind=="boundary":xy=np.array([[-.4,-.4],[2.,-.4],[-.4,2.]])
    z=rng.uniform(2.0,6.0,3)
    inv=np.linalg.inv(np.column_stack((xy,np.ones(3))))
    if kind=="point":
        zcenter=1/((np.array([0.,0.,1.])@inv)@(1/z))
        center_world=np.array([off[0]/f*zcenter,off[1]/f*zcenter,-zcenter])
        Lp=center_world+np.array([.02,.01,.08])
        L=unit(Lp-center_world);H0=unit(L+V0)
        T=unit(np.cross([0.,1.,0.],H0));B=np.cross(H0,T)
    if kind=="high_curvature":A=rng.uniform(.7,1.4)
    else:A=rng.uniform(.07,.24)
    tilt=rng.uniform(-.05,.05,2)
    nvert=unit(H0+((xy[:,0]*A+tilt[0])[:,None])*T+((xy[:,1]*A*.86+tilt[1])[:,None])*B)
    if kind=="normal_map":
        # Actual per-ray sinusoidal shading normal variation, not recoverable from vertex normals.
        pass
    Ncoeff=inv@(nvert/z[:,None]);wcoeff=inv@(1/z)
    alpha=float(rng.choice([.003,.006,.012,.03,.06]))
    F0=np.array([.77,.43,.17])
    # Screen barycentrics solve true perspective normal; compare affine numerator cancellation.
    points,weights=qpoints(128);pts64,w64=qpoints(64)
    def direct(p,w,actual=True):
        bary=p@inv
        visible=np.min(bary,axis=1)>=0
        num=p@Ncoeff;den=p@wcoeff
        qn=(bary@(nvert/z[:,None]))/(bary@(1/z))[:,None]
        cancel=np.max(np.abs(unit(qn)-unit(num)))
        if kind=="normal_map":qn+=.08*np.sin(17*p[:,0]+9*p[:,1])[:,None]*T
        pos=(p[:,:2]+off)/f
        V=unit(np.column_stack((-pos,np.ones(len(pos))))) if actual else np.broadcast_to(V0,(len(p),3))
        Ls=np.broadcast_to(L,V.shape)
        if kind=="point":
            zz=1/den
            pos3=np.column_stack((pos*zz[:,None],-zz))
            Ls=unit(Lp-pos3)
            if not actual:Ls=np.broadcast_to(L,V.shape)
        val=brdf(qn,alpha,F0,Ls,V)
        val=np.where(visible[:,None],val,0)
        return np.sum(w[:,None]*val,axis=0),float(cancel)
    ref,cancel=direct(points,weights)
    ref64,_=direct(pts64,w64)
    frozen,_=direct(points,weights,False)
    corners=np.array([[-.5,-.5,1],[.5,-.5,1],[.5,.5,1],[-.5,.5,1]])
    n=corners@Ncoeff;n0=Ncoeff[2];d=n@H0
    poly=np.column_stack((n@T/d,n@B/d))
    determinant=float(np.dot(Ncoeff[2],np.cross(Ncoeff[0],Ncoeff[1])))
    if determinant<0:poly=poly[::-1]
    determinant=abs(determinant)
    m,terms=mass(poly,alpha);ms=spherical(poly,alpha)
    Dmin=d.min();Dmax=d.max();normhi=np.linalg.norm(n,axis=1).max()
    normlo=max(Dmin,np.linalg.norm(n0)-np.max(np.linalg.norm(n-n0,axis=1)))
    # Exact ideal convex-quadratic norm range on square: interior stationary
    # point if admissible, plus minimizer along each edge.
    A=Ncoeff[:2].T
    c0=Ncoeff[2]
    norm_candidates=[np.linalg.norm(v) for v in n]
    q=-np.linalg.lstsq(A,c0,rcond=None)[0]
    if np.max(abs(q))<=.5:norm_candidates.append(np.linalg.norm(c0+A@q))
    for k in (0,1):
        for e in (-.5,.5):
            u=1-k;d0=c0+A[:,k]*e
            vv=np.clip(-np.dot(d0,A[:,u])/np.dot(A[:,u],A[:,u]),-.5,.5)
            norm_candidates.append(np.linalg.norm(d0+A[:,u]*vv))
    norm_exact_lo=float(min(norm_candidates))
    # V(q)=normalize([-screen_x/f,-screen_y/f,1]); derivative ≤1 for
    # unnormalized z=1 segments => |V-V0|≤sqrt(.5)/f. H=normalize(L+V)
    # derivative norm ≤1/min |L+V|. Angle bound from chord distance.
    dv=math.sqrt(.5)/f
    dh=dv/max(np.linalg.norm(L+V0)-dv,1e-9)
    ang=2*math.asin(min(1,dh/2))
    # Exact log derivative of isotropic GGX D wrt theta ≤2(1-alpha²)/alpha.
    dlog=2*(1-alpha*alpha)*ang/alpha
    dlo=math.exp(-dlog);dhi=math.exp(dlog)
    # Raw n · L and n · V0 affine, norm range positive. V actual expands interval.
    NLlo=max(0.,float((n@L).min()/normhi));NLhi=min(1.,float((n@L).max()/normlo))
    NVlo=max(0.,float((n@V0).min()/normhi)-dv);NVhi=min(1.,float((n@V0).max()/normlo)+dv)
    Glo=.5/max((1-alpha)*2*NLhi*NVhi+alpha*(NLhi+NVhi),1e-30)
    Ghi=.5/max((1-alpha)*2*NLlo*NVlo+alpha*(NLlo+NVlo),1e-30)
    Wlo=normlo**4/max(Dmax,1e-30)*NLlo*Glo
    Whi=normhi**4/max(Dmin,1e-30)*NLhi*Ghi
    # Fresnel change bound for directional L with actual H variation.
    F=F0+(1-F0)*(1-np.clip(np.dot(L,H0),0,1))**5
    df=5*(1-F0)*dh
    Flo=np.maximum(0,F-df);Fhi=np.minimum(1,F+df)
    # Integral interval includes angular D change, masking and Fresnel variation.
    lo=.045*m/max(determinant,1e-30)*Wlo*dlo*Flo
    hi=.045*m/max(determinant,1e-30)*Whi*dhi*Fhi
    # Tighter correlated Hammon product, with raw L and V projections.
    # NdotL * G = .5 * ||n|| / [2(1-alpha)*v + alpha*(1+v/l)*||n||].
    # W = .5*||n||^5 / (d * [same denominator]).
    lmin=float((n@L).min());lmax=float((n@L).max())
    vmin=float((n@V0).min()-normhi*dv);vmax=float((n@V0).max()+normhi*dv)
    if min(lmin,vmin,Dmin,norm_exact_lo)>0:
        denlo=2*(1-alpha)*vmin+alpha*(1+vmin/lmax)*norm_exact_lo
        denhi=2*(1-alpha)*vmax+alpha*(1+vmax/lmin)*normhi
        wlo2=.5*norm_exact_lo**5/(Dmax*denhi)
        whi2=.5*normhi**5/(Dmin*denlo)
        lo2=.045*m/max(determinant,1e-30)*wlo2*dlo*Flo
        hi2=.045*m/max(determinant,1e-30)*whi2*dhi*Fhi
    else:
        lo2=np.zeros(3);hi2=np.full(3,1e100)
    # Candidate actual center slow factor (no full-ray fit).
    nz=unit(n0);nl=np.dot(nz,L);nv=np.dot(nz,V0)
    G=.5/max((1-alpha)*2*nl*nv+alpha*(nl+nv),1e-30)
    Wrep=np.linalg.norm(n0)**4/max(np.dot(n0,H0),1e-30)*nl*G
    est=.045*m/max(determinant,1e-30)*Wrep*F
    valid=(kind in ("regular","high_curvature","grazing") and np.min(corners@inv)>0 and Dmin>0 and determinant>1e-10 and NLlo>.55 and NVlo>.55 and dlog<.20 and m>1e-7*terms and m>=0 and m<=1.000001 and np.max((hi-lo)/np.maximum(est,1e-12))<.60)
    valid2=(kind in ("regular","high_curvature","grazing") and np.min(corners@inv)>0 and Dmin>0 and determinant>1e-10 and NLlo>.55 and NVlo>.55 and dlog<.20 and m>1e-7*terms and m>=0 and m<=1.000001 and np.max((hi2-lo2)/np.maximum(est,1e-12))<.60)
    return {"valid_tight":bool(valid2),"interval_violation_tight":bool(np.any(ref<lo2-1e-5)|np.any(ref>hi2+1e-5)),"kind":kind,"focal_px":f,"alpha":alpha,"valid":bool(valid),"dlog_bound":dlog,"cancel":cancel,"mass_diff":abs(float(m-ms)),
            "actual_rms":float(np.sqrt(np.mean((tone(est)-tone(ref))**2))),"frozen_rms":float(np.sqrt(np.mean((tone(est)-tone(frozen))**2))),
            "independent_convergence":float(np.sqrt(np.mean((tone(ref)-tone(ref64))**2))),"interval_violation":bool(np.any(ref<lo-1e-5)|np.any(ref>hi+1e-5)),
            "estimate":est.tolist(),"reference":ref.tolist(),"lo":lo.tolist(),"hi":hi.tolist()}
if __name__=="__main__":
    rows=[]
    for kind,N in [("regular",96),("high_curvature",32),("grazing",32),("boundary",16),("normal_map",16),("point",16)]:
        for k in range(N):rows.append(one(kind,k))
    print(json.dumps(rows),flush=True)

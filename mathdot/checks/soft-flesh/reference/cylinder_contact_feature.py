"""Conservative feature-uniqueness diagnostic for a finite cylinder SDF.
Float64 ordinary-range geometry, not exact predicates. For numerical KKT,
never assume an arbitrary branch normal is classical at an axis/rim/tie.
"""
import numpy as np

def cylinder_feature(p,c,a,r,h,eps=2e-5):
    p=np.asarray(p,dtype=float);c=np.asarray(c,dtype=float);a=np.asarray(a,dtype=float)
    if not np.isfinite(np.r_[p,c,a,r,h,eps]).all() or r<=0 or h<=0 or eps<=0 or abs(np.linalg.norm(a)-1)>1e-10:return 'unresolved',None
    v=p-c;t=float(v@a);z=v-t*a;rho=float(np.linalg.norm(z));dr=rho-r;dh=abs(t)-h
    if dr>eps and dh>eps:
        # Outside rim, away from the kink. Unique closest rim point and continuous gradient.
        L=np.hypot(dr,dh)
        if rho<=eps or abs(t)<=eps:return 'unresolved',None
        return 'outside_rim', (dr*z/rho+dh*np.sign(t)*a)/L
    # Separation from both branch competition and the rim itself.
    if dr>dh+eps and dh<-eps and rho>eps:
        return 'side',z/rho
    if dh>dr+eps and dr<-eps and abs(t)>eps:
        return 'cap',np.sign(t)*a
    return 'unresolved',None

if __name__=='__main__':
    from slanted_support_witness import cylinder,a,r,hs,hc
    rng=np.random.default_rng(4017);c=np.array([.2,-.7,.3]);h=hc;counts={};maxerr=0
    for _ in range(5000):
        p=c+rng.uniform(-1.8,1.8,3)
        f,g=cylinder_feature(p,c,a,r,h);counts[f]=counts.get(f,0)+1
        if g is None:continue
        exact=cylinder(p[None],c,a)[1][0]
        assert np.max(abs(exact-g))<1e-12,(f,g,exact)
        delta=1e-7;numeric=np.array([(cylinder((p+delta*e)[None],c,a)[0][0]-cylinder((p-delta*e)[None],c,a)[0][0])/(2*delta) for e in np.eye(3)])
        maxerr=max(maxerr,float(np.max(np.abs(numeric-g))))
    assert maxerr<1e-7
    c=np.zeros(3);a=np.array([0.,0.,1.])
    # Smooth side/cap exactly on geometry must not be rejected merely because gap=0.
    assert cylinder_feature([r,0,0],c,a,r,h)[0]=='side'
    assert cylinder_feature([0,0,h],c,a,r,h)[0]=='cap'
    for p in ([r,0,h],[0,0,0],[0,0,.1],[r-.01,0,h-.01]):
        assert cylinder_feature(p,c,a,r,h)[0]=='unresolved',p
    print({'random_cases':5000,'classification':counts,'max_central_difference_error':maxerr,'explicit_controls':6})

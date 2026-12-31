"""Independent reverse ray check for the virtual two-plane primary branch."""
import numpy as np, json
rng=np.random.default_rng(72741)
def unit(v):
    return v/np.linalg.norm(v)
def ref(d,n,eta):
    # Independent tangent projection Snell, no source formula replicated.
    tangent=d-n*np.dot(d,n)
    tang=eta*tangent
    z=1-np.dot(tang,tang)
    if z<0: return None
    return tang-n*np.sqrt(z)
max_pos=0;max_angle=0;good=0;rejected=0;side=0
for i in range(6000):
    s=rng.uniform(-.7,.7)
    N=unit(np.array([-s,1.,0.]))
    D=unit(np.array([rng.uniform(-.5,.5),-1.,rng.uniform(-.25,.25)]))
    lam=rng.uniform(400,700);n=1.55+.025*(550/lam)**2
    d=ref(D,np.array([0.,1.,0.]),1/n)
    e=ref(d,N,n)
    if e is None or e[1]>=0:
        rejected+=1;continue
    p=np.array([rng.uniform(-.02,.02),2.8,rng.uniform(-.325,.325)])
    # General plane intersection via plane normal and explicit point.
    exit0=np.array([0.,2.782,0.])
    qe=p+d*np.dot(N,exit0-p)/np.dot(N,d)
    if abs(qe[0])>.02 or abs(qe[2])>.325:
        side+=1;continue
    qr=qe-e*(qe[1]/e[1])
    # Reverse ray from receiver, independently hit exit then enter dielectric.
    r=-e;back=qr+r*np.dot(-N,exit0-qr)/np.dot(-N,r)
    dback=ref(r,-N,1/n)
    pback=back+dback*((2.8-back[1])/dback[1])
    Dback=ref(dback,np.array([0.,-1.,0.]),n)
    max_pos=max(max_pos,float(np.linalg.norm(pback-p)));max_angle=max(max_angle,float(np.linalg.norm(Dback+D)));good+=1
assert max_pos<1e-11 and max_angle<1e-11
print(json.dumps(dict(good=good,TIR_or_up=rejected,side_refused=side,max_position=max_pos,max_direction=max_angle),indent=2))

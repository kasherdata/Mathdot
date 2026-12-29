"""Independent algebraic exporter guard, no engine source or automatic asset rewrite."""
import numpy as np,itertools
from scipy.spatial.transform import Rotation,Slerp
rng=np.random.default_rng(0x9d14b2)
def canonical_fixed(rest_scale,scale_keys,rest_q,rotation_keys,interpolation):
    s=np.asarray(rest_scale,float);S=np.asarray(scale_keys,float);q0=np.asarray(rest_q,float);Q=np.asarray(rotation_keys,float)
    if interpolation!='LINEAR' or s.shape!=(3,) or S.ndim!=2 or S.shape[1]!=3 or q0.shape!=(4,) or Q.ndim!=2 or Q.shape[1]!=4:return None
    if not np.isfinite(np.r_[s,S.ravel(),q0,Q.ravel()]).all():return None
    if np.any(abs(s)<=1e-8) or np.any(abs(S)<=1e-8) or not np.all(np.sign(S)==np.sign(s)):return None
    if abs(np.linalg.norm(q0)-1)>1e-8 or np.any(abs(np.linalg.norm(Q,axis=1)-1)>1e-8):return None
    sign=np.sign(s);sigma=np.prod(sign);D=np.diag(sign/sigma)
    if np.linalg.det(D)!=1:return None
    Rd=Rotation.from_matrix(D)
    return sigma*abs(s),sigma*abs(S),(Rotation.from_quat(q0)*Rd).as_quat(),(Rotation.from_quat(Q)*Rd).as_quat()
maxerr=0.;cases=0
for signs in itertools.product([1.,-1.],repeat=3):
 for k in range(128):
    s=np.array(signs)*(0.2+2*rng.random(3));S=np.array(signs)*(0.2+2*rng.random((4,3)))
    q0=Rotation.random(random_state=rng).as_quat();Q=Rotation.random(4,random_state=rng).as_quat()
    a=canonical_fixed(s,S,q0,Q,'LINEAR');assert a is not None
    sp,SP,qp,QP=a
    assert np.max(abs(Rotation.from_quat(q0).as_matrix()@np.diag(s)-Rotation.from_quat(qp).as_matrix()@np.diag(sp)))<1e-12
    t=np.array([0,.21,.68,1.]);u=np.linspace(0,1,101)
    R=Slerp(t,Rotation.from_quat(Q))(u).as_matrix();RP=Slerp(t,Rotation.from_quat(QP))(u).as_matrix()
    X=np.array([np.interp(u,t,S[:,i]) for i in range(3)]).T;XP=np.array([np.interp(u,t,SP[:,i]) for i in range(3)]).T
    err=np.max(abs(R*X[:,None,:]-RP*XP[:,None,:]));maxerr=max(maxerr,err);assert err<1e-11
    cases+=1
s=np.array([-1.,.8,1.2]);S=np.tile(s,(3,1));q=np.array([0,0,0,1.]);Q=np.tile(q,(3,1))
assert canonical_fixed(s,S,q,Q,'LINEAR') is not None
X=S.copy();X[1,0]*=-1;assert canonical_fixed(s,X,q,Q,'LINEAR') is None
X=S.copy();X[1,0]=0;assert canonical_fixed(s,X,q,Q,'LINEAR') is None
X=S.copy();X[1,0]=np.nan;assert canonical_fixed(s,X,q,Q,'LINEAR') is None
assert canonical_fixed(s,S,q,Q,'CUBICSPLINE') is None
assert canonical_fixed(s,S,q,Q*2,'LINEAR') is None
print('fixed-sign all8 patterns cases',cases,'dense samples',cases*101,'max basis discrepancy',maxerr,'negative sign-change/zero/nonfinite/cubic/nonunit controls5 refused')

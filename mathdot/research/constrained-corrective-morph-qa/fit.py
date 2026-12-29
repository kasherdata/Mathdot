import numpy as np,json
from scipy.spatial.transform import Rotation
from scipy.optimize import minimize
from pathlib import Path
rng=np.random.default_rng(0x73c491ae)
RADIUS=.045
def rot(axis,deg):
    a=np.asarray(axis,dtype=float);a/=np.linalg.norm(a);return Rotation.from_rotvec(a*np.deg2rad(deg)).as_matrix()
def exact(A,r,R=RADIUS):
    U,s,Vt=np.linalg.svd(A,full_matrices=False);c=U.T@r
    z=np.divide(c,s,out=np.zeros_like(c),where=s>1e-13)
    if np.linalg.norm(z)<=R:return Vt.T@z,0.,s
    lo=0.;hi=max(1.,np.linalg.norm(s*c)/R)
    for _ in range(80):
        m=(lo+hi)/2;z=s*c/(s*s+m)
        if np.linalg.norm(z)>R:lo=m
        else:hi=m
    return Vt.T@(s*c/(s*s+hi)),hi,s
def radial(x):
    return x*min(1,RADIUS/max(np.linalg.norm(x),1e-30))
def ridge_grid(A,r):
    U,s,Vt=np.linalg.svd(A,full_matrices=False);c=U.T@r
    opts=[radial(np.linalg.pinv(A,rcond=1e-12)@r)]
    for lam in np.geomspace(1e-10,1e3,60):
        opts.append(radial(Vt.T@(s*c/(s*s+lam))))
    return min(opts,key=lambda z:np.linalg.norm(A@z-r))
def guard(B,r,x):
    # Individual training pose SSE cannot exceed zero-corrective baseline along this line.
    d=B@x;u=np.einsum('ij,ij->i',d,r);v=np.einsum('ij,ij->i',d,d)
    bound=np.divide(2*u,v,out=np.full_like(v,np.inf),where=v>1e-26)
    a=max(0,min(1,float(np.min(bound))))
    # inward safety margin only for active bound, no active-fit retuning.
    if a<1:a*=1-1e-12
    return a*x,a
def allpose(B,r,warm):
    # Convex QCQP in unit-ball coordinates. SLSQP generates candidate; verify and bound using Lagrange dual.
    D=B*RADIUS;M=D.reshape(-1,3);rr=r.reshape(-1);scale0=max(1e-12,rr@rr)
    scale1=np.maximum(np.sum(r*r,axis=1),1e-12)
    def fun(z):return np.sum((M@z-rr)**2)/scale0
    def jac(z):return 2*M.T@(M@z-rr)/scale0
    def con(z):
        v=D@z-r
        return np.r_[1-z@z,(np.sum(r*r,axis=1)-np.sum(v*v,axis=1))/scale1]
    def cj(z):
        return np.vstack([-2*z,-2*np.einsum('pji,pj->pi',D,D@z-r)/scale1[:,None]])
    sol=minimize(fun,warm/RADIUS,jac=jac,constraints=[{'type':'ineq','fun':con,'jac':cj}],method='SLSQP',options={'ftol':1e-11,'maxiter':200})
    # Return feasible candidate along its line, using radius and individual training guard.
    cand,_=guard(B,r,radial(sol.x*RADIUS));z=cand/RADIUS
    if np.any(con(z)<-1e-9) or fun(z)>fun(warm/RADIUS)+1e-12:return warm,False,np.inf
    mu=np.asarray(getattr(sol,'multipliers',[]))
    if mu.shape!=(len(B)+1,) or not np.isfinite(mu).all():return warm,False,np.inf
    # Any nonnegative multipliers provide a dual lower bound by minimizing L(z).
    mu=np.maximum(mu,0);H=M.T@M/scale0+mu[0]*np.eye(3);h=M.T@rr/scale0;cc=rr@rr/scale0-mu[0]
    for i,v in enumerate(mu[1:]):
        H+=v*D[i].T@D[i]/scale1[i];h+=v*D[i].T@r[i]/scale1[i]
    eig=np.linalg.eigvalsh(H)
    if eig[0]<1e-13:return warm,False,np.inf # no positive-definite numerical bound
    low=cc-h@np.linalg.solve(H,h);gap=fun(z)-low
    # Empirical binary64 dual check, not a directed-rounding theorem.
    if gap < -1e-8 or gap>2e-6:return warm,False,gap
    return cand,True,gap
def randdir():
    a=rng.normal(size=3);return a/np.linalg.norm(a)
def codes(w):
    q=np.floor(w*65535).astype(int);k=65535-q.sum()
    for i in np.argsort(-(w*65535-q))[:k]:q[i]+=1
    assert q.sum()==65535 and (q>=0).all();return q
def setup(f):
    p=randdir()*rng.uniform(.07,.18);p[2]*=.5
    if f in [2,3]:
        w0=rng.uniform(.32,.68) if f==2 else .5
        q=codes(np.array([1-w0,w0,0,0]))
        if f==2:train=[30,60,90,120,150];hold=[15,45,75,105,135,165]
        else:train=[150,165,175,180];hold=[155,170,178,179.9]
        ang=np.array(train+hold);n=len(train);act=np.sin(np.deg2rad(ang)/2)**2
        trs=np.array([[np.eye(3),rot([0,0,1],a),np.eye(3),np.eye(3)] for a in ang])
        w=q/65535
        A=np.einsum('b,pbij->pij',w,trs)
        target=np.array([rot([0,0,1],a*w[1])@p for a in ang])
        b=target-(A@p)
    else:
        q=codes(rng.dirichlet([2,2,1,1]));w=q/65535
        n=6;ang=np.r_[np.linspace(20,115,6),np.linspace(27,143,6)]
        axes=np.array([randdir() for i in range(4)])
        amp=rng.uniform(.2,1.1,4)
        act=np.sin(np.deg2rad(ang)/2)**2
        trs=np.array([[rot(axes[j],a*amp[j]) for j in range(4)] for a in ang])
        A=np.einsum('b,pbij->pij',w,trs)
        truth=randdir()*RADIUS*(rng.uniform(.15,.95) if f in [0,4,5,6] else rng.uniform(1.5,3))
        b=(A@truth)*act[:,None]
        if f==4:b+=rng.normal(scale=.0015,size=b.shape) # bounded-ish training noise, not anatomical ground truth
        if f==5:b[n:]*=-1 # deliberate out-of-support reversal
        if f==6:
            b[2]*=-3;b[0]*=-.5 # contradictory examples in training
    B=A*act[:,None,None]
    return p,q,trs,act,A,B,b,n
data=[];stats={};bad=0;oracle=0;maxkkt=0.;maxgap=0.;hold_bad=0;raw_fit_bad=0;retained=0
for f in range(7):
    records=[];dqs=[];unreachable=0;far=0;qp_count=0;qp_accepted=0;qp_improve=0;qp_gap=0;qp_hold_bad=0
    for j in range(200):
        p,q,trs,act,A,B,b,n=setup(f);M=B[:n].reshape(-1,3);r=b[:n].reshape(-1)
        pinv=np.linalg.pinv(M,rcond=1e-12)@r;clip=radial(pinv);rid=ridge_grid(M,r);ex,lam,s=exact(M,r)
        gx,scale=guard(B[:n],b[:n],ex)
        if scale>0:retained+=1
        qx=gx
        if scale<1:
            qp_count+=1
            qx,ok,gap=allpose(B[:n],b[:n],gx)
            if ok:qp_accepted+=1;qp_gap=max(qp_gap,gap)
            if np.linalg.norm(M@qx-r)<np.linalg.norm(M@gx-r)-1e-12:qp_improve+=1
        if np.linalg.norm(qx)>RADIUS+1e-12:bad+=1
        if np.any(np.sum((B[:n]@qx-b[:n])**2,axis=1)>np.sum(b[:n]**2,axis=1)+1e-13):bad+=1
        if np.any(np.sum((B[n:]@qx-b[n:])**2,axis=1)>np.sum(b[n:]**2,axis=1)+1e-13):qp_hold_bad+=1
        if f in [2,3]:
            # Actual source keep-volume pure rotation specialization: normalized weighted quaternion (no translation/scale).
            qs=Rotation.from_matrix(trs[:,1]).as_quat();qs=np.where(qs[:,3:4]<0,-qs,qs)
            qblend=(q[0]/65535)*np.array([0,0,0,1])+(q[1]/65535)*qs
            target=(A@p)+b;dq=Rotation.from_quat(qblend).apply(np.broadcast_to(p,(len(B),3)).copy())
            dqs.append(np.sum((dq-target)**2,axis=1))
        for k in range(len(B)):
            best_pose,pose_lam,_=exact(B[k],b[k])
            # Lagrangian lower bound on minimum constrained squared residual.
            U,sv,Vt=np.linalg.svd(B[k],full_matrices=False);cc=U.T@b[k]
            den=sv*sv+pose_lam
            term=np.divide((sv*cc)**2,den,out=np.zeros_like(den),where=den>0)
            lower=b[k]@b[k]-pose_lam*RADIUS**2-term.sum()
            upper=np.sum((B[k]@best_pose-b[k])**2)
            if lower>upper+1e-12:bad+=1
            # Numerical margin: not an outward-rounded interval certificate.
            if lower>.002**2+1e-12:unreachable+=1
            if np.linalg.norm(B[k]@gx-b[k])>.002:far+=1
        pred=np.einsum('pij,kj->kpi',B,np.stack([np.zeros(3),pinv,clip,rid,ex,gx,qx]))
        es=np.sum((pred-b)**2,axis=-1)
        if np.any(es[5,:n]>es[0,:n]+1e-13):bad+=1
        if np.any(es[4,:n]>es[0,:n]+1e-13):raw_fit_bad+=1
        if np.any(es[5,n:]>es[0,n:]+1e-13):hold_bad+=1
        if np.linalg.norm(ex)>RADIUS+1e-12 or np.linalg.norm(gx)>RADIUS+1e-12:bad+=1
        kkt=np.linalg.norm(M.T@(M@ex-r)+lam*ex);maxkkt=max(maxkkt,kkt)
        if es[4,:n].sum()>min(es[2,:n].sum(),es[3,:n].sum())+1e-12:bad+=1
        if j<12:
            # Independent constrained optimizer in scaled coordinates, no SVD used by it.
            D=M*RADIUS;scale0=max(1e-12,np.dot(r,r))
            fun=lambda z:np.sum((D@z-r)**2)/scale0
            jac=lambda z:2*D.T@(D@z-r)/scale0
            sol=minimize(fun,np.zeros(3),jac=jac,constraints=[{'type':'ineq','fun':lambda z:1-np.dot(z,z),'jac':lambda z:-2*z}],method='SLSQP',options={'ftol':1e-12,'maxiter':300})
            gap=abs(fun(ex/RADIUS)-sol.fun);maxgap=max(gap,maxgap)
            if gap>2e-8 or np.linalg.norm(sol.x)>1+1e-7:oracle+=1
        records.append((es[:,:n],es[:,n:],np.linalg.norm(np.stack([pinv,clip,rid,ex,gx,qx]),axis=1),scale))
        if j<8:
            # Native fixture subset: 56 vertices ×4 influences and full authored pose matrices.
            data.append({'family':f,'p':p.tolist(),'q':q.tolist(),'transforms':trs.tolist(),'activation':act.tolist(),'A':A.tolist(),'target':((A@p)+b).tolist(),'delta':qx.tolist(),'line_delta':gx.tolist(),'fit':ex.tolist(),'ntrain':n})
    tr=np.concatenate([r[0] for r in records],axis=1);te=np.concatenate([r[1] for r in records],axis=1)
    norms=np.array([r[2] for r in records]);sc=np.array([r[3] for r in records])
    print('family QCQP',f,'attempted/dual accepted/improved',qp_count,qp_accepted,qp_improve,'max dual gap',qp_gap,'heldout cases regressed',qp_hold_bad)
    print('family QA',f,'individually impossible at authored 2 mm cap',unreachable,'guarded error >2mm',far)
    if dqs:print('pure rotation existing keep-volume nlerp synthetic train/holdout mm',np.sqrt(np.mean(np.array(dqs)[:,:n]))*1000,np.sqrt(np.mean(np.array(dqs)[:,n:]))*1000)
    print('family',f,'train RMS mm',np.sqrt(tr.mean(1))*1000,'holdout RMS mm',np.sqrt(te.mean(1))*1000,'max correction mm',norms.max(0)*1000,'guard zero/reduced',np.sum(sc==0),np.sum(sc<1),'train gap exact vs grid',np.sum(tr[3]-tr[4]))
# Analytic nullspace and zero-activation controls, no false inverse recovery.
for sig in [0.,1e-9,1e-5]:
    A=np.diag([sig,sig,1.]);b=np.array([.03,0,.01]);x,lam,s=exact(A,b)
    assert np.linalg.norm(x)<=RADIUS+1e-12 and np.linalg.norm(A@x-b)>=.03-sig*RADIUS-1e-12
    print('nullspace singular',sig,'residual mm',np.linalg.norm(A@x-b)*1000,'delta mm',np.linalg.norm(x)*1000)
x,lam,s=exact(np.zeros((3,3)),np.array([.03,0,.01]));assert np.linalg.norm(x)==0
print('zero activation exact no-op')
print('bad',bad,'oracle gaps',oracle,'max objective gap',maxgap,'max kkt',maxkkt,'raw exact fit per-pose regressions',raw_fit_bad,'guard holdout per-pose regressions cases',hold_bad,'retained',retained)
Path('fixture.json').write_text(json.dumps({'rows':data},separators=(',',':')))
assert bad==0 and oracle==0

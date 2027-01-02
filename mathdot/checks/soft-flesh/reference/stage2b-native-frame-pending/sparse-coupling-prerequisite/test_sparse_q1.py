"""CPU numerical study, actual raw two-cell replay plus neutral synthetic 4/9/16/64 face masks."""
import argparse, hashlib, importlib.util, json, struct
from pathlib import Path
import numpy as np
from scipy import optimize
from sparse_q1 import Coupling, Refused, assemble, EPS, mx, FAR

def grid(nx,ny,missing=(),owner=1):
    coords=[(i,j) for i in range(nx+1) for j in range(ny+1)]
    faces=np.array([[coords.index((i,j)),coords.index((i,j+1)),coords.index((i+1,j)),coords.index((i+1,j+1))] for i in range(nx) for j in range(ny) if (i,j) not in missing])
    used=np.unique(faces)
    ids={int(u):i for i,u in enumerate(used)}
    f=np.array([[ids[int(x)] for x in face] for face in faces])
    return f,np.full(len(used),owner),np.bincount(f.ravel(),minlength=len(used))
def make(f,o,degree,alpha=.5):
    h=1/32; ks=np.full(len(f),35000.);m=degree*1000*h**3/8
    S,lb=assemble(f,ks,h,len(o),o)
    return Coupling(S,lb,m,m*2240,np.zeros(len(m)),alpha,.0031464393250644207,.012,20)
def dense(C):
    D=np.diag(C.d)
    K=D if C.a==0 else np.linalg.inv(np.diag(1/C.d)+C.a*np.linalg.inv(C.S.toarray()))
    K+=np.diag(C.p)
    return K,np.diag(C.mbar)+C.c*K
def dense_reference(A,t,l,u):
    if np.all(t>=l) and np.all(t<=u):return t.copy()
    # Independent ordinary dense bound optimizer, then exact fixed-face solve;
    # KKT and primal feasibility verified independently.
    scale=float(np.max(np.diag(A)))
    def f(q):
        d=q-t
        return float(d@A@d/(2*scale)),A@d/scale
    r=optimize.minimize(f,np.clip(t,l,u),jac=True,method='L-BFGS-B',
        bounds=list(zip(l,u)),options=dict(ftol=1e-15,gtol=1e-13,maxiter=10000,maxls=100))
    assert r.success,r.message
    q=r.x.copy(); fixed=(q==l)|(q==u)
    free=~fixed
    q[free]=t[free]-np.linalg.solve(A[np.ix_(free,free)],A[np.ix_(free,fixed)]@(q[fixed]-t[fixed]))
    assert np.all(q>=l) and np.all(q<=u)
    g=A@(q-t)
    assert mx(g[free])<1e-12 and np.all(g[(q==l)&(q!=u)]>=-1e-12) and np.all(g[(q==u)&(q!=l)]<=1e-12)
    return q

def synthetic():
    rng=np.random.default_rng(17283)
    out=[]
    for nx,ny,missing in ((2,2,()),(3,3,()),(4,4,((1,1),(1,2))), (8,8,())):
        f,o,d=grid(nx,ny,missing); C=make(f,o,d); n=C.n; K,A=dense(C)
        assert len(np.where(d==4)[0])>0
        # 2×2 exact central support degree4 mass and full Q1 assembly.
        if nx==ny==2:
            assert len(f)==4 and n==9 and list(d).count(4)==1 and abs(C.d[d==4][0]-34.1796875)<1e-12
        maxq=maxv=maxk=0.; active=0; maxiter=0
        for j in range(20):
            x=rng.normal(0,.003,n);b=rng.normal(0,.001,n)
            maxk=max(maxk,mx(C.apply_k(x)-K@x));maxv=max(maxv,mx(C.solve_a(b)-np.linalg.solve(A,b)))
            # Restrict 3 selected nodes to active ± bounds, others strictly free.
            l=np.full(n,-.1);u=np.full(n,.1)
            ids=rng.choice(n,3,replace=False)
            l[ids]=-.0008;u[ids]=.0008
            if j%5==0:l[0]=u[0]=0.
            result=C.project(x,l,u)
            q=dense_reference(A,x,l,u)
            maxq=max(maxq,mx(q-result.q));active+=int(np.count_nonzero(result.q!=x)>0)
            maxiter=max(maxiter,result.iterations)
            assert mx(q-result.q)<1e-9 and mx(C.apply_k(x)-K@x)<1e-11
            assert result.kkt_residual_bound<=result.kkt_tolerance
        out.append(dict(faces=len(f),nodes=n,center_degree4=int(np.count_nonzero(d==4)),augmented_nnz=C.H.nnz,dense_nnz=n*n,
            cases=20,corrected=active,max_iterations=maxiter,max_q_error_m=maxq,max_v_error_m_s=maxv,max_Kx_N=maxk))
    # Adversarial shifted targets, wide structural influence, exact ties,
    # nonuniform mass/protection and close bounds. Deliberately make active
    # set moves/release matter rather than reporting only one-pass cases.
    f,o,d=grid(2,2); h=1/32; n=len(o)
    S,lb=assemble(f,np.full(4,35000.),h,n,o)
    m=d*1000*h**3/8
    C=Coupling(S,lb,m,m*2240,m*np.linspace(0,600,n),1.0,.03,.1,0.)
    K,A=dense(C)
    adv=0;blocked=0;release=0;maxerr=0.;maxiter=0; numerical_refusal=0
    for j in range(240):
        t=rng.uniform(-.004,.004,n)
        l=t+rng.uniform(-.002,.0008,n)
        u=l+rng.uniform(.0002,.002,n)
        # Include exact equalities/ties and near ties.
        if j%12==0:l[0]=u[0]=0.
        if j%10==0:l[1]=t[1];u[1]=max(t[1],u[1]);u[2]=t[2];l[2]=min(t[2],l[2])
        if np.count_nonzero((t<l)|(t>u))>8:continue
        qref=dense_reference(A,t,l,u)
        try:res=C.project(t,l,u)
        except Refused:
            numerical_refusal+=1
            continue
        err=mx(res.q-qref)
        assert err<1e-8
        maxerr=max(maxerr,err);maxiter=max(maxiter,res.iterations)
        adv+=1
        initial=np.where(t<l,-1,np.where(t>u,1,0));initial[l==u]=2
        blocked+=int(np.any((initial==0)&(res.active!=0)))
        release+=int(np.any((initial!=0)&(res.active==0)))
        assert res.kkt_residual_bound<=res.kkt_tolerance
    assert adv>150 and blocked>0 and release>0 and maxiter>1
    out.append(dict(adversarial_cases=adv,additional_blockers=blocked,releases=release,
        max_iterations=maxiter,max_q_error_m=maxerr,refusals=numerical_refusal))
    # Two pads with coincident coordinate labels must remain distinct IDs.
    f,o,d=grid(2,2);n=len(o)
    c=make(np.r_[f,f+n],np.r_[o,o+1],np.r_[d,d])
    t=np.zeros(2*n);t[:n]=np.linspace(-.003,.003,n)
    l=np.full(2*n,-.1);u=np.full(2*n,.1);u[0]=-.004
    q=c.project(t,l,u).q
    assert np.all(q[n:]==0) and np.all(c.apply_k(t)[n:]==0)
    # alpha=0 preserves actual ordinary diagonal path, exact simple clip.
    c=make(f,o,d,alpha=0)
    t=np.linspace(-.003,.003,n);l=np.full(n,-.001);u=np.full(n,.001)
    assert np.array_equal(c.project(t,l,u).q,np.clip(t,l,u))
    # Exact-on-bound zero correction; no artificial constraint impulse.
    result=c.project(u,l,u)
    assert np.array_equal(result.q,u) and np.array_equal(result.gradient,np.zeros(n))
    # Invalid incidence, zero mass, cap and iteration refusal.
    fails=0
    def reject(fn):
        nonlocal fails
        try:fn()
        except Refused:fails+=1
        else:raise AssertionError('expected refusal')
    reject(lambda:assemble(np.r_[f,f[:1]],np.full(5,35000.),1/32,n,o))
    reject(lambda:assemble(f,np.full(4,35000.),1/32,n,np.r_[o[:-1],2]))
    reject(lambda:assemble(f,np.zeros(4),1/32,n,o))
    reject(lambda:assemble(f,np.full(4,35000.),1/32,n+1,np.r_[o,1]))
    reject(lambda:Coupling(c.S,np.ones(n),np.zeros(n),np.ones(n),np.zeros(n),.5,.01,.01,1))
    reject(lambda:c.project(np.ones(n),l,u))
    reject(lambda:c.project(np.full(n,np.nan),l,u))
    reject(lambda:c.project(t,u,l))
    reject(lambda:c.project(t,l,u,iteration_limit=0))
    Sbad,lbad=assemble(f,np.array([35000.,35000.,35000.,1e-14]),1/32,n,o)
    reject(lambda:Coupling(Sbad,lbad,np.ones(n),np.ones(n),np.zeros(n),.5,.01,.01,1))
    reject(lambda:Coupling(c.S,np.ones(n),np.r_[1e-15,np.ones(n-1)],np.ones(n),np.zeros(n),.5,.01,.01,1))
    C=make(f,o,d)
    t=np.zeros(n);l=-np.ones(n);u=np.ones(n);u[0]=-.001;u[1]=0.
    got=C.project(t,l,u,cap=2)
    assert got.q[1]==t[1] and got.active[1]!=0 and got.gradient[1]<-got.kkt_tolerance
    reject(lambda:C.project(t,l,u,cap=1))
    return out,fails

def replay(raw):
    r=json.loads(raw.read_text()); assert r['passed'] and r['two_cell_frame']
    assert hashlib.sha256(raw.read_bytes()).hexdigest()=='db5ecc4ce6c44a507a39e6520b32eea51dbe880d95bae47a53fc98899f71c9d7'
    n=12; base=np.array([0,2,4,6,8,10]); f=np.array([[0,1,3,4],[1,2,4,5]])
    owner=np.full(6,1)
    # Input mass assembly independently decoded from actual Point bytes canonical sorted.
    # Actual Point.inverse_mass from first trace pull.w is canonical/native exact,
    # cross-check against raw fixture integer support area. No assumed solver output.
    maxq=maxv=maxj=0.;steps=cases=corrected=0
    for row in r['frames']:
        status=struct.unpack('<8I',bytes.fromhex(row['status_hex']))
        F=np.frombuffer(bytes.fromhex(row['fixture_hex']),dtype='<f4')
        dt,lag,drag,h=map(float,F[:4]);ks,alpha=map(float,F[6:8])
        tr=np.frombuffer(bytes.fromhex(row['trace_hex']),dtype='<f4').reshape(-1,12,12,4).astype(float)
        nstep=status[3];steps+=nstep
        for a in tr[:nstep]:
            m=1/a[base,3,3]; hs=np.floor(a[base,4,0]);D=m*hs
            raw_total=np.floor(a[base,4,2]);reach=(a[base,4,2]-raw_total)*.128
            x=a[base,0,:3];v=a[base,1,:3]
            total=raw_total.copy()
            for i in range(6):
                if reach[i]>0:total[i]+=10000*min((float(x[i]@x[i])/reach[i]**2)**2,20.)
            P=m*(total-hs)
            S,lb=assemble(f,np.full(2,ks),h,6,owner)
            C=Coupling(S,lb,m,D,P,alpha,dt,lag,drag)
            A=None
            rest=np.array([(i//6*h,(i//2)%3*h) for i in base])
            l=np.array(r['holder_min'][:2])-rest
            u=np.array(r['holder_max'][:2])-rest
            # Actual separately certified wall y upper bound.
            wall=np.array(r['wall_local_plane']);assert tuple(wall[:3])==(0.,-1.,0.)
            u[:,1]=np.minimum(u[:,1],-wall[3]-rest[:,1])
            force=a[base,2,:2];pull=a[base,3,:2]
            for axis in (0,1):
                b=m*v[:,axis]+dt*(force[:,axis]+m*pull[:,axis])-dt*C.apply_k(x[:,axis])
                vel=C.solve_a(b)
                t=x[:,axis]+dt*vel
                q=C.project(t,l[:,axis],u[:,axis]).q
                native=a[base,5,axis]
                if np.any(q!=t):
                    corrected+=1
                    K,A=dense(C)
                    ref=dense_reference(A,t,l[:,axis],u[:,axis])
                    assert mx(q-ref)<1e-10
                j=C.apply_a(native-t)/dt
                pre=vel if np.array_equal(q,t) else (q-x[:,axis])/dt
                maxq=max(maxq,mx(q-native));maxv=max(maxv,mx(pre-a[base,10,axis]));maxj=max(maxj,mx(j-a[base,8,axis]))
                cases+=1
    assert steps==134 and corrected>0
    assert maxq<2e-6 and maxv<2e-4 and maxj<5e-7
    return dict(raw_sha256=hashlib.sha256(raw.read_bytes()).hexdigest(),native_steps=steps,base_axis_cases=cases,
        corrected_axis_cases=corrected,max_q_vs_native_m=maxq,max_vpre_vs_native_m_s=maxv,max_Jpos_vs_native_Ns=maxj)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    s,n=synthetic()
    print(json.dumps(dict(mode='cpu_sparse_candidate_not_native',synthetic=s,explicit_refusal_controls=n,
        disjoint_pad_owner=True,alpha0_diagonal=True,replay=replay(a.raw)),indent=2))

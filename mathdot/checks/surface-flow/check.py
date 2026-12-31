import subprocess
import os
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl
from scipy.spatial import ConvexHull
from time import perf_counter
from pathlib import Path
EXE=Path(os.getenv('SURFACE_ORACLE', str(Path(__file__).with_name('oracle')))).resolve()
def ico(level):
    a=(1+5**.5)/2
    v=np.array([(0,s,t*a) for s in (-1,1) for t in (-1,1)]+[(t*a,0,s) for s in (-1,1) for t in (-1,1)]+[(s,t*a,0) for s in (-1,1) for t in (-1,1)],float)
    v/=np.linalg.norm(v,axis=1)[:,None]
    f=ConvexHull(v).simplices.copy()
    for t in f:
        if np.cross(v[t[1]]-v[t[0]],v[t[2]]-v[t[0]])@v[t[0]]<0: t[1],t[2]=t[2],t[1]
    v=list(v)
    for _ in range(level):
        mids={}; faces=[]
        def mid(a,b):
            k=tuple(sorted((a,b)))
            if k not in mids:
                p=v[a]+v[b];mids[k]=len(v);v.append(p/np.linalg.norm(p))
            return mids[k]
        for a,b,c in f:
            ab,bc,ca=mid(a,b),mid(b,c),mid(c,a)
            faces.extend([(a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)])
        f=np.array(faces)
    return np.array(v),f
def run(v,f,w,dt,steps,tau):
    data=f'{len(v)} {len(f)} {steps} {dt} {tau}\n'+'\n'.join(' '.join(map(str,p)) for p in v)+'\n'+'\n'.join(' '.join(map(str,t)) for t in f)+'\n'+' '.join(map(str,w))
    result=subprocess.run([str(EXE)],input=data,text=True,capture_output=True,check=True)
    p,w,m,velocity,w1,p1,metrics=[np.fromstring(line,sep=' ') for line in result.stdout.splitlines()]
    return p,w,m,velocity.reshape(-1,3),w1,p1,metrics
def independent(v,f,w):
    # Assemble stiffness from 2-D embedded coordinate Jacobians and solve
    # via sparse pivoted LU. Advection computed via gradients on each face,
    # integration by one-point centroid quadrature.
    edge=np.stack((v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=2)
    gram=np.einsum('fki,fkj->fij',edge,edge)
    area=np.sqrt(np.linalg.det(gram))/2
    grad=np.einsum('fki,fij,jl->fkl',edge,np.linalg.inv(gram),np.array([[-1,1,0],[-1,0,1]]))
    local=np.einsum('fki,fkj,f->fij',grad,grad,area)
    L=sp.coo_matrix((local.ravel(),(np.repeat(f,3,axis=1).ravel(),np.tile(f,(1,3)).ravel())),shape=(len(v),len(v))).tocsr()
    m=np.bincount(f.ravel(),np.repeat(area/3,3),minlength=len(v))
    normal=np.cross(edge[:,:,0],edge[:,:,1])/(2*area[:,None])
    lu=sl.splu(L[1:,1:].tocsc())
    proj=lambda x: x-(x@m)/sum(m)
    def solve(x):
        return proj(np.r_[0.,lu.solve((proj(x)*m)[1:])])
    def grad_of(x): return np.einsum('fki,fi->fk',grad,x[f])
    def velocity(p): return np.cross(normal,grad_of(p))
    def rate(x,tau):
        vel=velocity(solve(x))
        def adv(y):
            local=-np.einsum('fk,fk->f',vel,grad_of(y))*area/3
            return np.bincount(f.ravel(),np.repeat(local,3),minlength=len(v))/m
        r=adv(x)
        return r+tau*adv(r)
    return proj(w),m,solve,velocity,rate
def rk(w,rate,dt,tau,steps):
    for i in range(steps):
        a=rate(w,tau);b=rate(w+dt*a/2,tau);c=rate(w+dt*b/2,tau);d=rate(w+dt*c,tau)
        w=w+dt*(a+2*b+2*c+d)/6
    return w
if __name__=='__main__':
    for level in (1,2,3,4):
        v,f=ico(level)
        # Non-axisymmetric smooth field, independent of triangulation.
        w=2*v[:,2]+0.5*v[:,0]*v[:,1]+0.8*np.exp(-8*((v-np.array([1.,0,0]))**2).sum(1))
        dt=.004
        for tau in (0,dt/2):
            p,w0,m,velocity,w1,p1,metrics=run(v,f,w,dt,1000,tau)
            w_ref,m_ref,solve,vel,rate=independent(v,f,w)
            p_ref=solve(w_ref)
            maxerr=np.max(abs(p-p_ref))
            assert maxerr<1e-10
            assert np.max(abs(velocity-vel(p_ref)))<1e-9
            assert np.max(abs(m-m_ref))<1e-12
            assert metrics[0]<.001
            assert metrics[1]<1e-10
            if tau==0: assert abs(metrics[2]-1)<.001
            else: assert metrics[2]<1
            if level<=2:
                ref=rk(w_ref,rate,dt,tau,1000)
                err=np.max(abs(w1-ref)); assert err<1e-8
            else: err=float('nan')
            print(len(v),'tau',tau,'Poisson abs error',maxerr,'1000-step independent abs error',err,'energy drift,spin drift,enstrophy,setup ms,total step ms',metrics,flush=True)
        p,*_=run(v,f,2*v[:,2],dt,0,0)
        print('analytic sphere z streamfunction relative L2',np.linalg.norm(p-v[:,2])/np.linalg.norm(v[:,2]),flush=True)
    # Curved, non-spherical body and localized, overlapping vortices.
    v,f=ico(3); v0=v.copy()
    v*=1+.18*(v[:,0]*v[:,1])[:,None]+.12*(v[:,2]**3)[:,None]
    v*=np.array([1.,1.4,.9])
    rng=np.random.default_rng(134)
    w=sum(rng.choice([-1,1])*8*np.exp(-np.sum((v0-v0[rng.integers(len(v0))])**2,axis=1)/(2*.12**2)) for _ in range(14))
    p,w0,m,velocity,*_=run(v,f,w,.001,0,0)
    ed=v[f[:,1]]-v[f[:,0]]; ec=v[f[:,2]]-v[f[:,0]]
    altitude=(np.linalg.norm(np.cross(ed,ec),axis=1)/np.maximum.reduce([np.linalg.norm(ed,axis=1),np.linalg.norm(ec,axis=1),np.linalg.norm(ed-ec,axis=1)])).min()
    dt=.08*altitude/np.linalg.norm(velocity,axis=1).max()
    for tau in (0,dt/2):
        p,w0,m,velocity,w1,p1,metrics=run(v,f,w,dt,1000,tau)
        wref,mref,solve,vel,rate=independent(v,f,w)
        ref=rk(wref,rate,dt,tau,1000)
        err=np.max(abs(w1-ref))
        assert err<1e-8 and metrics[0]<.001 and metrics[1]<1e-10
        if tau==0: assert abs(metrics[2]-1)<.001
        else: assert metrics[2]<.99
        print('irregular 642 vertex body','dt',dt,'tau',tau,'max spin diff',err,'metrics',metrics,flush=True)

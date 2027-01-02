"""Neutral fixed-cap hemispherical-pad CPU FEM reference. No native/render claim."""
import argparse, hashlib, json, time
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
def need(c,m):
    if not c:raise ValueError(m)
def norminf(a):return float(np.max(np.abs(a),initial=0.))
class Pad:
    def __init__(self,path,rho,mu,bulk):
        raw=path.read_bytes(); d=json.loads(raw)
        self.sha=hashlib.sha256(raw).hexdigest();self.X=np.asarray(d["v"],float)
        self.t=np.asarray(d["tets"],np.int64);self.cap=np.asarray(d["cap"],np.int64)
        self.owner=d["owner"];self.rho=rho;self.mu=mu;self.bulk=bulk
        self.lam=bulk-2*mu/3
        need(rho>0 and mu>0 and self.lam>=0,"material not positive")
        n=len(self.X);self.ndof=3*n
        need(self.X.shape==(n,3) and self.t.shape[1]==4 and np.all(self.t>=0) and np.all(self.t<n),"mesh shape")
        need(len(set(self.cap))==len(self.cap) and np.all(self.X[self.cap,2]==0),"exact cap")
        need(np.array_equal(np.flatnonzero(self.X[:,2]==0),np.sort(self.cap)),"complete flat cap")
        need(np.all(np.abs(self.X[self.cap,:2])<.125),"finite holder patch")
        self.free=np.setdiff1d(np.arange(self.ndof), (self.cap[:,None]*3+np.arange(3)).ravel())
        Dm=(self.X[self.t[:,1:]]-self.X[self.t[:,0,None]]).transpose(0,2,1)
        self.vol=np.linalg.det(Dm)/6
        need(np.all(self.vol>0),"positive certified rest tets")
        G=np.zeros((len(self.t),4,3))
        G[:,1:,:]=np.linalg.inv(Dm)
        G[:,0,:]=-G[:,1:,:].sum(1)
        self.G=G
        mass=np.zeros(n)
        np.add.at(mass,self.t.ravel(),np.repeat(self.vol*rho/4,4))
        need(np.all(mass>0) and abs(mass.sum()-rho*self.vol.sum())<1e-12,"mass")
        self.mass=mass
        self.md=np.repeat(mass,3)
        ix=(self.t[:,:,None]*3+np.arange(3)).reshape(len(self.t),12)
        self.ix=ix
        self.row=np.broadcast_to(ix[:,:,None],(len(ix),12,12)).ravel()
        self.col=np.broadcast_to(ix[:,None,:],(len(ix),12,12)).ravel()
        self.I=np.eye(3)
    def kinematics(self,x):
        F=np.einsum("tai,taA->tiA",x[self.t],self.G,optimize=True)
        J=np.linalg.det(F)
        return F,J
    def elastic(self,x,model,hessian,cprev=None,visc=0.):
        F,J=self.kinematics(x)
        if np.any(J<=.05) or not np.all(np.isfinite(J)):return None
        if model=="nh":
            l=np.log(J); invT=np.linalg.inv(F).transpose(0,2,1);b=self.lam*l-self.mu
            W=.5*self.mu*(np.sum(F*F,(1,2))-3)-self.mu*l+.5*self.lam*l*l
            P=self.mu*F+b[:,None,None]*invT
            if hessian:
                C=self.mu*np.einsum("ij,AB->iAjB",self.I,self.I)[None,:,:,:,:]+self.lam*np.einsum("tiA,tjB->tiAjB",invT,invT)-b[:,None,None,None,None]*np.einsum("tiB,tjA->tiAjB",invT,invT)
        elif model=="linear":
            H=F-self.I;E=.5*(H+H.transpose(0,2,1));tr=np.trace(E,axis1=1,axis2=2)
            W=self.mu*np.sum(E*E,(1,2))+.5*self.lam*tr*tr
            P=2*self.mu*E+self.lam*tr[:,None,None]*self.I
            if hessian:
                C0=self.mu*(np.einsum("ij,AB->iAjB",self.I,self.I)+np.einsum("iB,jA->iAjB",self.I,self.I))+self.lam*np.einsum("iA,jB->iAjB",self.I,self.I)
                C=np.broadcast_to(C0,(len(F),3,3,3,3))
        else:raise ValueError(model)
        if visc:
            Cg=F.transpose(0,2,1)@F
            dc=Cg-np.trace(Cg,axis1=1,axis2=2)[:,None,None]*self.I/3-cprev
            W=W+visc/4*np.sum(dc*dc,(1,2))
            P=P+visc*(F@dc)
            if hessian:
                FF=F@F.transpose(0,2,1)
                C=C+visc*(np.einsum("ij,tBA->tiAjB",self.I,dc)+np.einsum("tiB,tjA->tiAjB",F,F)+np.einsum("AB,tij->tiAjB",self.I,FF)-(2/3)*np.einsum("tiA,tjB->tiAjB",F,F))
        e=float(self.vol@W)
        gl=np.einsum("tiA,taA,t->tai",P,self.G,self.vol,optimize=True)
        g=np.zeros(self.ndof);np.add.at(g,self.ix.ravel(),gl.ravel())
        if not hessian:return e,g,J,None
        hl=np.einsum("taA,tiAjB,tbB,t->taibj",self.G,C,self.G,self.vol,optimize=True).reshape(-1)
        K=sparse.coo_matrix((hl,(self.row,self.col)),shape=(self.ndof,self.ndof)).tocsc()
        return e,g,J,K
    def step(self,x,v,gravity,dt,lag,model):
        # Prior dimensionless force stationarity <1e-6, energy scale μR^3.
        residual_tol=1e-6*self.mu*.065**2
        Fprev,Jprev=self.kinematics(x);Cprev=Fprev.transpose(0,2,1)@Fprev
        Cprev-=np.trace(Cprev,axis1=1,axis2=2)[:,None,None]*self.I/3
        visc=self.mu*lag/dt
        y=x+dt*v;md=self.md;M=md/dt**2
        gf=(self.mass[:,None]*gravity).ravel()
        xr=x.ravel();yr=y.ravel();u=x.copy().ravel()
        def evaluate(u,hessian):
            q=u.reshape(-1,3)
            # No contact workaround: cap remains fixed, free pad nodes are not
            # allowed to cross the actual infinite continuation of holder top.
            if not np.array_equal(q[self.cap],self.X[self.cap]) or np.any(q[:,2]<0):return None
            el=self.elastic(q,model,hessian,Cprev,visc)
            if el is None:return None
            e,g,J,K=el
            d=u-yr;d0=u-xr
            e+=.5*(md/dt**2)@(d*d)-gf@(u-self.X.ravel())
            g+=md/dt**2*d-gf
            need(np.isfinite(e) and np.all(np.isfinite(g)),"nonfinite objective")
            return e,g,J,K
        backtracks=0
        for it in range(30):
            ev=evaluate(u,True)
            if ev is None:raise RuntimeError("initial infeasible")
            energy,g,J,K=ev
            r=norminf(g[self.free])
            if r<residual_tol:
                q=u.reshape(-1,3);vel=(q-x)/dt;vel[self.cap]=0
                return q,vel,dict(iterations=it,residual_N=r,backtracks=backtracks,min_J=float(J.min()))
            H=K+sparse.diags(M,format="csc")
            Hf=H[self.free,:][:,self.free]
            # Newton direction from unmodified exact material tangent. No
            # diagonal repair; fail if the direction is not descent.
            p=np.zeros(self.ndof);p[self.free]=spsolve(Hf,-g[self.free])
            gd=float(g@p)
            need(np.all(np.isfinite(p)) and gd<0,"Newton not descent")
            linear_res=norminf(Hf@p[self.free]+g[self.free])
            need(linear_res<=1e-8*max(r,1e-12),"linear solve residual")
            accepted=False
            alpha=1.
            for ls in range(35):
                q=u+alpha*p;z=evaluate(q,False)
                if z is not None and z[0]<=energy+1e-4*alpha*gd:
                    u=q;backtracks+=ls;accepted=True;break
                alpha*=.5
            # Never loosen positive J or force residual.
            if not accepted:raise RuntimeError("line search refused")
        raise RuntimeError("Newton iterations exhausted")
    def derivative_controls(self,lag,dt):
        rng=np.random.default_rng(704)
        u=np.zeros(self.ndof);u[self.free]=rng.normal(0,2e-5,len(self.free))
        x=self.X+u.reshape(-1,3)
        Fprev,_=self.kinematics(self.X);Cprev=Fprev.transpose(0,2,1)@Fprev
        Cprev-=np.trace(Cprev,axis1=1,axis2=2)[:,None,None]*self.I/3
        d=np.zeros(self.ndof);d[self.free]=rng.normal(0,1,len(self.free))
        d/=np.linalg.norm(d); dh=d.reshape(-1,3); h=2e-7
        out={}
        for model in ("nh","linear"):
            e,g,J,H=self.elastic(x,model,True,Cprev,self.mu*lag/dt)
            ep,gp,_,_=self.elastic(x+h*dh,model,False,Cprev,self.mu*lag/dt)
            em,gm,_,_=self.elastic(x-h*dh,model,False,Cprev,self.mu*lag/dt)
            fd=(ep-em)/(2*h);an=float(g@d)
            hfd=(gp-gm)/(2*h);han=H@d
            ed=abs(fd-an)/max(1.,abs(an));hd=norminf(hfd-han)/max(1.,norminf(han))
            need(ed<1e-6 and hd<1e-6,"derivative check")
            out[model]=dict(energy_directional_error=ed,hessian_directional_relative_error=hd)
        R=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
        eo,go,_,_=self.elastic(self.X@R.T,"nh",False,Cprev,self.mu*lag/dt)
        need(abs(eo)<1e-10 and norminf(go)<1e-9,"rigid rotation objectivity")
        out["rigid_rotation"]=dict(energy_J=eo,force_inf_N=norminf(go))
        return out
    def simulate(self,model,gravity,dt,frames,lag):
        x=self.X.copy();v=np.zeros_like(x);basevol=self.vol.sum()
        maxvol=0.;minj=1.;maxspeed=0.;maxdisp=0.;maxres=0.;bt=0;nit=0;rows=[];last_quarter=None
        for step in range(frames):
            try:x,v,s=self.step(x,v,gravity,dt,lag,model)
            except (RuntimeError,ValueError) as ex:
                return dict(accepted=False,completed=step,reason=str(ex),records=rows)
            F,J=self.kinematics(x);vol=float(self.vol@J);ratio=float(abs(vol/basevol-1))
            disp=float(np.max(np.linalg.norm(x-self.X,axis=1)));speed=float(np.max(np.linalg.norm(v,axis=1)))
            maxvol=max(maxvol,ratio);minj=min(minj,float(J.min()));maxspeed=max(maxspeed,speed);maxdisp=max(maxdisp,disp);maxres=max(maxres,s["residual_N"]);bt+=s["backtracks"];nit+=s["iterations"]
            if step+1==max(1,frames-round(.25/dt)):last_quarter=x.copy()
            if (step+1)%max(1,round(.25/dt))==0 or step<3 or step+1==frames:
                com=np.sum(x*self.mass[:,None],axis=0)/self.mass.sum()
                rows.append(dict(step=step+1,time_s=(step+1)*dt,vol_relative=float(vol/basevol),min_J=float(J.min()),max_displacement_m=disp,max_speed_m_s=speed,COM_m=com.tolist(),height_m=float(x[:,2].max())))
        return dict(accepted=True,completed=frames,volume_gate=bool(maxvol<=.03),min_J=minj,max_volume_error=maxvol,max_displacement_m=maxdisp,max_speed_m_s=maxspeed,final_speed_m_s=speed,settling_last_quarter_displacement_m=None if last_quarter is None else float(np.max(np.linalg.norm(x-last_quarter,axis=1))),max_residual_N=maxres,newton_iterations=nit,backtracks=bt,records=rows)
def run(path,rho,mu,bulk,dt,seconds,lag,models):
    P=Pad(path,rho,mu,bulk);results={};controls=P.derivative_controls(lag,dt)
    for model in models:
        for name,g in (("lean",np.array([9.81,0.,0.])),("inverted",np.array([0.,0.,9.81]))):
            start=time.monotonic();r=P.simulate(model,g,dt,round(seconds/dt),lag)
            r["elapsed_cpu_s"]=time.monotonic()-start; results[model+"_"+name]=r
    return dict(mode="cpu_fixed_cap_FEM_reference_not_native",mesh_sha256=P.sha,owner=P.owner,nodes=len(P.X),tets=len(P.t),cap_nodes=len(P.cap),rest_volume_m3=float(P.vol.sum()),mass_kg=float(P.mass.sum()),rho=rho,mu_Pa=mu,bulk_Pa=bulk,lambda_Pa=P.lam,dt=dt,seconds=seconds,viscosity_lag_s=lag,derivative_controls=controls,results=results)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("fixture",type=Path);p.add_argument("--rho",type=float,required=True);p.add_argument("--mu",type=float,required=True);p.add_argument("--bulk",type=float,required=True);p.add_argument("--dt",type=float,default=1/60);p.add_argument("--seconds",type=float,default=2);p.add_argument("--lag",type=float,required=True);p.add_argument("--models",nargs="+",default=["nh","linear"])
    a=p.parse_args();print(json.dumps(run(a.fixture,a.rho,a.mu,a.bulk,a.dt,a.seconds,a.lag,a.models),indent=2))

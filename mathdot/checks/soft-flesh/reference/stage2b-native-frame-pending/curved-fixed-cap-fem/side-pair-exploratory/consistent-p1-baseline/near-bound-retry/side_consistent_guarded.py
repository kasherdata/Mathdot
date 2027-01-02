"""Consistent P1 sliding-cap baseline and optional Kelvin-Voigt sensitivity.
Exploratory mirrored two-pad side press; finite plates, sliding cap.
One right pad solved, left is exact reflection, valid only symmetric frictionless
neutral setting. No native, asymmetric/two-body arbitrary contact, or final
work-order claim. Previous fixed-cap and .5R slip reference remains refused.
"""
import argparse, hashlib, importlib.util, json, time
from fractions import Fraction
from pathlib import Path
import numpy as np
from scipy import sparse, linalg
from scipy.sparse.linalg import spsolve
REF_SHA="ed59bace8d546bf7d01460773da7b39c8a7ddf591ccd931cce320dc27c408580"
R=.065
CENTER=1.08*R
PLATE_Y=.125
PLATE_Z=.125
HOLDER_XY=.25
SLIP=1.10*R # prior required 1.04R, predeclared .06R clearance margin
class NearBoundStagnation(RuntimeError):
    def __init__(self,record):
        super().__init__("Newton iteration exhaustion near-bound stagnation")
        self.record=record
def need(ok,msg):
    if not ok:raise ValueError(msg)
def mx(a):return float(np.max(np.abs(a),initial=0.))
def smooth(a,b,t):
    u=float(np.clip((t-a)/(b-a),0.,1.));return u*u*(3-2*u)
def side_position(t):
    return (2.08*R+.002)-(1.04*R+.002)*(smooth(.3,2.,t)-smooth(3.,4.2,t))
def load_reference(path):
    need(hashlib.sha256(path.read_bytes()).hexdigest()==REF_SHA,"exact trace-capable reference source required")
    spec=importlib.util.spec_from_file_location("prior_fixed_cap",path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
class SidePair:
    def __init__(self,reference,fixture,anchor=.2,thickness=.02,interface_tau=0.):
        need(anchor in (.2,8.) and thickness in (.02,.30) and interface_tau in (0.,.012),"predeclared anchor, thickness or interface tau")
        self.P=reference.Pad(fixture,1000.,700.,35000.);p=self.P
        self.rho=1000.;self.mu=700.;self.bulk=35000.;self.lag=.012
        self.tol=1e-6*self.mu*R**2;self.ctol=1e-8*self.mu*R**3
        self.anchor=anchor;self.thickness=thickness;self.slip=SLIP;self.interface_tau=interface_tau
        self.base=p.cap
        n=len(p.X);self.xidx=np.arange(n)*3
        self.capxy=(self.base[:,None]*3+np.arange(2)).ravel()
        self.capz=self.base*3+2
        self.noncap=np.setdiff1d(np.arange(n),self.base);self.freez=self.noncap*3+2
        p.free=np.setdiff1d(np.arange(p.ndof),self.capz)
        doc=json.loads(fixture.read_bytes());self.boundary=np.asarray(doc["boundary"],np.int64)
        need(self.boundary.ndim==2 and self.boundary.shape[1]==3 and np.all(self.boundary>=0) and np.all(self.boundary<n),"boundary")
        need(abs(float(p.X[:,2].max())-R)<1e-8,"65mm neutral pad only")
        # Tangential spring area weights from exact triangulated flat cap.
        iscap=np.zeros(n,bool);iscap[self.base]=True
        faces=self.boundary[np.all(iscap[self.boundary],axis=1)]
        area=np.zeros(n)
        tri=p.X[faces];a=.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
        np.add.at(area,faces.ravel(),np.repeat(a/3,3))
        need(np.all(area[self.base]>0) and np.all(area[self.noncap]==0),"cap nodal area")
        self.cap_area=float(area.sum())
        # Conventional consistent P1 surface mass matrix: exact real
        # triangle integral N_i*N_j = A/12*(I+ones). Same physical k_area
        # and uniform translation stiffness as prior lumped interface.
        local=np.full(n,-1,dtype=np.int64);local[self.base]=np.arange(len(self.base))
        self.B=np.zeros((len(self.base),len(self.base)),float)
        for face,ar in zip(faces,a):
            ids=local[face];need(np.all(ids>=0),"cap triangle indexing")
            self.B[np.ix_(ids,ids)]+=ar/12*(np.eye(3)+np.ones((3,3)))
        self.lumped_area=area[self.base]
        self.k_area=self.mu*anchor/R
        self.Kcap=self.k_area*self.B
        nz_i,nz_j=np.nonzero(self.Kcap)
        rows=np.r_[self.base[nz_i]*3,self.base[nz_i]*3+1]
        cols=np.r_[self.base[nz_j]*3,self.base[nz_j]*3+1]
        values=np.tile(self.Kcap[nz_i,nz_j],2)
        self.Ka=sparse.coo_matrix((values,(rows,cols)),shape=(p.ndof,p.ndof)).tocsc()
        # Convert exact real slide intervals from represented rest/limit to
        # inward-rounded binary64 endpoints; no outward ULP admission.
        sf=Fraction.from_float(self.slip);bounds=[]
        for val in p.X.ravel()[self.capxy]:
            v=Fraction.from_float(float(val));a=v-sf;b=v+sf
            lf=float(a);hf=float(b)
            if Fraction.from_float(lf)<a:lf=float(np.nextafter(lf,np.inf))
            if Fraction.from_float(hf)>b:hf=float(np.nextafter(hf,-np.inf))
            need(Fraction.from_float(lf)>=a and Fraction.from_float(hf)<=b,"inward slide endpoint")
            bounds.append((lf,hf))
        self.slide_lo,self.slide_hi=np.asarray(bounds,float).T
        self.edges=np.unique(np.sort(p.t[:,np.array([[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]])].reshape(-1,2),axis=1),axis=0)
        self.skin_edges=np.unique(np.sort(self.boundary[:,np.array([[0,1],[1,2],[2,0]])].reshape(-1,2),axis=1),axis=0)
        dome=self.boundary[np.any(~iscap[self.boundary],axis=1)]
        self.dome_edges=np.unique(np.sort(dome[:,np.array([[0,1],[1,2],[2,0]])].reshape(-1,2),axis=1),axis=0)
        self.rest_dome_edge=np.linalg.norm(p.X[self.dome_edges[:,1]]-p.X[self.dome_edges[:,0]],axis=1)
        self.rest_edge=np.linalg.norm(p.X[self.edges[:,1]]-p.X[self.edges[:,0]],axis=1)
        self.rest_skin_edge=np.linalg.norm(p.X[self.skin_edges[:,1]]-p.X[self.skin_edges[:,0]],axis=1)
        need(np.all(self.rest_edge>0) and np.all(self.rest_skin_edge>0) and np.all(self.rest_dome_edge>0),"positive edges")
    def interface_controls(self,dt):
        """Mandatory matrix and finite-difference controls before simulation."""
        need(dt>0 and np.isfinite(dt),"control timestep")
        B=self.B;L=self.lumped_area;k=self.k_area
        asym=mx(B-B.T);rows=mx(B.sum(1)-L)
        eps=np.finfo(float).eps
        need(asym==0 and rows<=128*eps*mx(L),"consistent matrix row sum/symmetry")
        normalized=B/np.sqrt(L[:,None]*L[None,:])
        eig=np.linalg.eigvalsh(normalized)
        need(eig[0]>=.25-1e-12 and eig[-1]<=1+1e-12,"consistent vs lumped spectral PSD")
        # For exact uniform x translation, integrated force=physical κ*area*u.
        one=np.ones(len(L));actual=float(one@self.Kcap@one);expected=k*self.cap_area
        need(abs(actual-expected)<=128*eps*abs(expected),"uniform stiffness")
        rng=np.random.default_rng(8104);n=len(L)
        u=rng.normal(0,.002,(n,2));prev=rng.normal(0,.002,(n,2))
        direction=rng.normal(0,1,(n,2));direction/=np.linalg.norm(direction)
        K=self.Kcap;h=1e-7;controls=[]
        for tau in (0.,.012):
            w=tau/dt
            def fun(q):
                d=q-prev
                return .5*float(np.sum(q*(K@q)))+.5*w*float(np.sum(d*(K@d))),K@q+w*(K@d)
            E,g=fun(u);ep,gp=fun(u+h*direction);em,gm=fun(u-h*direction)
            fd=(ep-em)/(2*h);an=float(np.sum(g*direction))
            hv=(gp-gm)/(2*h);han=(1+w)*(K@direction)
            ed=abs(fd-an)/max(1.,abs(an));hd=mx(hv-han)/max(1.,mx(han))
            need(ed<1e-7 and hd<1e-7,"interface finite-difference control")
            rigid=np.ones((n,2));uniform_force=K@rigid
            cactual=tau*float(np.sum(uniform_force[:,0]))
            need(abs(cactual-tau*expected)<=128*eps*max(1.,tau*abs(expected)),"uniform damping")
            controls.append(dict(tau_s=tau,uniform_damping_N_s_m=cactual,energy_directional_error=ed,hessian_directional_relative_error=hd))
        return dict(cap_matrix="consistent_P1",row_sum_max_error_m2=rows,
            relative_eig_min=float(eig[0]),relative_eig_max=float(eig[-1]),uniform_stiffness_N_m=actual,
            expected_uniform_stiffness_N_m=expected,derivative_controls=controls)
    def step(self,x,v,side,dt):
        # Preserve exact original accepted path. Only a numerical solver
        # refusal starts a new optimization at the same accepted state.
        try:
            try:
                q,vel,stats=self._step(x,v,side,dt,False,False)
                stats.pop("stable_energy_steps",None)
                stats.pop("stable_energy_events",None)
                return q,vel,stats
            except NearBoundStagnation as ex:
                # Restart same accepted state only after the unchanged
                # ordinary iteration cap actually exhausted on certified
                # repeated unresolved tiny blocker events. No extra ordinary
                # iterations or physical tolerance is granted.
                q,vel,stats=self._step(x,v,side,dt,True,False,True)
                stats["near_bound_retry"]=True
                stats["ordinary_stagnation"]=ex.record
                return q,vel,stats
            except RuntimeError as ex:
                if str(ex)!="bounded line search refused":raise
                q,vel,stats=self._step(x,v,side,dt,True,False)
                stats["stable_line_search_retry"]=True
                return q,vel,stats
        except (RuntimeError,ValueError) as ex:
            if str(ex) not in ("no unregularized feasible descent","bounded line search refused"):raise
            q,vel,stats=self._step(x,v,side,dt,True,True)
            stats["safeguarded_retry"]=True
            stats["ordinary_refusal"]=str(ex)
            return q,vel,stats
    @staticmethod
    def pd_direction(Hf,gf):
        """Conventional diagonally scaled Levenberg-Cholesky direction.
        Shift affects only direction, never the physical objective/constraints.
        Fail closed on factor, residual or descent failure.
        """
        A=Hf.toarray();g=np.asarray(gf,float)
        amax=mx(A)
        need(np.all(np.isfinite(A)) and amax>0 and np.all(np.isfinite(g)),"safeguard finite matrix")
        asym=mx(A-A.T)
        need(asym<=128*np.finfo(float).eps*amax,"safeguard matrix symmetry")
        A=.5*(A+A.T)
        # Diagonal congruence is a coordinate preconditioner, not a
        # physical stiffness alteration. Floor protects scaling only.
        d=np.sqrt(np.maximum(np.abs(A.diagonal()),1e-12*amax))
        B=(A/d[:,None])/d[None,:]
        rhs=-g/d
        I=np.eye(len(g))
        # Deterministic shift search. The Gershgorin fallback is an
        # exact-real sufficient positive-definiteness bound; Cholesky and
        # residual still mandatory. No condition claimed for original H.
        off=np.sum(np.abs(B),axis=1)-np.abs(B.diagonal())
        gersh=max(0.,float(np.max(off-B.diagonal())))
        shifts=[0.,1e-6,1e-5,1e-4,1e-3,.01,.1,1.,10.,100.,max(101.,gersh+1.)]
        for shift in shifts:
            C=B+shift*I
            try:
                L=linalg.cholesky(C,lower=True,check_finite=False)
                piv=L.diagonal()
                if not np.all(np.isfinite(piv)) or np.min(piv)<=1e-8*np.max(piv):continue
                # Backward residual of the factored scaled matrix; norm
                # bound intentionally stricter than final force stationarity.
                fact=mx(L@L.T-C)/max(mx(C),1e-300)
                if not np.isfinite(fact) or fact>1e-10:continue
                y=linalg.cho_solve((L,True),rhs,check_finite=False)
                rr=mx(C@y-rhs)/max(mx(rhs),1e-12)
                q=y/d;gd=float(g@q)
                if not np.all(np.isfinite(q)) or not np.isfinite(rr) or rr>1e-8 or not np.isfinite(gd) or gd>=0:continue
                return q,dict(shift=shift,scaled_factor_relative_error=fact,scaled_linear_relative_error=rr,
                    min_cholesky_diagonal=float(np.min(piv)),max_cholesky_diagonal=float(np.max(piv)),
                    original_directional_derivative_J=gd,gershgorin_lower_bound_before_shift=-gersh)
            except linalg.LinAlgError:pass
        raise RuntimeError("no certified positive-definite descent direction")
    def _step(self,x,v,side,dt,stable,safeguard,event_retry=False):
        p=self.P;md=p.md;M=md/dt**2;interface_w=self.interface_tau/dt
        x0=x.ravel();pred=(x+dt*v).ravel()
        Fprev,Jprev=p.kinematics(x);Cprev=Fprev.transpose(0,2,1)@Fprev
        Cprev-=np.trace(Cprev,axis1=1,axis2=2)[:,None,None]*p.I/3
        visc=self.mu*self.lag/dt
        lo=np.full(p.ndof,-np.inf);hi=np.full(p.ndof,np.inf)
        xl=-CENTER;xh=side-CENTER
        need(Fraction.from_float(xh)==Fraction.from_float(side)-Fraction.from_float(CENTER),"plate subtraction not exact")
        lo[self.xidx]=xl;hi[self.xidx]=xh;lo[self.freez]=0.
        lo[self.capxy]=np.maximum(lo[self.capxy],self.slide_lo)
        hi[self.capxy]=np.minimum(hi[self.capxy],self.slide_hi)
        finite=np.flatnonzero(np.isfinite(lo)|np.isfinite(hi))
        need(np.all(lo<=hi),"incompatible slide/plate geometry")
        u=x0.copy()
        u[finite]=np.clip(u[finite],lo[finite],hi[finite])
        def evaluate(u,hessian):
            q=u.reshape(-1,3)
            if not np.array_equal(q[p.cap,2],p.X[p.cap,2]):return None
            # Both finite outer plate footprints contain the entire PL pad,
            # including its cap at z=0. The left pad is exact reflection;
            # local x bounds are physical midpoint/outer wall constraints.
            if np.any(np.abs(q[:,1])>=PLATE_Y) or np.any(q[:,2]<0.) or np.any(q[:,2]>=PLATE_Z):return None
            if np.any(u[finite]<lo[finite]) or np.any(u[finite]>hi[finite]):return None
            if np.any(np.abs(q[:,0]+CENTER)>=HOLDER_XY) or np.any(np.abs(q[:,1])>=HOLDER_XY):return None
            el=p.elastic(q,"nh",hessian,Cprev,visc)
            if el is None:return None
            e,g,J,K=el
            delta=u-pred;anchor_delta=u-p.X.ravel();mount_delta=u-x0
            anchor_force=self.Ka@anchor_delta;mount_force=self.Ka@mount_delta
            e+=.5*M@(delta*delta)+.5*float(anchor_delta@anchor_force)+.5*interface_w*float(mount_delta@mount_force)
            g+=M*delta+anchor_force+interface_w*mount_force
            need(np.isfinite(e) and np.all(np.isfinite(g)),"nonfinite objective")
            return e,g,J,K
        def stable_delta_energy(u,z):
            # Exact-real rearrangement of E(z)-E(u), avoiding subtraction
            # of two nearly equal full energies. Extended precision local
            # arithmetic is diagnostic, not interval arithmetic.
            q=u.reshape(-1,3).astype(np.longdouble)
            delta=(z-u).reshape(-1,3).astype(np.longdouble)
            G=p.G.astype(np.longdouble);V=p.vol.astype(np.longdouble)
            F=np.einsum("tai,taA->tiA",q[p.t],G)
            D=np.einsum("tai,taA->tiA",delta[p.t],G)
            cof=np.stack([np.cross(F[:,:,1],F[:,:,2]),np.cross(F[:,:,2],F[:,:,0]),np.cross(F[:,:,0],F[:,:,1])],axis=2)
            J=np.sum(F[:,:,0]*cof[:,:,0],axis=1)
            inv=cof.transpose(0,2,1)/J[:,None,None]
            rownorm=lambda A:np.max(np.sum(np.abs(A),axis=2),axis=1)
            cond=float(np.max(rownorm(F)*rownorm(inv)))
            inv_res=float(np.max(rownorm(F@inv-np.eye(3,dtype=np.longdouble))))
            guard=64*np.finfo(float).eps*max(1.,cond)
            need(np.isfinite(cond) and np.isfinite(inv_res) and guard<1e-6 and inv_res<=guard,
                "stable inverse conditioning/residual refusal")
            E=inv@D
            # det(I+E)=1+tr(E)+sum principal minors +det(E).
            tri=np.trace(E,axis1=1,axis2=2)
            minor=E[:,0,0]*E[:,1,1]-E[:,0,1]*E[:,1,0]+E[:,0,0]*E[:,2,2]-E[:,0,2]*E[:,2,0]+E[:,1,1]*E[:,2,2]-E[:,1,2]*E[:,2,1]
            determinant=np.sum(E[:,:,0]*np.cross(E[:,:,1],E[:,:,2]),axis=1)
            dl=np.log1p(tri+minor+determinant)
            need(np.all(np.isfinite(dl)),"stable determinant change")
            shear=np.longdouble(self.mu)*(np.sum(F*D,(1,2))+.5*np.sum(D*D,(1,2)))
            lam=np.longdouble(p.lam);vol=(lam*np.log(J)-self.mu)*dl+.5*lam*dl*dl
            C=F.transpose(0,2,1)@F
            C-=np.trace(C,axis1=1,axis2=2)[:,None,None]*p.I/3
            C-=Cprev.astype(np.longdouble)
            dC=F.transpose(0,2,1)@D+D.transpose(0,2,1)@F+D.transpose(0,2,1)@D
            dC-=np.trace(dC,axis1=1,axis2=2)[:,None,None]*p.I/3
            visc_change=np.longdouble(visc)*(.5*np.sum(C*dC,(1,2))+.25*np.sum(dC*dC,(1,2)))
            d=delta.ravel()
            inertia=M.astype(np.longdouble)*(u.astype(np.longdouble)-pred.astype(np.longdouble))*d+.5*M.astype(np.longdouble)*d*d
            # Exact quadratic increment for consistent spring and dashpot,
            # accumulated on cap xy only in longdouble. Uniform κ unchanged;
            # the dashpot coefficient τ is a separate sensitivity parameter.
            U=(u[self.capxy]-p.X.ravel()[self.capxy]).astype(np.longdouble).reshape(-1,2)
            W=(u[self.capxy]-x0[self.capxy]).astype(np.longdouble).reshape(-1,2)
            du=d[self.capxy].reshape(-1,2);ka=self.Kcap.astype(np.longdouble)
            du_quad=.5*np.sum(du*(ka@du))
            anchor_terms=du*(ka@U);dash_terms=np.longdouble(interface_w)*du*(ka@W)
            anchor=np.r_[anchor_terms.ravel(),dash_terms.ravel(),du_quad,np.longdouble(interface_w)*du_quad]
            pieces=np.r_[V*shear,V*vol,V*visc_change,inertia,anchor]
            # Absolute constituent scale rather than absolute cancellation-
            # affected signed sums. For tiny E, trace/minors/determinant scale
            # is bounded by ||E||entry + ||E||entry² + ||E||entry³.
            eabs=np.sum(np.abs(E),(1,2))
            shear_abs=np.longdouble(self.mu)*(np.sum(np.abs(F*D),(1,2))+.5*np.sum(D*D,(1,2)))
            vol_abs=(np.abs(lam*np.log(J)-self.mu)+lam*np.abs(dl))*(eabs+eabs*eabs+eabs*eabs*eabs)+.5*lam*dl*dl
            visc_abs=np.longdouble(visc)*(.5*np.sum(np.abs(C*dC),(1,2))+.25*np.sum(dC*dC,(1,2)))
            inert_abs=np.abs(M.astype(np.longdouble)*(u.astype(np.longdouble)-pred.astype(np.longdouble))*d)+.5*M.astype(np.longdouble)*d*d
            adu=np.abs(du);abska=np.abs(ka)
            anchor_abs=np.sum(adu*(abska@np.abs(U)))+np.longdouble(interface_w)*np.sum(adu*(abska@np.abs(W)))+(.5+.5*np.longdouble(interface_w))*np.sum(adu*(abska@adu))
            scale=np.sum(np.r_[V*shear_abs,V*vol_abs,V*visc_abs,inert_abs,anchor_abs],dtype=np.longdouble)
            return np.sum(pieces,dtype=np.longdouble),scale,cond,inv_res
        backtracks=0;blocked_total=0;stable_count=0;stable_events=[];pd_events=[]
        previous_active=None;previous_r=None;stagnation_streak=0;stagnation_record=None
        for it in range(80 if safeguard else 40):
            ev=evaluate(u,True)
            if ev is None:raise RuntimeError("initial/trial infeasible")
            energy,g,J,K=ev
            atlo=(u==lo);athi=(u==hi)
            # Gradient is exact physical objective derivative in N. Bound
            # multipliers and projected stationarity use exact represented bounds.
            active=((atlo & (g>=0.))|(athi & (g<=0.)))
            pg=g.copy();pg[active]=0.
            residual=mx(pg[p.free])
            active_key=np.packbits(active[p.free]).tobytes()
            contact_count=int(np.count_nonzero(active[p.free]))
            if residual<self.tol:
                q=u.reshape(-1,3);velocity=(q-x)/dt;velocity[p.cap,2]=0.
                upper=athi & (g<0);lower=atlo & (g>0)
                lu=np.where(upper,-g,0.);ll=np.where(lower,g,0.)
                # Products only on finite bound DOFs; nonactive lambda=0.
                lf=np.isfinite(lo);hf=np.isfinite(hi)
                comp=max(mx(ll[lf]*(u[lf]-lo[lf])),mx(lu[hf]*(hi[hf]-u[hf])))
                need(comp<self.ctol,"complementarity")
                need(np.all(lu>=0)&np.all(ll>=0),"negative multiplier")
                # Do not misattribute a nonunique multiplier to a physical
                # plate if its bound exactly coincides with the artificial
                # holder slide-limit bound on that same cap x coordinate.
                xcap=self.capxy[::2]
                need(not np.any((self.slide_lo[::2]==xl)&lower[xcap]) and not np.any((self.slide_hi[::2]==xh)&upper[xcap]),"ambiguous plate/slide multiplier")
                volratio=float(p.vol@J/p.vol.sum())
                need(abs(volratio-1)<=.03,"per-pad volume >3%")
                stats=dict(iterations=it,backtracks=backtracks,blocked=blocked_total,
                    projected_residual_N=residual,stationarity_nondim=residual/(self.mu*R**2),
                    complementarity_J=comp,complementarity_nondim=comp/(self.mu*R**3),
                    min_J=float(J.min()),max_J=float(J.max()),volume_ratio=volratio,
                    anchor_spring_energy_J=.5*float((u-p.X.ravel())@(self.Ka@(u-p.X.ravel()))),
                    interface_dissipation_step_J=interface_w*float((u-x0)@(self.Ka@(u-x0))),
                    outer_force_N=float(lu[self.xidx][q[:,0]==xh].sum()),medial_force_N=float(ll[self.xidx][q[:,0]==xl].sum()),
                    holder_floor_force_N=float(ll[self.freez].sum()),stable_energy_steps=stable_count,stable_energy_events=stable_events,
                    outer_bound_vertices=int(np.count_nonzero(q[:,0]==xh)),medial_bound_vertices=int(np.count_nonzero(q[:,0]==xl)),
                    outer_loaded_vertices=int(np.count_nonzero((q[:,0]==xh)&upper[self.xidx])),
                    medial_loaded_vertices=int(np.count_nonzero((q[:,0]==xl)&lower[self.xidx])),
                    slide_bound_dofs=int(np.count_nonzero((u[self.capxy]==self.slide_lo)|(u[self.capxy]==self.slide_hi))))
                if safeguard:
                    stats["pd_direction_events"]=pd_events
                    stats["max_pd_shift"]=max((e["shift"] for e in pd_events),default=0.)
                return q,velocity,stats
            H=K+sparse.diags(M,format="csc")+(1.+interface_w)*self.Ka
            # Working set for this Newton direction. Add exact-on-bound
            # blockers whose proposed direction would leave the feasible tangent cone.
            mask=np.zeros(p.ndof,bool);mask[p.free]=True
            active=active|~mask
            for tangent in range(len(finite)+1):
                free=np.flatnonzero(~active)
                need(len(free)>0,"empty working set but failed stationarity")
                Hf=H[free,:][:,free]
                d=np.zeros(p.ndof)
                if safeguard:
                    d[free],diagnostic=self.pd_direction(Hf,g[free])
                    pd_events.append(dict(iteration=it,tangent=tangent,free_dofs=len(free),**diagnostic))
                else:
                    d[free]=spsolve(Hf,-g[free])
                    need(np.all(np.isfinite(d)),"nonfinite Newton direction")
                    rlin=mx(Hf@d[free]+g[free])
                    need(rlin<=1e-8*max(mx(g[free]),1e-12),"linear residual")
                block=(atlo&(d<0))|(athi&(d>0))
                if not np.any(block):break
                active|=block;blocked_total+=int(np.count_nonzero(block))
            else:raise RuntimeError("tangent active-set cap")
            gd=float(g@d);need(gd<0,"no unregularized feasible descent")
            # Fraction to first physical z-plane. Exact projection absorbs
            # arithmetic ties at a reached bound, not geometric penetration.
            bound=finite
            ratios=[1.]
            down=bound[(d[bound]<0.)&np.isfinite(lo[bound])];up=bound[(d[bound]>0.)&np.isfinite(hi[bound])]
            down_ratio=(lo[down]-u[down])/d[down]
            up_ratio=(hi[up]-u[up])/d[up]
            if len(down):ratios.append(float(np.min(down_ratio)))
            if len(up):ratios.append(float(np.min(up_ratio)))
            alpha=min(ratios);need(np.isfinite(alpha) and alpha>0.,"nonpositive feasible step")
            event_alpha=alpha
            event_down=down[down_ratio==event_alpha];event_up=up[up_ratio==event_alpha]
            accepted=False
            for ls in range(35):
                z=u+alpha*d
                z[bound]=np.clip(z[bound],lo[bound],hi[bound])
                if stable and ls==0:
                    z[event_down]=lo[event_down];z[event_up]=hi[event_up]
                delta=z-u;direction=float(g@delta)
                trial=evaluate(z,False)
                if trial is not None and direction<0:
                    armijo=trial[0]<=energy+1e-4*direction
                    if ((not armijo or event_retry) and stable and ls==0 and (len(event_down)+len(event_up)>0)
                            and mx(delta)<=32*np.finfo(float).eps*max(mx(u),mx(z))
                            and abs(trial[0]-energy)<=8*np.spacing(abs(energy))):
                        change,scale,cond,inv_res=stable_delta_energy(u,z)
                        # Strict margin versus the SAME Armijo constant.
                        # Charge conservative binary64 relative reserve on
                        # signed terms; no objective tolerance or contact slack.
                        reserve=np.longdouble(128*np.finfo(float).eps)*scale*np.longdouble((1+cond)**2)
                        strict_rhs=np.longdouble(1e-4)*(np.longdouble(direction)-reserve)
                        armijo=bool(np.isfinite(change) and np.isfinite(reserve) and change+reserve <= strict_rhs)
                        if armijo:
                            stable_count+=1
                            stable_events.append(dict(iteration=it,alpha=alpha,coordinate_step_m=mx(delta),
                                direct_difference_J=float(trial[0]-energy),stable_difference_J=float(change),
                                reserve_J=float(reserve),condition_inf=cond,inverse_residual_inf=inv_res,armijo_rhs_J=float(1e-4*direction),strict_rhs_J=float(strict_rhs)))
                    if armijo:
                        # Detect actual represented stagnation, but do not
                        # alter the ordinary path or trigger early: only an
                        # eventual 40-iteration refusal can request retry.
                        tiny=mx(delta)<=32*np.finfo(float).eps*max(mx(u),mx(z))
                        unresolved=abs(trial[0]-energy)<=8*np.spacing(abs(energy))
                        first_event=(len(event_down)+len(event_up)>0)
                        same=(active_key==previous_active and previous_r is not None and
                              abs(residual-previous_r)<=128*np.finfo(float).eps*max(residual,previous_r))
                        if tiny and unresolved and first_event and same:
                            stagnation_streak+=1
                            stagnation_record=dict(iteration=it,streak=stagnation_streak,projected_residual_N=residual,
                                stationarity_nondim=residual/(self.mu*R**2),active_dofs=contact_count,
                                first_event_alpha=event_alpha,accepted_alpha=alpha,coordinate_step_m=mx(delta),
                                direct_energy_difference_J=float(trial[0]-energy),directional_derivative_J=direction)
                        else:stagnation_streak=0
                        previous_active=active_key;previous_r=residual
                        u=z;backtracks+=ls;accepted=True;break
                alpha*=.5
            if not accepted:raise RuntimeError("bounded line search refused")
        if not stable and not safeguard and stagnation_streak>=3:
            raise NearBoundStagnation(stagnation_record)
        raise RuntimeError("Newton iterations exhausted")

    def contact(self,x,plane):
        # For a fully constrained PL tetra mesh, contact with an exact plane
        # has positive projected triangle area iff all three vertices are on
        # that plane. Width includes actual point/edge contact, not spurious area.
        hit=x[:,0]==plane
        yz=x[hit,1:];faces=self.boundary[np.all(hit[self.boundary],axis=1)]
        tri=x[faces,1:]
        ab=tri[:,1]-tri[:,0];ac=tri[:,2]-tri[:,0]
        a=.5*np.abs(ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0])
        return dict(projected_area_m2=float(a.sum()),nonzero_area_faces=int(np.count_nonzero(a>0)),
                    extent_yz_m=(yz.max(0)-yz.min(0)).tolist() if len(yz) else [0.,0.])
    def checks(self,x,plane):
        xh=plane-CENTER;xl=-CENTER
        need(np.all(x[:,0]>=xl) and np.all(x[:,0]<=xh),"wrong-side plate or mirrored pair")
        need(np.all(x[:,2]>=0) and np.all(x[:,2]<PLATE_Z) and np.all(np.abs(x[:,1])<PLATE_Y),"finite plate footprint")
        need(np.array_equal(x[self.base,2],self.P.X[self.base,2]),"cap z")
        # Actual linear inequalities cover every tet: all vertex coordinates
        # satisfy each affine inequality, hence every convex barycentric combination.
        wrong=max(0.,float(x[:,0].max()-xh),float(xl-x[:,0].min()),float(-x[:,2].min()))
        slip=np.max(np.abs(x[self.base,:2]-self.P.X[self.base,:2]))
        # Compare the represented original displacement bounds rather than
        # using a rounded subtraction for the admission decision.
        need(np.all(x.ravel()[self.capxy]>=self.slide_lo) and np.all(x.ravel()[self.capxy]<=self.slide_hi),"tangential slide limit")
        t=np.linalg.norm(x[self.edges[:,1]]-x[self.edges[:,0]],axis=1)/self.rest_edge
        s=np.linalg.norm(x[self.skin_edges[:,1]]-x[self.skin_edges[:,0]],axis=1)/self.rest_skin_edge
        d=np.linalg.norm(x[self.dome_edges[:,1]]-x[self.dome_edges[:,0]],axis=1)/self.rest_dome_edge
        return dict(wrong_side_m=wrong,all_element_halfspace_witness_count=len(self.P.t),finite_plate_margin_y_m=PLATE_Y-float(np.max(np.abs(x[:,1]))),
                    finite_plate_margin_top_m=PLATE_Z-float(np.max(x[:,2])),
                    max_cap_slide_m=float(slip),edge_p95=float(np.quantile(t,.95)),edge_max=float(t.max()),
                    skin_edge_p95=float(np.quantile(s,.95)),skin_edge_max=float(s.max()),
                    visible_dome_edge_p95=float(np.quantile(d,.95)),visible_dome_edge_max=float(d.max()),
                    hanging_extent_m=float(x[:,2].max()),
                    outer_contact=self.contact(x,xh),medial_contact=self.contact(x,xl))
    def affine_witness(self):
        p=self.P;side=1.04*R;s=side/(2*R);b=1/np.sqrt(s)
        q=p.X.copy();q[:,0]=s*q[:,0]+side/2-CENTER;q[:,1:]*=b
        F,J=p.kinematics(q)
        c=self.checks(q,side)
        return dict(scope="constructive geometric witness only, not elastic equilibrium",s_x=s,s_yz=b,
                    min_J=float(J.min()),max_J=float(J.max()),volume_ratio=float(p.vol@J/p.vol.sum()),**c)
    def simulate(self,dt,seconds,trace=None):
        p=self.P;x=p.X.copy();v=np.zeros_like(x);frames=round(seconds/dt)
        rows=[]
        need(frames>0 and dt>0,"time")
        if trace is not None:
            need(frames*len(x)*3*8<=256*1024**2,"trace position budget")
            trace.update(positions=[],steps=[],times=[],plate_side_m=[],rows=[])
        for step in range(frames):
            t=(step+1)*dt;side=side_position(t)
            try:q,vp,s=self.step(x,v,side,dt);check=self.checks(q,side)
            except (RuntimeError,ValueError) as ex:return dict(accepted=False,completed=step,reason=str(ex),records=rows)
            # Both outer plates and mirrored partner are genuine unilateral
            # constraints; slide/reach spring is distinct. No result is
            # claimed for general asymmetric independent-pair mechanics.
            com=np.sum(q*p.mass[:,None],axis=0)/p.mass.sum()
            prevcom=np.sum(x*p.mass[:,None],axis=0)/p.mass.sum()
            row=dict(step=step+1,time_s=t,plate_side_m=side,COM_local_m=com.tolist(),COM_speed_m_s=float(np.linalg.norm(com-prevcom)/dt),
                outer_plate_right_x_interval_m=[side,side+self.thickness],
                outer_plate_left_x_interval_m=[-side-self.thickness,-side],max_displacement_m=float(np.max(np.linalg.norm(q-p.X,axis=1))),
                max_speed_m_s=float(np.max(np.linalg.norm(vp,axis=1))),**s,**check)
            rows.append(row)
            if trace is not None:
                trace["positions"].append(q.copy());trace["steps"].append(step+1);trace["times"].append(t);trace["plate_side_m"].append(side);trace["rows"].append(row)
            x=q;v=vp
        end=4.2;settled=None
        final=np.asarray(rows[-1]["COM_local_m"],float)
        for j,row in enumerate(rows):
            if row["time_s"]<end or rows[-1]["time_s"]-row["time_s"]<.5:continue
            tail=rows[j:]
            if (max(q["max_speed_m_s"] for q in tail)<.001 and max(q["COM_speed_m_s"] for q in tail)<.001
                and max(float(np.linalg.norm(np.asarray(q["COM_local_m"])-final)) for q in tail)<.001):
                settled=row["time_s"]-end;break
        return dict(accepted=True,completed=frames,
            rest_after_release_s=settled,settling_scope="all later local and COM speeds <1mm/s, COM within1mm terminal, remaining observation >=0.5s",
            final_displacement_m=rows[-1]["max_displacement_m"],final_speed_m_s=rows[-1]["max_speed_m_s"],final_COM_speed_m_s=rows[-1]["COM_speed_m_s"],
            safeguarded_retry_frames=sum(bool(r.get("safeguarded_retry",False)) for r in rows),
            near_bound_retry_frames=sum(bool(r.get("near_bound_retry",False)) for r in rows),
            max_volume_error=max(abs(a["volume_ratio"]-1) for a in rows),min_J=min(a["min_J"] for a in rows),
            max_stationarity_nondim=max(a["stationarity_nondim"] for a in rows),max_complementarity_nondim=max(a["complementarity_nondim"] for a in rows),
            max_wrong_side_m=max(a["wrong_side_m"] for a in rows),max_cap_slide_m=max(a["max_cap_slide_m"] for a in rows),
            max_edge_p95=max(a["edge_p95"] for a in rows),max_skin_edge_p95=max(a["skin_edge_p95"] for a in rows),
            max_edge=max(a["edge_max"] for a in rows),max_skin_edge=max(a["skin_edge_max"] for a in rows),
            max_visible_dome_edge_p95=max(a["visible_dome_edge_p95"] for a in rows),max_visible_dome_edge=max(a["visible_dome_edge_max"] for a in rows),
            visible_dome_p95_gate=max(a["visible_dome_edge_p95"] for a in rows)<1.4,
            visible_dome_max_gate=max(a["visible_dome_edge_max"] for a in rows)<1.4,
            max_outer_force_N=max(a["outer_force_N"] for a in rows),max_medial_force_N=max(a["medial_force_N"] for a in rows),
            max_anchor_spring_energy_J=max(a["anchor_spring_energy_J"] for a in rows),
            top5_skin_stretch_p95_gate=max(a["skin_edge_p95"] for a in rows)<1.4,
            strict_skin_edge_max_gate=max(a["skin_edge_max"] for a in rows)<1.4,
            max_outer_projected_area_m2=max(a["outer_contact"]["projected_area_m2"] for a in rows),
            max_medial_projected_area_m2=max(a["medial_contact"]["projected_area_m2"] for a in rows),
            positive_neighbor_area_frames=sum(a["medial_contact"]["projected_area_m2"]>0 for a in rows),
            records=rows)
def run(reference_path,fixture,anchor,thickness,dt,seconds,trace=None,interface_tau=0.):
    m=load_reference(reference_path);P=SidePair(m,fixture,anchor,thickness,interface_tau);controls=P.interface_controls(dt);w=P.affine_witness()
    start=time.monotonic();s=P.simulate(dt,seconds,trace)
    r=dict(mode="cpu_mirrored_pair_consistent_P1_side_press_exploratory_not_native",cap_matrix_controls=controls,
        interface_tau_s=interface_tau,interface_damping_scope="uncalibrated sensitivity; preserves uniform static stiffness",reference_sha256=REF_SHA,mesh_sha256=P.P.sha,
        right_owner=P.P.owner,left_owner="reflected_distinct_owner",right_local_center_world_x_m=CENTER,
        left_world_transform="reflect right represented world x about 0",nodes_per_pad=len(P.P.X),tets_per_pad=len(P.P.t),cap_nodes_per_pad=len(P.base),
        rho=1000.,mu_Pa=700.,bulk_Pa=35000.,viscosity_lag_s=.012,anchor=anchor,anchor_area_stiffness_N_m3=700.*anchor/R,cap_area_m2=P.cap_area,
        cap_slip_per_axis_m=SLIP,slip_previous_refusal=dict(previous_limit_m=.5*R,required_outer_m=1.04*R,unavoidable_penetration_m=.54*R),
        plate_y_bounds_m=[-PLATE_Y,PLATE_Y],plate_z_bounds_m=[0.,PLATE_Z],plate_thickness_m=thickness,holder_xy_bounds_m=[-HOLDER_XY,HOLDER_XY],
        radius_m=R,dt=dt,seconds=seconds,affine_feasible_witness=w,elapsed_cpu_s=time.monotonic()-start,
        total_interface_dissipation_J=sum(q["interface_dissipation_step_J"] for q in s["records"]),**s)
    if trace is not None:trace["rest_positions"]=P.P.X.copy()
    return r
def write_trace(stream,report,trace):
    meta={k:v for k,v in report.items() if k not in ("records","elapsed_cpu_s")}
    meta["format"]="cpu_mirrored_pair_sliding_cap_positions_v1";meta["per_frame_diagnostics"]=trace["rows"]
    positions=np.asarray(trace["positions"],dtype="<f8").reshape(-1,report["nodes_per_pad"],3)
    need(len(positions)==report["completed"] and np.all(np.isfinite(positions)),"trace count")
    np.savez_compressed(stream,metadata_json_utf8=np.frombuffer(json.dumps(meta,sort_keys=True,separators=(",",":"),allow_nan=False).encode(),dtype=np.uint8),
        rest_positions=np.asarray(trace["rest_positions"],dtype="<f8"),right_local_positions=positions,steps=np.asarray(trace["steps"],dtype="<i8"),
        times=np.asarray(trace["times"],dtype="<f8"),plate_side_m=np.asarray(trace["plate_side_m"],dtype="<f8"))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("reference",type=Path);a.add_argument("fixture",type=Path)
    a.add_argument("--anchor",type=float,choices=[.2,8.],required=True);a.add_argument("--thickness",type=float,choices=[.02,.30],default=.02)
    a.add_argument("--dt",type=float,default=1/60);a.add_argument("--seconds",type=float,default=4.2);a.add_argument("--interface-tau",type=float,choices=[0.,.012],default=0.);a.add_argument("--trace-out",type=Path);p=a.parse_args()
    if p.trace_out is not None and p.trace_out.exists():raise FileExistsError(p.trace_out)
    trace={} if p.trace_out is not None else None;r=run(p.reference,p.fixture,p.anchor,p.thickness,p.dt,p.seconds,trace,p.interface_tau)
    if p.trace_out is not None:
        with p.trace_out.open("xb") as stream:write_trace(stream,r,trace)
    print(json.dumps(r,indent=2))

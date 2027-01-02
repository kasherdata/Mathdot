"""Independent ordinary fixed-cap FEM front press/release, finite broad plate.
CPU reference only, no native/render/multi-pad/global-injectivity claim.
Imports the exact previously validated neutral FEM source without modification.
"""
import argparse, hashlib, importlib.util, json, time
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

REF_SHA="ed59bace8d546bf7d01460773da7b39c8a7ddf591ccd931cce320dc27c408580"
R=.065
PLATE_XY=.125
THICKNESS=.02

def need(ok,msg):
    if not ok:raise ValueError(msg)
def mx(a):return float(np.max(np.abs(a),initial=0.))
def smooth(a,b,t):
    u=float(np.clip((t-a)/(b-a),0.,1.))
    return u*u*(3-2*u)
def plate_height(t):
    return R+.002-.027*(smooth(.3,2.,t)-smooth(3.,4.2,t))
def load_reference(path):
    need(hashlib.sha256(path.read_bytes()).hexdigest()==REF_SHA,"exact trace-capable reference source required")
    spec=importlib.util.spec_from_file_location("prior_fixed_cap",path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m

class Press:
    def __init__(self,reference,fixture):
        self.P=reference.Pad(fixture,1000.,700.,35000.)
        self.rho=1000.;self.mu=700.;self.bulk=35000.;self.lag=.012
        self.tol=1e-6*self.mu*R**2
        self.ctol=1e-8*self.mu*R**3
        doc=json.loads(fixture.read_bytes())
        self.boundary=np.asarray(doc["boundary"],np.int64)
        self.base=self.P.cap
        self.noncap=np.setdiff1d(np.arange(len(self.P.X)),self.base)
        self.basez=self.noncap*3+2
        need(self.boundary.ndim==2 and self.boundary.shape[1]==3 and np.all(self.boundary>=0) and np.all(self.boundary<len(self.P.X)),"boundary")
        need(abs(float(self.P.X[:,2].max())-R)<1e-8,"65mm neutral pad only")
    def step(self,x,v,plane,dt):
        try:
            q,vel,stats=self._step(x,v,plane,dt,False)
            stats.pop("stable_energy_steps",None)
            stats.pop("stable_energy_events",None)
            return q,vel,stats
        except RuntimeError as ex:
            if str(ex)!="bounded line search refused":raise
            q,vel,stats=self._step(x,v,plane,dt,True)
            stats["stable_line_search_retry"]=True
            return q,vel,stats
    def _step(self,x,v,plane,dt,stable):
        p=self.P;md=p.md;M=md/dt**2
        x0=x.ravel();pred=(x+dt*v).ravel()
        Fprev,Jprev=p.kinematics(x);Cprev=Fprev.transpose(0,2,1)@Fprev
        Cprev-=np.trace(Cprev,axis1=1,axis2=2)[:,None,None]*p.I/3
        visc=self.mu*self.lag/dt
        lo=np.full(p.ndof,-np.inf);hi=np.full(p.ndof,np.inf)
        lo[self.basez]=0.;hi[self.basez]=plane
        u=x0.copy()
        u[self.basez]=np.clip(u[self.basez],lo[self.basez],hi[self.basez])
        def evaluate(u,hessian):
            q=u.reshape(-1,3)
            if not np.array_equal(q[p.cap],p.X[p.cap]):return None
            # The rigid plate is actual finite box [-.125,.125]^2 x [plane,plane+.02].
            # A global z half-space is legitimate only while the *whole* piecewise
            # linear pad lies strictly within that footprint; refuse any edge case.
            if np.any(np.abs(q[:,:2])>=PLATE_XY) or np.any(q[:,2]<0.) or np.any(q[:,2]>plane):return None
            el=p.elastic(q,"nh",hessian,Cprev,visc)
            if el is None:return None
            e,g,J,K=el
            delta=u-pred;e+=.5*M@(delta*delta);g+=M*delta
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
            pieces=np.r_[V*shear,V*vol,V*visc_change,inertia]
            # Absolute constituent scale rather than absolute cancellation-
            # affected signed sums. For tiny E, trace/minors/determinant scale
            # is bounded by ||E||entry + ||E||entry² + ||E||entry³.
            eabs=np.sum(np.abs(E),(1,2))
            shear_abs=np.longdouble(self.mu)*(np.sum(np.abs(F*D),(1,2))+.5*np.sum(D*D,(1,2)))
            vol_abs=(np.abs(lam*np.log(J)-self.mu)+lam*np.abs(dl))*(eabs+eabs*eabs+eabs*eabs*eabs)+.5*lam*dl*dl
            visc_abs=np.longdouble(visc)*(.5*np.sum(np.abs(C*dC),(1,2))+.25*np.sum(dC*dC,(1,2)))
            inert_abs=np.abs(M.astype(np.longdouble)*(u.astype(np.longdouble)-pred.astype(np.longdouble))*d)+.5*M.astype(np.longdouble)*d*d
            scale=np.sum(np.r_[V*shear_abs,V*vol_abs,V*visc_abs,inert_abs],dtype=np.longdouble)
            return np.sum(pieces,dtype=np.longdouble),scale,cond,inv_res
        backtracks=0;blocked_total=0;stable_count=0;stable_events=[]
        for it in range(40):
            ev=evaluate(u,True)
            if ev is None:raise RuntimeError("initial/trial infeasible")
            energy,g,J,K=ev
            atlo=(u==lo);athi=(u==hi)
            # Gradient is exact physical objective derivative in N. Bound
            # multipliers and projected stationarity use exact represented bounds.
            active=((atlo & (g>=0.))|(athi & (g<=0.)))
            pg=g.copy();pg[active]=0.
            residual=mx(pg[p.free])
            if residual<self.tol:
                q=u.reshape(-1,3);velocity=(q-x)/dt;velocity[p.cap]=0.
                upper=athi & (g<0);lower=atlo & (g>0)
                lu=np.where(upper,-g,0.);ll=np.where(lower,g,0.)
                # Products only on finite bound DOFs; nonactive lambda=0.
                comp=max(mx(ll[self.basez]*(u[self.basez]-lo[self.basez])),
                         mx(lu[self.basez]*(hi[self.basez]-u[self.basez])))
                need(comp<self.ctol,"complementarity")
                need(np.all(lu>=0)&np.all(ll>=0),"negative multiplier")
                volratio=float(p.vol@J/p.vol.sum())
                need(abs(volratio-1)<=.03,"per-pad volume >3%")
                return q,velocity,dict(iterations=it,backtracks=backtracks,blocked=blocked_total,
                    projected_residual_N=residual,stationarity_nondim=residual/(self.mu*R**2),
                    complementarity_J=comp,complementarity_nondim=comp/(self.mu*R**3),
                    min_J=float(J.min()),max_J=float(J.max()),volume_ratio=volratio,
                    upper_force_N=float(lu.sum()),lower_force_N=float(ll.sum()),stable_energy_steps=stable_count,stable_energy_events=stable_events,
                    upper_bound_vertices=int(np.count_nonzero(athi[self.basez])),
                    upper_loaded_vertices=int(np.count_nonzero(upper[self.basez])))
            H=K+sparse.diags(M,format="csc")
            # Working set for this Newton direction. Add exact-on-bound
            # blockers whose proposed direction would leave the feasible tangent cone.
            mask=np.zeros(p.ndof,bool);mask[p.free]=True
            active=active|~mask
            for tangent in range(len(self.basez)+1):
                free=np.flatnonzero(~active)
                need(len(free)>0,"empty working set but failed stationarity")
                Hf=H[free,:][:,free]
                d=np.zeros(p.ndof);d[free]=spsolve(Hf,-g[free])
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
            bound=self.basez
            ratios=[1.]
            down=bound[d[bound]<0.];up=bound[d[bound]>0.]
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
                    if (not armijo and stable and ls==0 and (len(event_down)+len(event_up)>0)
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
                        u=z;backtracks+=ls;accepted=True;break
                alpha*=.5
            if not accepted:raise RuntimeError("bounded line search refused")
        raise RuntimeError("Newton iterations exhausted")
    @staticmethod
    def clipped_polygon(tri,height):
        # Closed z>=height halfspace, exact represented comparisons.
        # Used separately at the true plate bottom and a labelled 1mm band.
        poly=[]
        for i in range(3):
            a=tri[i-1];b=tri[i];ia=a[2]>=height;ib=b[2]>=height
            if ia!=ib:
                t=(height-a[2])/(b[2]-a[2]);x=a+t*(b-a);x[2]=height
                poly.append(x)
            if ib:poly.append(b.copy())
        return np.asarray(poly,float).reshape(-1,3)
    def contact(self,x,plane,band=0.):
        polygons=[];area=0.;faces=0;pts=[]
        for face in self.boundary:
            tri=x[face]
            if band==0.:
                # All accepted vertices obey z<=plane. A clipped triangle
                # contributes positive area iff all three vertices exactly
                # equal the plane; this avoids counting floating cancellation
                # in a repeated endpoint polygon as an actual contact face.
                hit=(tri[:,2]==plane)
                if np.any(hit):pts.append(tri[hit,:2])
                if not np.all(hit):continue
                poly=tri
            else:
                poly=self.clipped_polygon(tri,plane-band)
                if len(poly):pts.append(poly[:,:2])
            if len(poly)>=3:
                y=poly[:,:2]-poly[0,:2];nexty=np.roll(y,-1,axis=0)
                shoelace=.5*abs(float(np.sum(y[:,0]*nexty[:,1]-y[:,1]*nexty[:,0])))
                if shoelace>0:
                    area+=shoelace;faces+=1;polygons.append(y)
        if pts:
            a=np.concatenate(pts);width=(a.max(0)-a.min(0)).tolist()
        else:width=[0.,0.]
        return dict(projected_area_m2=area,nonzero_area_face_count=faces,extent_xy_m=width)
    def simulate(self,dt,seconds,trace=None,records_all=False):
        p=self.P;x=p.X.copy();v=np.zeros_like(x)
        rows=[];maxerr=0.;minj=1.;maxstat=0.;maxcomp=0.;maxforce=0.;maxwrong=0.;maxarea=0.;maxdis=0.;peakrow=None;minmargin=PLATE_XY
        frames=round(seconds/dt)
        need(frames>0 and dt>0.,"time schedule")
        if trace is not None:
            need(frames*len(x)*3*8<=256*1024**2,"trace position budget")
            trace.update(positions=[],steps=[],times=[],plate_bottom_z_m=[],rows=[])
        for step in range(frames):
            t=(step+1)*dt;plane=plate_height(t)
            try:q,vel,s=self.step(x,v,plane,dt)
            except (RuntimeError,ValueError) as ex:
                return dict(accepted=False,completed=step,reason=str(ex),records=rows)
            wrong=max(0.,float(q[:,2].max()-plane),float(-q[:,2].min()))
            need(wrong==0.,"wrong-side node")
            margin=PLATE_XY-float(np.max(np.abs(q[:,:2])))
            need(margin>0 and np.array_equal(q[p.cap],p.X[p.cap]),"footprint/cap")
            true=self.contact(q,plane,0.)
            band=self.contact(q,plane,.001)
            disp=float(np.max(np.linalg.norm(q-p.X,axis=1)));speed=float(np.max(np.linalg.norm(vel,axis=1)))
            row=dict(step=step+1,time_s=t,plate_bottom_z_m=plane,plate_top_z_m=plane+THICKNESS,
                min_plate_footprint_margin_m=margin,wrong_side_m=wrong,max_displacement_m=disp,max_speed_m_s=speed,
                exact_plane_contact=true,near_contact_1mm_band=band,**s)
            if trace is not None:
                trace["positions"].append(q.copy());trace["steps"].append(step+1);trace["times"].append(t);trace["plate_bottom_z_m"].append(plane);trace["rows"].append(row)
            if records_all or step<3 or (step+1)%max(1,round(.25/dt))==0 or step+1==frames:rows.append(row)
            maxerr=max(maxerr,abs(s["volume_ratio"]-1));minj=min(minj,s["min_J"]);maxstat=max(maxstat,s["stationarity_nondim"]);maxcomp=max(maxcomp,s["complementarity_nondim"])
            maxforce=max(maxforce,s["upper_force_N"]);maxwrong=max(maxwrong,wrong);maxdis=max(maxdis,disp);minmargin=min(minmargin,margin)
            if true["projected_area_m2"]>maxarea:maxarea=true["projected_area_m2"];peakrow=row
            x=q;v=vel
        return dict(accepted=True,completed=frames,max_volume_error=maxerr,min_J=minj,max_stationarity_nondim=maxstat,max_complementarity_nondim=maxcomp,
            max_force_N=maxforce,max_wrong_side_m=maxwrong,min_plate_footprint_margin_m=minmargin,
            max_displacement_m=maxdis,final_displacement_m=disp,final_speed_m_s=speed,max_projected_contact_area_m2=maxarea,peak_area_row=peakrow,records=rows)
def run(reference_path,fixture,dt,seconds,trace=None,records_all=False):
    m=load_reference(reference_path);P=Press(m,fixture);start=time.monotonic()
    r=P.simulate(dt,seconds,trace,records_all)
    result=dict(mode="cpu_fixed_cap_finite_front_plate_not_native",reference_sha256=REF_SHA,mesh_sha256=P.P.sha,
        owner=P.P.owner,nodes=len(P.P.X),tets=len(P.P.t),cap_nodes=len(P.base),rho=1000.,mu_Pa=700.,bulk_Pa=35000.,viscosity_lag_s=.012,
        plate_xy_bounds_m=[[-PLATE_XY,-PLATE_XY],[PLATE_XY,PLATE_XY]],plate_thickness_m=THICKNESS,
        radius_m=R,dt=dt,seconds=seconds,incremental_gravity_m_s2=[0.,0.,0.],elapsed_cpu_s=time.monotonic()-start,**r)
    if trace is not None:
        trace["rest_positions"]=P.P.X.copy()
    return result
def write_trace(stream,report,trace):
    meta={k:v for k,v in report.items() if k not in ("records","peak_area_row","elapsed_cpu_s")}
    meta["format"]="cpu_fixed_cap_front_plate_positions_v1";meta["per_frame_diagnostics"]=trace["rows"]
    positions=np.asarray(trace["positions"],dtype="<f8").reshape(-1,report["nodes"],3)
    need(len(positions)==report["completed"] and np.all(np.isfinite(positions)),"trace count")
    np.savez_compressed(stream,metadata_json_utf8=np.frombuffer(json.dumps(meta,sort_keys=True,separators=(",",":"),allow_nan=False).encode(),dtype=np.uint8),
        rest_positions=np.asarray(trace["rest_positions"],dtype="<f8"),positions=positions,steps=np.asarray(trace["steps"],dtype="<i8"),times=np.asarray(trace["times"],dtype="<f8"),
        plate_bottom_z_m=np.asarray(trace["plate_bottom_z_m"],dtype="<f8"))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("reference",type=Path);a.add_argument("fixture",type=Path);a.add_argument("--dt",type=float,default=1/60);a.add_argument("--seconds",type=float,default=4.2)
    a.add_argument("--trace-out",type=Path);a.add_argument("--all-rows",action="store_true");p=a.parse_args()
    if p.trace_out is not None and p.trace_out.exists():raise FileExistsError(p.trace_out)
    trace={} if p.trace_out is not None else None
    r=run(p.reference,p.fixture,p.dt,p.seconds,trace,p.all_rows)
    if p.trace_out is not None:
        with p.trace_out.open("xb") as stream:write_trace(stream,r,trace)
    print(json.dumps(r,indent=2))

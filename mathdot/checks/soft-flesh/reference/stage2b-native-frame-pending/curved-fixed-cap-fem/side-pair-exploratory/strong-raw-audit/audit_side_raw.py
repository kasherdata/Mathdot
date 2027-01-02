"""Independent raw-array KKT and contact/tail audit of symmetric side-pair CPU reference.

No solver import, no physical rerun. Both accepted and refused prefixes are reported.
Exact projected facet area, exact represented slide bounds, explicit strict tail gate.
Sampled geometry topology must be independently certified; this is not native/contact CCD.
"""
import argparse, hashlib, json, math
from fractions import Fraction
from pathlib import Path
import numpy as np

MESH_SHA="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
SOLVER_SHA="d847506e691fc8c95a821746e290aedccea9535fcc5c02a00a58c2bebaecdf13"
REF_SHA="ed59bace8d546bf7d01460773da7b39c8a7ddf591ccd931cce320dc27c408580"
R=.065
CENTER=1.08*R
SLIP=1.1*R
XY=.125
Z=.125
HOLDER=.25
MU=700.
RHO=1000.
BULK=35000.
LAG=.012
TOL=1e-6*MU*R**2
CTOL=1e-8*MU*R**3

def need(x,msg):
    if not bool(x):raise ValueError(msg)

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def close(a,b,tol,label):
    a=np.asarray(a,float);b=np.asarray(b,float)
    need(a.shape==b.shape and np.all(np.isfinite(a)) and np.all(np.isfinite(b)),label+" shape/finite")
    e=float(np.max(np.abs(a-b),initial=0.))
    need(e<=tol,f"{label} discrepancy {e} > {tol}")
    return e

def exact(a,b,label):
    need(np.array_equal(a,b),label)

def inward(x,limit):
    f=Fraction.from_float
    a=f(float(x))-f(float(limit));b=f(float(x))+f(float(limit))
    l=float(a);u=float(b)
    if f(l)<a:l=float(np.nextafter(l,np.inf))
    if f(u)>b:u=float(np.nextafter(u,-np.inf))
    need(f(l)>=a and f(u)<=b,"exact inward slide endpoints")
    return l,u

def smooth(a,b,t):
    u=max(0.,min(1.,(t-a)/(b-a)))
    return u*u*(3-2*u)

def side(t):return (2.08*R+.002)-(1.04*R+.002)*(smooth(.3,2.,t)-smooth(3.,4.2,t))

def projected(g,q,lo,hi):
    atlo=q==lo;athi=q==hi
    lower=np.where(atlo,np.maximum(g,0.),0.)
    upper=np.where(athi,np.maximum(-g,0.),0.)
    projected=g+upper-lower
    need(np.all(lower>=0) and np.all(upper>=0),"bound reaction sign")
    lf=np.isfinite(lo);hf=np.isfinite(hi)
    comp=max(float(np.max(lower[lf]*(q[lf]-lo[lf]),initial=0.)),
             float(np.max(upper[hf]*(hi[hf]-q[hf]),initial=0.)))
    return projected,lower,upper,atlo,athi,comp

def edges(f):
    return np.unique(np.sort(np.concatenate([f[:,[i,j]] for i in range(f.shape[1]) for j in range(i+1,f.shape[1])]),axis=1),axis=0)

def tail(q,ee,rest):
    t=np.linalg.norm(q[ee[:,1]]-q[ee[:,0]],axis=1)/rest
    need(np.all(np.isfinite(t)) and len(t)>0,"edge ratios")
    k=max(1,math.ceil(len(t)*.05))
    worst=np.sort(t)[-k:]
    return dict(edges=len(t),tail_count=k,p95=float(np.quantile(t,.95)),worst5_mean=float(worst.mean()),max=float(worst[-1]),
                above_or_equal_1p4=int(np.count_nonzero(t>=1.4)))

def contact(q,faces,plane):
    hit=q[:,0]==plane
    v=q[hit,1:]
    extent=(v.max(0)-v.min(0)).tolist() if len(v) else [0.,0.]
    at=faces[np.all(hit[faces],axis=1)]
    area=Fraction(0);n=0
    for i,j,k in at:
        a,b=q[i,1:];c,d=q[j,1:];e,f=q[k,1:]
        a,b,c,d,e,f=map(lambda x:Fraction.from_float(float(x)),(a,b,c,d,e,f))
        cross=(c-a)*(f-b)-(d-b)*(e-a)
        if cross:area+=abs(cross)/2;n+=1
    return dict(projected_area_m2=float(area),nonzero_area_faces=n,extent_yz_m=extent)

def run(mesh,raw,solver,trace_sha):
    need(sha(mesh)==MESH_SHA and sha(solver)==SOLVER_SHA,"exact fixture/solver source pins")
    need(sha(raw)==trace_sha,"raw trace SHA mismatch")
    b=json.loads(mesh.read_bytes());X=np.asarray(b["v"],float);tet=np.asarray(b["tets"],np.int64);cap=np.asarray(b["cap"],np.int64);faces=np.asarray(b["boundary"],np.int64)
    n=len(X);need(X.shape==(405,3) and tet.shape==(1536,4) and faces.shape==(512,3) and len(cap)==81,"pinned topology")
    skin=np.unique(faces);skinmask=np.zeros(n,bool);skinmask[skin]=True
    cm=np.zeros(n,bool);cm[cap]=True;freez=np.flatnonzero(~cm)*3+2;capxy=(cap[:,None]*3+np.arange(2)).ravel();capz=cap*3+2
    free=np.ones(n*3,bool);free[capz]=False;xidx=np.arange(n)*3
    # Independent reference mass lumping, affine shape gradients, cap spring quadrature.
    D=np.stack([X[tet[:,k]]-X[tet[:,0]] for k in (1,2,3)],axis=2)
    V=np.linalg.det(D)/6;need(np.all(V>0),"positive rest volume")
    Dinv=np.linalg.inv(D);G=np.concatenate([-Dinv.sum(axis=1,keepdims=True),Dinv],axis=1)
    mass=np.zeros(n)
    for k in range(4):np.add.at(mass,tet[:,k],RHO*V/4)
    close(mass.sum(),RHO*V.sum(),1e-12,"mass assembly")
    cf=faces[np.all(cm[faces],axis=1)]
    area=np.zeros(n)
    ca=.5*np.linalg.norm(np.cross(X[cf[:,1]]-X[cf[:,0]],X[cf[:,2]]-X[cf[:,0]]),axis=1)
    for k in range(3):np.add.at(area,cf[:,k],ca/3)
    need(np.all(area[cap]>0) and np.all(area[~cm]==0),"cap area")
    slide=np.array([inward(x,SLIP) for x in X.ravel()[capxy]]);slide_lo=slide[:,0];slide_hi=slide[:,1]
    groups={"all_tet_edges":edges(tet),"all_boundary_edges":edges(faces),"visible_dome_edges":edges(faces[~np.all(cm[faces],axis=1)]),"cap_edges":edges(cf)}
    rest_edges={k:np.linalg.norm(X[e[:,1]]-X[e[:,0]],axis=1) for k,e in groups.items()}
    need(all(np.all(r>0) for r in rest_edges.values()),"rest edge lengths")
    with np.load(raw,allow_pickle=False) as z:
        need(set(z.files)=={"metadata_json_utf8","rest_positions","right_local_positions","steps","times","plate_side_m"},"trace exact schema")
        meta=json.loads(z["metadata_json_utf8"].tobytes());pos=z["right_local_positions"];rest=z["rest_positions"];steps=z["steps"];times=z["times"];planes=z["plate_side_m"]
        need(pos.dtype.str=="<f8" and rest.dtype.str=="<f8" and times.dtype.str=="<f8" and planes.dtype.str=="<f8" and steps.dtype.str=="<i8","trace exact dtypes")
    need(meta["format"]=="cpu_mirrored_pair_sliding_cap_positions_v1" and meta["mode"]=="cpu_mirrored_pair_sliding_cap_side_press_exploratory_not_native","trace mode")
    need(meta["mesh_sha256"]==MESH_SHA and meta["reference_sha256"]==REF_SHA and meta["right_owner"]==b["owner"]==104 and meta["left_owner"]=="reflected_distinct_owner","fixture/owner labels")
    need(meta["nodes_per_pad"]==n and meta["tets_per_pad"]==len(tet) and meta["cap_nodes_per_pad"]==len(cap),"trace dimensions")
    for k,v in {"rho":RHO,"mu_Pa":MU,"bulk_Pa":BULK,"viscosity_lag_s":LAG,"radius_m":R,"right_local_center_world_x_m":CENTER,"cap_slip_per_axis_m":SLIP}.items():
        need(meta[k]==v,k)
    anchor=meta["anchor"];thickness=meta["plate_thickness_m"]
    need(anchor in (.2,8.) and thickness in (.02,.30),"admitted anchor/thickness")
    exact(meta["plate_y_bounds_m"],[-XY,XY],"plate Y");exact(meta["plate_z_bounds_m"],[0.,Z],"plate Z");exact(meta["holder_xy_bounds_m"],[-HOLDER,HOLDER],"holder bounds")
    close(meta["anchor_area_stiffness_N_m3"],MU*anchor/R,1e-10,"anchor units")
    close(meta["cap_area_m2"],area.sum(),1e-14,"cap area")
    ka=np.zeros((n,3));ka[cap,:2]=(MU*anchor/R)*area[cap,None]
    dt=float(meta["dt"]);seconds=float(meta["seconds"]);need(math.isfinite(dt) and math.isfinite(seconds) and dt>0 and seconds>0,"time")
    target_steps=round(seconds/dt);T=meta["completed"];need(type(T) is int and 0<T<=target_steps and type(meta["accepted"]) is bool,"prefix schedule")
    need(meta["accepted"]==(T==target_steps),"complete acceptance status")
    need(pos.shape==(T,n,3) and rest.shape==X.shape and np.all(np.isfinite(pos)),"raw position dimensions")
    exact(rest,X,"rest positions");exact(steps,np.arange(1,T+1,dtype=np.int64),"step sequence");exact(times,np.arange(1,T+1,dtype=float)*dt,"represented sample times")
    need(planes.shape==(T,) and len(meta["per_frame_diagnostics"])==T,"trace per-frame diagnostics")
    visc=MU*LAG/dt;lam=BULK-2*MU/3
    def kin(q):return np.einsum("tki,tkj->tij",q[tet],G)
    I=np.eye(3)
    def dev(C):return C-np.trace(C,axis1=1,axis2=2)[:,None,None]*I/3
    prev=X.copy();v=np.zeros_like(X);Fprev=kin(X);Cprev=dev(Fprev.transpose(0,2,1)@Fprev)
    max_res=max_force_err=max_res_err=max_area_err=max_extent_err=0.
    max_outer=max_medial=max_floor=0.;minJ=math.inf;max_volume_err=0.;minY=minZ=math.inf;min_noncapz=math.inf
    max_slip=0.;peak_outer=0.;peak_medial=0.;positive_medial=0;max_outer_loaded=max_medial_loaded=0;retries=[]
    all_tail={};final=None
    for i,(q,wall,row) in enumerate(zip(pos,planes,meta["per_frame_diagnostics"])):
        t=(i+1)*dt
        need(row["step"]==i+1 and row["time_s"]==t==times[i] and row["plate_side_m"]==wall==side(t),"independent plate/time schedule")
        exact(row["outer_plate_right_x_interval_m"],[wall,wall+thickness],"right plate thickness");exact(row["outer_plate_left_x_interval_m"],[-wall-thickness,-wall],"left plate thickness")
        xl=-CENTER;xh=wall-CENTER
        need(Fraction.from_float(xh)==Fraction.from_float(float(wall))-Fraction.from_float(CENTER),"exact represented plane subtraction")
        lo=np.full(n*3,-np.inf);hi=np.full(n*3,np.inf)
        lo[xidx]=xl;hi[xidx]=xh;lo[freez]=0.
        lo[capxy]=np.maximum(lo[capxy],slide_lo);hi[capxy]=np.minimum(hi[capxy],slide_hi)
        qq=q.ravel();need(np.all(lo<=qq) and np.all(qq<=hi),"exact represented physical and slide bounds")
        exact(q[cap,2],X[cap,2],"exact eliminated cap z")
        need(np.max(np.abs(q[:,1]))<XY and q[:,2].min()>=0 and q[:,2].max()<Z and np.max(np.abs(q[:,0]+CENTER))<HOLDER and np.max(np.abs(q[:,1]))<HOLDER,"finite plate/holder footprint")
        outer=q[:,0]==xh;medial=q[:,0]==xl;floor=(q[:,2]==0)&(~cm)
        need(np.all(skinmask[outer|medial|floor]),"contact nodes must be actual boundary IDs")
        # Native frame-independent CPU re-evaluation of original energy gradient.
        F=kin(q);J=np.linalg.det(F);need(np.all(np.isfinite(J)) and np.min(J)>.05,"positive J strict")
        C=dev(F.transpose(0,2,1)@F)
        P=MU*F+(lam*np.log(J)-MU)[:,None,None]*np.linalg.inv(F).transpose(0,2,1)+visc*F@(C-Cprev)
        gel=np.einsum("tij,tkj,t->tki",P,G,V)
        g=np.zeros_like(q)
        for k in range(4):np.add.at(g,tet[:,k],gel[:,k])
        pred=prev+dt*v
        g+=mass[:,None]/dt**2*(q-pred)+ka*(q-X)
        pg,ll,lu,atlo,athi,comp=projected(g.ravel(),qq,lo,hi)
        residual=float(np.max(np.abs(pg[free]),initial=0.))
        need(residual<TOL and comp<CTOL,"strict projected KKT/complementarity")
        need(not np.any((slide_lo[::2]==xl)&(ll[capxy[::2]]>0)) and not np.any((slide_hi[::2]==xh)&(lu[capxy[::2]]>0)),"ambiguous slide/physical reaction")
        uf=float(lu[xidx][outer].sum());mf=float(ll[xidx][medial].sum());lf=float(ll[freez].sum())
        outerload=outer&(lu[xidx]>0);medialload=medial&(ll[xidx]>0)
        need(np.all(skinmask[outerload|medialload]),"loaded contact must be boundary IDs")
        max_outer_loaded=max(max_outer_loaded,int(outerload.sum()));max_medial_loaded=max(max_medial_loaded,int(medialload.sum()))
        exact(int(outer.sum()),row["outer_bound_vertices"],"outer bound count");exact(int(medial.sum()),row["medial_bound_vertices"],"medial bound count")
        exact(int(outerload.sum()),row["outer_loaded_vertices"],"outer loaded count");exact(int(medialload.sum()),row["medial_loaded_vertices"],"medial loaded count")
        exact(int(np.count_nonzero((qq[capxy]==slide_lo)|(qq[capxy]==slide_hi))),row["slide_bound_dofs"],"slide active count")
        max_res_err=max(max_res_err,close(residual,row["projected_residual_N"],1e-10,"recomputed residual"))
        close(residual/(MU*R**2),row["stationarity_nondim"],1e-10,"nondimensional stationarity")
        max_force_err=max(max_force_err,close([uf,mf,lf],[row["outer_force_N"],row["medial_force_N"],row["holder_floor_force_N"]],1e-9,"recomputed reactions"))
        close(comp,row["complementarity_J"],1e-14,"complementarity");close(comp/(MU*R**3),row["complementarity_nondim"],1e-12,"nondimensional comp")
        vr=float(V@J/V.sum());need(abs(vr-1)<=.03,"strict per-pad volume")
        close([J.min(),J.max(),vr],[row["min_J"],row["max_J"],row["volume_ratio"]],1e-12,"finite strain/volume")
        for name,plane in (("outer",xh),("medial",xl)):
            c=contact(q,faces,plane);rr=row[name+"_contact"]
            max_area_err=max(max_area_err,close(c["projected_area_m2"],rr["projected_area_m2"],1e-13,"exact projected contact area"))
            max_extent_err=max(max_extent_err,close(c["extent_yz_m"],rr["extent_yz_m"],0.,"contact extent"))
            exact(c["nonzero_area_faces"],rr["nonzero_area_faces"],"positive area triangle count")
            if name=="outer":peak_outer=max(peak_outer,c["projected_area_m2"])
            else:peak_medial=max(peak_medial,c["projected_area_m2"]);positive_medial+=int(c["projected_area_m2"]>0)
        for name,ee in groups.items():
            m=tail(q,ee,rest_edges[name])
            if name=="all_tet_edges":close([m["p95"],m["max"]],[row["edge_p95"],row["edge_max"]],1e-12,"all edge metrics")
            if name=="all_boundary_edges":close([m["p95"],m["max"]],[row["skin_edge_p95"],row["skin_edge_max"]],1e-12,"skin edge metrics")
            old=all_tail.setdefault(name,{"edges":m["edges"],"worst5_count":m["tail_count"],"max_p95":0.,"max_worst5_mean":0.,"max_ratio":0.,"max_edges_ge_1p4":0,"max_ratio_step":0})
            old["max_p95"]=max(old["max_p95"],m["p95"]);old["max_worst5_mean"]=max(old["max_worst5_mean"],m["worst5_mean"]);old["max_edges_ge_1p4"]=max(old["max_edges_ge_1p4"],m["above_or_equal_1p4"])
            if m["max"]>old["max_ratio"]:old["max_ratio"]=m["max"];old["max_ratio_step"]=i+1
        # Source diagnostic consistency only; factor matrix not in raw trace.
        if row.get("safeguarded_retry",False):
            events=row["pd_direction_events"];need(len(events)>0,"safeguard diagnostic events")
            for ev in events:
                need(ev["shift"]>=0 and 0<=ev["scaled_factor_relative_error"]<=1e-10 and 0<=ev["scaled_linear_relative_error"]<=1e-8 and ev["min_cholesky_diagonal"]>1e-8*ev["max_cholesky_diagonal"] and ev["original_directional_derivative_J"]<0,"guarded direction diagnostic consistency")
            exact(max(ev["shift"] for ev in events),row["max_pd_shift"],"largest diagnostic shift")
            retries.append(dict(step=i+1,events=len(events),max_shift=row["max_pd_shift"],reason=row["ordinary_refusal"]))
        max_res=max(max_res,residual);max_outer=max(max_outer,uf);max_medial=max(max_medial,mf);max_floor=max(max_floor,lf)
        minJ=min(minJ,float(J.min()));max_volume_err=max(max_volume_err,abs(vr-1))
        minY=min(minY,XY-float(np.max(np.abs(q[:,1]))));minZ=min(minZ,Z-float(np.max(q[:,2])));min_noncapz=min(min_noncapz,float(q[~cm,2].min()))
        slide_metric=float(np.max(np.abs(q[cap,:2]-X[cap,:2])));max_slip=max(max_slip,slide_metric)
        close(slide_metric,row["max_cap_slide_m"],1e-13,"reported per-axis slide")
        v=(q-prev)/dt;prev=q;Cprev=C
        disp=float(np.max(np.linalg.norm(q-X,axis=1)));speed=float(np.max(np.linalg.norm(v,axis=1)))
        close([disp,speed],[row["max_displacement_m"],row["max_speed_m_s"]],1e-12,"motion derived from raw positions")
        final=dict(displacement_m=disp,speed_m_s=speed,outer_force_N=uf,medial_force_N=mf,holder_floor_force_N=lf,cap_slide_m=slide_metric)
    for m in all_tail.values():
        m["p95_below_1p4"]=m["max_p95"]<1.4;m["worst5_mean_below_1p4"]=m["max_worst5_mean"]<1.4;m["every_worst5_edge_below_1p4"]=m["max_ratio"]<1.4
    return dict(mode="independent_side_pair_raw_cpu_KKT_not_native",raw_trace_sha256=trace_sha,mesh_sha256=MESH_SHA,solver_source_sha256=SOLVER_SHA,anchor=anchor,plate_thickness_m=thickness,completed=T,requested_steps=target_steps,solver_completed=meta["accepted"],reason=meta.get("reason"),max_KKT_residual_N=max_res,max_report_residual_error_N=max_res_err,max_reaction_error_N=max_force_err,max_exact_projected_area_error_m2=max_area_err,max_extent_error_m=max_extent_err,max_outer_force_N=max_outer,max_medial_force_N=max_medial,max_holder_floor_force_N=max_floor,max_outer_loaded_nodes=max_outer_loaded,max_medial_loaded_nodes=max_medial_loaded,min_J=minJ,max_volume_error=max_volume_err,min_plate_margin_y_m=minY,min_plate_margin_top_m=minZ,min_noncap_z_m=min_noncapz,max_per_axis_cap_slide_m=max_slip,max_outer_projected_area_m2=peak_outer,max_medial_projected_area_m2=peak_medial,positive_medial_area_frames=positive_medial,tail_metrics=all_tail,safeguarded_direction_diagnostics=retries,final=final,limits=["Mirror symmetric frictionless CPU reference; left reflection not independently solved/native ownership","All sampled states exact halfspace/area only; separate exact embedded-boundary audit required before uniqueness/physical area","No continuous contact, finite edge escape, thickness-sensitive collision, visible fold or settled-motion acceptance inferred","Strict tail gate requires every edge in worst 5% below 1.4; report p95 and mean separately"])

def controls():
    L,U=inward(.03,SLIP);f=Fraction.from_float;need(f(L)>=f(.03)-f(SLIP) and f(U)<=f(.03)+f(SLIP),"inward control")
    g=np.array([2.,-3.,1.]);q=np.array([0.,1.,.5]);lo=np.zeros(3);hi=np.ones(3)
    pg,ll,lu,_,_,comp=projected(g,q,lo,hi)
    exact(pg,[0.,0.,1.],"projected sign control");exact(ll,[2.,0.,0.],"lower sign");exact(lu,[0.,3.,0.],"upper sign");need(comp==0.,"exact comp")
    p=np.array([[0,0,0],[0,1,0],[0,0,1],[.1,2,2]],float);a=contact(p,np.array([[0,1,2],[1,2,3]]),0.)
    need(a["projected_area_m2"]==.5 and a["nonzero_area_faces"]==1 and a["extent_yz_m"]==[1.,1.],"exact facet and edge contact")
    # 40 independent synthetic edges, one excessive ratio: p95 passes, strict worst5 fails.
    q=np.zeros((80,3));q[1::2,0]=1.;q[-1,0]=1.7;e=np.arange(80).reshape(40,2)
    m=tail(q,e,np.ones(40));need(m["p95"]<1.4 and m["max"]>=1.4,"strict tail distinct from p95")
    return {"mode":"algebra_controls_only","passed":True,"controls":4,"actual_frames":0}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("--mesh",type=Path);p.add_argument("--trace",type=Path);p.add_argument("--solver",type=Path);p.add_argument("--expected-trace-sha256");a=p.parse_args()
    try:
        if a.self_test:need(a.mesh is None and a.trace is None and a.solver is None and a.expected_trace_sha256 is None,"self test unrelated to raw");r=controls()
        else:need(all(x is not None for x in (a.mesh,a.trace,a.solver,a.expected_trace_sha256)),"raw paths and trace hash required");r=run(a.mesh,a.trace,a.solver,a.expected_trace_sha256)
        print(json.dumps(r,indent=2,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,np.linalg.LinAlgError) as e:
        print(json.dumps({"mode":"raw_side_pair_audit_refused","passed":False,"reason":str(e)}));raise SystemExit(1)

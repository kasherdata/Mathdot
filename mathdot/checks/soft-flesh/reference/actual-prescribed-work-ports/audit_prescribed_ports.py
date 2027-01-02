"""Source-specific neutral N4 prescribed force/work diagnostics (draft).
Uses exact existing Pad.elastic and SidePair.Ka, not solve or engine path.
No contact, no free equilibrium, no calibrated physical claim.
Usage: python audit_prescribed_ports.py side.py reference.py fixture-4.json analytic-results.json
"""
import argparse,hashlib,importlib.util,json,math
from pathlib import Path
import numpy as np
SIDE_SHA="98d1c016074088e0b453a4c1388fbba346ed11ce0f2d04f08069a49f82cc09d7"
REF_SHA="ed59bace8d546bf7d01460773da7b39c8a7ddf591ccd931cce320dc27c408580"
MESH_SHA="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
EXPECTED_BLOB="90b735b3cb8d39151e1d943a8acc1895fbc3d236"
# Independent diagnostic comparisons, NOT modifications of solver gates.
# Absolute comparison budgets with relative term, chosen before actual run.
# Retain old geometric/physical constraints separately.
ABS_WORK=1e-10 # J
ABS_FORCE=1e-8 # N or generalized J per unit shear
REL=1e-8
AFFINE=1e-10
def need(x,m):
    if not x: raise AssertionError(m)
def pin(path,sha):
    b=path.read_bytes();need(hashlib.sha256(b).hexdigest()==sha,f"SHA256 pin {path}");return b
def gitblob(b):return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
def mod(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def mx(a):return float(np.max(np.abs(a),initial=0.))
def close(a,b,abs_tol,label):
    need(np.isfinite(a) and np.isfinite(b) and abs(a-b)<=abs_tol+REL*abs(b),
         f"{label}: actual {a:.17g}, expected {b:.17g}")
    return abs(a-b)
def dot(a,b):
    return math.fsum(float(x)*float(y) for x,y in zip(a.ravel(),b.ravel()))
def sumv(a):return math.fsum(float(x) for x in np.ravel(a))
def dev(C):
    return C-np.trace(C,axis1=1,axis2=2)[:,None,None]*np.eye(3)/3
def matrix_work(p,A,B):
    return sumv(p.vol*np.sum(A*B,axis=(1,2)))
def run_case(s,case):
    p=s.P;R=.065;A=R/10.;G=A/R;hz=case["hz"];h=1./hz;f=case["frequency_hz"]
    n=round(hz/f);need(n*h==1/f,"exact cycle grid")
    tangential=case["port"]=="rigid tangential"
    tau=float(case.get("tau",0.))
    mode=np.zeros_like(p.X);mode[:,0]=1. if tangential else p.X[:,2]
    coord=A if tangential else G
    def scalar(i):
        return 0. if i in (0,n) else coord*math.sin(2.*math.pi*i/n)
    def state(i):return p.X+scalar(i)*mode
    ones=np.zeros_like(p.X);ones[:,0]=1.
    k=dot(ones,s.Ka@ones.ravel());expected_k=28.383732859031234*s.anchor/.2
    close(k,expected_k,ABS_FORCE,"cap uniform stiffness")
    q0=state(0);qminus=state(-1);v0=(q0-qminus)/h
    F0,J0=p.kinematics(q0);B0=dev(F0.transpose(0,2,1)@F0)
    old=p.elastic(q0,"nh",False);need(old is not None,"rest elastic")
    E0=float(old[0]);cap0=.5*dot(q0-p.X,s.Ka@(q0-p.X).ravel())
    KE0=.5*dot(p.md,v0.ravel()**2)
    totals={key:[] for key in ("nh_work","nh_change","nh_endpoint_remainder","cap_work","cap_change","cap_endpoint_remainder",
       "interface_work","material_work","material_nominal","material_signed_remainder","material_decomp_error",
       "inertia_work","kinetic_change","kinetic_endpoint_loss","actuator_work","energy_closure")}
    max_error={key:0. for key in ("F","J","volume","NH_energy","NH_generalized_force","cap_generalized_force","interface_generalized_force",
       "material_generalized_force","material_step_work","material_actual_force_max","cap_actual_force_max","interface_actual_force_max",
       "kinematic_identity","cap_energy_identity","inertia_identity","actuator_closure","material_identity","edge_max","dome_edge_max")}
    minJ=float(J0.min());eta=p.mu*s.lag
    for i in range(1,n+1):
        q1=state(i);u=q1.ravel();dx=q1-q0;v1=dx/h;dv=v1-v0
        F1,J1=p.kinematics(q1)
        # Independent predicted affine map from prescribed scalar, not assembly output.
        expectedF=np.eye(3);a=scalar(i);ap=scalar(i-1)
        if not tangential:expectedF[0,2]=a
        Ferr=mx(F1-expectedF);Jerr=mx(J1-1.)
        need(Ferr<=AFFINE and Jerr<=AFFINE and np.min(J1)>.05,"actual affine material geometry")
        max_error["F"]=max(max_error["F"],Ferr);max_error["J"]=max(max_error["J"],Jerr)
        volerr=abs(float(p.vol@J1/p.vol.sum())-1.)
        need(volerr<=AFFINE and volerr<=.03,"actual volume")
        max_error["volume"]=max(max_error["volume"],volerr);minJ=min(minJ,float(J1.min()))
        need(np.all(q1[:,2]>=0.) and np.array_equal(q1[p.cap,2],p.X[p.cap,2]),"holder no lift or sink")
        # No plates in this prescribed test. Check actual finite holder footprint and prior slide bounds.
        need(np.max(np.abs(q1[:,0]+1.08*R))<.25 and np.max(np.abs(q1[:,1]))<.25 and
             np.all(u[s.capxy]>=s.slide_lo) and np.all(u[s.capxy]<=s.slide_hi) and
             mx(q1[p.cap,:2]-p.X[p.cap,:2])<=.5*R,"finite holder / small prescribed slide")
        for key,edges,rest in (("edge_max",s.skin_edges,s.rest_skin_edge),("dome_edge_max",s.dome_edges,s.rest_dome_edge)):
            stretch=np.linalg.norm(q1[edges[:,1]]-q1[edges[:,0]],axis=1)/rest
            limit=1. if tangential else math.sqrt(1+a*a/4)+abs(a)/2
            need(np.all(np.isfinite(stretch)) and stretch.max()<1.4 and stretch.max()<=limit+AFFINE,"strict prior stretch and affine prediction")
            max_error[key]=max(max_error[key],float(stretch.max()))
        # Existing source evaluates NH AND viscosity in one force assembly.
        base=p.elastic(q1,"nh",False);combined=p.elastic(q1,"nh",False,B0,eta/h)
        need(base is not None and combined is not None,"source force evaluation refused")
        E1,gNH=base[:2];Etot,gTot=combined[:2];gMat=gTot-gNH
        # Exact existing SidePair objective cap and interface gradients.
        disp=(q1-p.X).ravel();delta=dx.ravel()
        gCap=s.Ka@disp;gIf=tau/h*(s.Ka@delta)
        cap1=.5*dot(disp,gCap)
        # Source BE inertial gradient: use exact prior code expression, not rewritten formula.
        gI=p.md/h**2*(u-(q0+h*v0).ravel())
        # Independent generalized-force oracle uses scalar field derivative.
        expectedNH=0. if tangential else p.mu*float(p.vol.sum())*a
        expectedCap=k*a if tangential else 0.
        expectedIf=tau*k/h*(a-ap) if tangential else 0.
        expectedMat=0. if tangential else eta*float(p.vol.sum())/h*((a-ap)+(2./3.)*a*(a*a-ap*ap))
        for key,val,oracle in (("NH_generalized_force",dot(gNH,mode),expectedNH),
              ("cap_generalized_force",dot(gCap,mode),expectedCap),
              ("interface_generalized_force",dot(gIf,mode),expectedIf),
              ("material_generalized_force",dot(gMat,mode),expectedMat)):
            max_error[key]=max(max_error[key],close(val,oracle,ABS_FORCE,key))
        max_error["NH_energy"]=max(max_error["NH_energy"],close(float(E1),0. if tangential else .5*p.mu*float(p.vol.sum())*a*a,ABS_WORK,"source NH energy"))
        # Full vector cross-path leakage; generalized dot can cancel.
        if tangential:
            close(mx(gMat),0.,ABS_FORCE,"rigid material vector leakage")
            close(mx(gNH),0.,ABS_FORCE,"rigid NH vector leakage")
        else:
            close(mx(gCap),0.,ABS_FORCE,"shear cap vector leakage")
            close(mx(gIf),0.,ABS_FORCE,"shear interface vector leakage")
        for key,g in (("material_actual_force_max",gMat),("cap_actual_force_max",gCap),("interface_actual_force_max",gIf)):
            max_error[key]=max(max_error[key],mx(g))
        # Independent represented per-element material dissipation / signed remainder.
        B1=dev(F1.transpose(0,2,1)@F1);dB=B1-B0
        dF=np.einsum("tai,taA->tiA",dx[p.t],p.G,optimize=True)
        matNom=eta/(2*h)*matrix_work(p,dB,dB)
        matRem=eta/(2*h)*matrix_work(p,dB,dev(dF.transpose(0,2,1)@dF))
        matDirect=eta/h*matrix_work(p,F1@dB,dF)
        matActual=dot(gMat,dx)
        matPenalty=eta/(4*h)*matrix_work(p,dB,dB)
        max_error["material_identity"]=max(max_error["material_identity"],
            close(matActual,matDirect,ABS_WORK,"nodal assembled vs element material work"),
            close(matDirect,matNom+matRem,ABS_WORK,"material split"),
            close(float(Etot-E1),matPenalty,ABS_WORK,"incremental viscosity potential"))
        expectedMatW=expectedMat*(a-ap)
        max_error["material_step_work"]=max(max_error["material_step_work"],close(matActual,expectedMatW,ABS_WORK,"analytic material step work"))
        # Preserve full signed work; prescribed actuator is not free equilibrium/KKT.
        nhW=dot(gNH,dx);nhChange=float(E1-E0);capW=dot(gCap,dx);capChange=cap1-cap0
        ifW=dot(gIf,dx);capRem=.5*dot(delta,s.Ka@delta)
        KE1=.5*dot(p.md,v1.ravel()**2);keChange=KE1-KE0;kiRem=.5*dot(p.md,dv.ravel()**2)
        iw=dot(gI,dx);act=dot(gI+gNH+gMat+gCap+gIf,dx)
        rnh=nhW-nhChange
        max_error["kinematic_identity"]=max(max_error["kinematic_identity"],close(mx(F1-F0-dF),0.,AFFINE,"represented gradient increment"))
        max_error["cap_energy_identity"]=max(max_error["cap_energy_identity"],close(capW,capChange+capRem,ABS_WORK,"cap work split"))
        max_error["inertia_identity"]=max(max_error["inertia_identity"],close(iw,keChange+kiRem,ABS_WORK,"inertia work split"))
        closure=act-(nhChange+capChange+keChange+rnh+capRem+kiRem+ifW+matNom+matRem)
        max_error["actuator_closure"]=max(max_error["actuator_closure"],close(closure,0.,ABS_WORK,"signed actuator energy closure"))
        vals=(nhW,nhChange,rnh,capW,capChange,capRem,ifW,matActual,matNom,matRem,matActual-matNom-matRem,iw,keChange,kiRem,act,closure)
        for key,val in zip(totals,vals):totals[key].append(float(val))
        q0=q1;v0=v1;F0=F1;B0=B1;E0=float(E1);cap0=cap1;KE0=KE1
    sums={key:math.fsum(values) for key,values in totals.items()}
    expected_keys={"cap_work":"BE_endpoint_elastic_artificial_J","interface_work":"BE_dashpot_discrete_J"} if tangential else {
       "nh_work":"BE_endpoint_elastic_artificial_J","material_work":"BE_material_force_work_J",
       "material_nominal":"BE_material_nominal_J","material_signed_remainder":"BE_material_signed_remainder_J"}
    oracle_errors={key:close(sums[key],case[exp],ABS_WORK,"cycle "+key) for key,exp in expected_keys.items()}
    for key in ("nh_change","cap_change","kinetic_change","energy_closure"):
        close(sums[key],0.,ABS_WORK,"closed cycle "+key)
    for key in (("nh_work","material_work","material_nominal","material_signed_remainder") if tangential else ("cap_work","interface_work")):
        close(sums[key],0.,ABS_WORK,"cross-port leakage "+key)
    # Last point is exactly rest position, not necessarily zero velocity.
    need(np.array_equal(q0,p.X),"closed represented path")
    return dict(case=case,frames=n,minJ=minJ,diagnostics=max_error,cycle=sums,oracle_errors_J=oracle_errors,
      signed_material_remainder_min_J=min(totals["material_signed_remainder"]),
      signed_material_remainder_max_J=max(totals["material_signed_remainder"]))
def main():
    a=argparse.ArgumentParser();a.add_argument("side",type=Path);a.add_argument("reference",type=Path)
    a.add_argument("mesh",type=Path);a.add_argument("expected",type=Path);args=a.parse_args()
    pin(args.side,SIDE_SHA);pin(args.reference,REF_SHA);pin(args.mesh,MESH_SHA)
    b=args.expected.read_bytes();need(gitblob(b)==EXPECTED_BLOB,"analytic JSON exact blob pin")
    expect=json.loads(b);cases=expect["controls"];need(len(cases)==60,"all 60 prior port controls")
    side=mod(args.side,"prior_side_exact");ref=side.load_reference(args.reference)
    models={};out=[]
    for c in cases:
        # Shear port does not load cap, use weak tau0 baseline; T controls use all prior variations.
        key=(float(c.get("anchor",.2)),float(c.get("tau",0.)))
        if key not in models:
            s=side.SidePair(ref,args.mesh,key[0],.02,key[1])
            need(len(s.P.X)==405 and len(s.P.t)==1536 and len(s.P.cap)==81 and s.P.owner==104,"certified fixture shape")
            close(float(s.P.vol.sum()),expect["volume_m3"],1e-14,"actual volume pin")
            models[key]=s
        out.append(run_case(models[key],c))
    print(json.dumps(dict(scope=__doc__,status="passed actual prescribed force diagnostics only",case_count=len(out),
      frame_evaluations=sum(x["frames"] for x in out),source_SHA256=SIDE_SHA,reference_SHA256=REF_SHA,
      mesh_SHA256=MESH_SHA,expected_Git_blob=EXPECTED_BLOB,diagnostic_budgets=dict(abs_work_J=ABS_WORK,
      abs_generalized_force=ABS_FORCE,relative=REL,affine=AFFINE),cases=out),indent=2,allow_nan=False))
if __name__=="__main__":main()

"""Test-only local linearized modal diagnostic of existing nonlinear release traces.
Energy bins are diagnostic, not a physical damping calibration or proof of full-system stability.
"""
from pathlib import Path
import sys,importlib.util,json,hashlib
import numpy as np
from scipy import sparse,linalg
C=Path(__file__).resolve().parent;D=C.parent
sys.path.insert(0,str(D))
from free_holder import *
QSHA="131dcc061341c2682cef108416b9f86a3382930dcf4cee2a9439dcdcef91b8b5"
VSHA="06d5fdfc2b047748e371138e84867e50c04df9ac94bb068ba66050ba17357e8c"
def arrsha(x):return hashlib.sha256(np.asarray(x,dtype="<f8").tobytes()).hexdigest()
def main():
    for path,dig in [(D/"free_holder.py","b8230c31a4d4c476adf3abf04156b3cd8c1e2355523c99618b1e0a9fc12a4ff0"),(D/"side.py",SIDE_SHA),(D/"reference.py",REF_SHA),(D/"fixture-4.json",MESH_SHA)]:pin(path,dig)
    spec=importlib.util.spec_from_file_location("prior_side_exact",D/"side.py");side=importlib.util.module_from_spec(spec);spec.loader.exec_module(side)
    ref=side.load_reference(D/"reference.py");model=Holder(side,D/"fixture-4.json",ref);p=model.p
    F,_=p.kinematics(p.X); B0=dev(F.transpose(0,2,1)@F)
    nh=p.elastic(p.X,"nh",True); vis=p.elastic(p.X,"nh",True,B0,model.eta)
    need(nh is not None and vis is not None,"rest assembly")
    K=nh[3]+model.Ka
    # Independently build deviatoric metric rate operator per tetra.
    L=np.empty((len(p.t),9,12))
    for i in range(4):
        for j in range(3):
            df=np.zeros_like(F);df[:,j,:]=p.G[:,i,:]
            dB=dev(F.transpose(0,2,1)@df+df.transpose(0,2,1)@F)
            L[:,:,3*i+j]=dB.reshape((-1,9))
    local=(model.eta/2)*p.vol[:,None,None]*(L.transpose(0,2,1)@L)
    Cmat=sparse.coo_matrix((local.ravel(),(p.row,p.col)),shape=(p.ndof,p.ndof)).tocsc()
    Cphys=Cmat+TAU*model.Ka
    direct=vis[3]-nh[3]
    ce=mx((Cmat-direct).data)/max(mx(direct.data),1e-12)
    need(ce<1e-10,"independent material rate matrix")
    f=p.free;md=p.md[f];w=np.sqrt(md)
    Kf=K[f,:][:,f].toarray();Cf=Cphys[f,:][:,f].toarray()
    Kbar=Kf/w[:,None]/w[None,:];Cbar=Cf/w[:,None]/w[None,:]
    ksym=mx(Kbar-Kbar.T)/max(mx(Kbar),1e-12)
    csym=mx(Cbar-Cbar.T)/max(mx(Cbar),1e-12)
    need(ksym<1e-12 and csym<1e-12,"matrix symmetry")
    lam,U=linalg.eigh((Kbar+Kbar.T)*.5,driver="evd");need(np.min(lam)>0,"rest spectrum positive")
    omega=np.sqrt(lam);orth=mx(U.T@U-np.eye(len(f)));res=mx(Kbar@U-U*lam)/max(mx(Kbar),1e-12)
    Cmodal=U.T@Cbar@U; cdiag=np.diag(Cmodal);off=Cmodal-np.diag(cdiag)
    cmin=float(linalg.eigvalsh((Cbar+Cbar.T)*.5,subset_by_index=[0,0])[0]);need(cmin>=-1e-8,"nonnegative physical damping")
    out=dict(scope="small-strain rest-linearized modal diagnostic; nonlinear modes/physical calibration not claimed",
        free_dofs=len(f),independent_material_tangent_rel=ce,Ksym=ksym,Csym=csym,orthogonality_max=orth,eigen_residual_rel=res,C_min_eigen=cmin,C_modal_off_diagonal_frobenius_ratio=float(np.linalg.norm(off)/np.linalg.norm(Cmodal)),frequency_hz_quantiles=dict(zip(("min","p25","median","p75","p90","max"),np.quantile(omega/(2*np.pi),[0,.25,.5,.75,.90,1]).tolist())),cases=[])
    for hz in (20,30,60,120):
        d=C/("pilot60" if hz==60 else f"rate{hz}")
        if not (d/"summary.json").exists():continue
        s=json.loads((d/"summary.json").read_bytes())
        for rec in s["files"]:
            r=json.loads((d/rec["report"]).read_bytes());tp=d/rec["trace"];need(file_sha(tp)==rec["trace_sha256"],"raw trace pin")
            if not r["numerical_completed"]:continue
            with np.load(tp,allow_pickle=False) as z:
                q=z["positions"];v=z["velocities"]
                need(arrsha(q[0])==QSHA and arrsha(v[0])==VSHA,"same exact release")
            take=np.arange(121)*(hz//10);q=q[take];v=v[take]
            Q=((q-p.X).reshape(len(q),-1)[:,f]*w)@U
            V=(v.reshape(len(v),-1)[:,f]*w)@U
            E=.5*(V*V+Q*Q*lam);Et=E.sum(axis=1);Kine=.5*V*V
            upper=omega/hz>np.pi;phase=omega/hz>1
            def frac(x,sel):
                num=x[:,sel].sum(axis=1);den=x.sum(axis=1)
                return np.divide(num,den,out=np.zeros_like(num),where=den>0)
            a=frac(E,upper);b=frac(Kine,upper);c=frac(E,phase)
            out["cases"].append(dict(method=rec["method"],rate_hz=hz,trace_sha256=rec["trace_sha256"],
                unresolved_count=int(upper.sum()),omegah_gt_one_count=int(phase.sum()),initial_linear_energy_J=float(Et[0]),terminal_linear_energy_J=float(Et[-1]),
                unresolved_energy_fraction_initial=float(a[0]),unresolved_energy_fraction_terminal=float(a[-1]),
                unresolved_kinetic_fraction_terminal=float(b[-1]),omegah_gt_one_energy_fraction_initial=float(c[0]),omegah_gt_one_energy_fraction_terminal=float(c[-1]),
                unresolved_energy_abs_terminal_J=float(E[-1,upper].sum()),resolved_energy_abs_terminal_J=float(E[-1,~upper].sum()),
                initial_damping_power_W=float(V[0]@Cmodal@V[0]),terminal_damping_power_W=float(V[-1]@Cmodal@V[-1])))
    print(json.dumps(out,indent=2,allow_nan=False))
if __name__=="__main__":main()

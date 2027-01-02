"""Feed authenticated N4 geometry and independent raw gradient/HVP controls to C++.
No solver import, no Python physics trajectory rerun, no data changes.
Compile: g++ -O2 -std=c++17 -Wall -Wextra -Werror -pedantic curved_n4_cpu.cpp -o curved_n4_cpu
Run: python audit_curved_n4_cpu.py --exe ./curved_n4_cpu --mesh fixture-4.json --trace n4-positions.npz
"""
import argparse, hashlib, json, struct, subprocess, sys
from pathlib import Path
import numpy as np
MESH_SHA="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
TRACE_SHA="9eccfaf24b7373db3e032468b3c85d86c06ac8e25f97a33c03136f5e7ad9083e"
N,T,NC=405,1536,81
DT=1/60
MU=700.
LAM=35000.-2*MU/3
LAG=.012
VISC=MU*LAG/DT
RHO=1000.
TOL=1e-6*MU*.065**2

def need(ok,msg):
    if not bool(ok):raise ValueError(msg)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def binary(a,dtype):
    x=np.asarray(a,dtype=dtype)
    need(np.all(np.isfinite(x)),"nonfinite input")
    return x.tobytes(order="C")
def packet(mesh,trace):
    need(sha(mesh)==MESH_SHA and sha(trace)==TRACE_SHA,"exact source fixture and raw trace required")
    data=json.loads(mesh.read_bytes());X=np.asarray(data["v"],float);t=np.asarray(data["tets"],np.int64);cap=np.asarray(data["cap"],np.int64)
    need(X.shape==(N,3) and t.shape==(T,4) and cap.shape==(NC,),"pinned topology")
    free=np.ones((N,3),bool);free[cap]=False
    D=np.stack([X[t[:,k]]-X[t[:,0]] for k in (1,2,3)],axis=2)
    V=np.linalg.det(D)/6;need(np.all(V>0),"positive rest tets")
    inv=np.linalg.inv(D)
    G=np.concatenate([-inv.sum(axis=1,keepdims=True),inv],axis=1)
    mass=np.zeros(N)
    for k in range(4):np.add.at(mass,t[:,k],V*RHO/4)
    need(np.all(mass>0) and abs(mass.sum()-RHO*V.sum())<1e-12,"lumped mass")
    I=np.eye(3)
    def kin(q):return np.einsum("tki,tkj->tij",q[t],G)
    def dev(C):return C-np.trace(C,axis1=1,axis2=2)[:,None,None]*I/3
    def scatter(P):
        local=np.einsum("tij,tkj,t->tki",P,G,V)
        g=np.zeros((N,3))
        for k in range(4):np.add.at(g,t[:,k],local[:,k])
        return g
    cases=[("nh_lean",1),("nh_lean",3),("nh_lean",30),("nh_lean",120),
           ("nh_inverted",1),("nh_inverted",30),("nh_inverted",120)]
    parts=[struct.pack("<5I",0x4e344645,N,T,NC,len(cases)),binary(X,"<f8"),binary(t,"<u4"),binary(cap,"<u4")]
    rng=np.random.default_rng(621)
    raw_control_res=[]
    with np.load(trace,allow_pickle=False) as z:
        meta=json.loads(z["metadata_json_utf8"].tobytes())
        need(meta["mesh_sha256"]==MESH_SHA and meta["dt"]==DT and meta["mu_Pa"]==MU and meta["bulk_Pa"]==35000. and meta["rho"]==RHO and meta["viscosity_lag_s"]==LAG,"trace metadata")
        need(np.array_equal(z["rest_positions"],X),"exact rest trace")
        for tag,(key,step) in enumerate(cases,1):
            frames=z[key+"_positions"]
            need(frames.shape==(120,N,3) and frames.dtype.str=="<f8" and meta["cases"][key]["accepted"] is True,"raw accepted frames")
            need(np.array_equal(z[key+"_steps"],np.arange(1,121)),"raw step sequence")
            gravity=np.asarray(meta["cases"][key]["gravity_m_s2"],float)
            need(np.array_equal(gravity,[9.81,0.,0.] if key=="nh_lean" else [0.,0.,9.81]),"body load")
            q=frames[step-1];prev=X if step==1 else frames[step-2]
            older=X if step<=2 else frames[step-3]
            vel=np.zeros_like(X) if step==1 else (prev-older)/DT
            need(np.array_equal(q[cap],X[cap]) and np.all(q[:,2]>=0),"actual fixed cap/halfspace")
            F=kin(q);Fp=kin(prev);J=np.linalg.det(F);need(np.all(J>.05),"strict determinant")
            invT=np.linalg.inv(F).transpose(0,2,1);logJ=np.log(J);bb=LAM*logJ-MU
            dc=dev(F.transpose(0,2,1)@F)-dev(Fp.transpose(0,2,1)@Fp)
            P=MU*F+bb[:,None,None]*invT+VISC*F@dc
            g=scatter(P)+mass[:,None]/DT**2*(q-(prev+DT*vel))-mass[:,None]*gravity
            need(np.max(np.abs(g[free]))<TOL and abs(V@J/V.sum()-1.)<=.03,"raw strict stationarity/volume")
            raw_control_res.append(float(np.max(np.abs(g[free]))))
            # Explicit 4th-order material tensor, independent of C++ differential/HVP implementation.
            C=MU*np.einsum("ij,AB->iAjB",I,I)[None]+LAM*np.einsum("tiA,tjB->tiAjB",invT,invT)-bb[:,None,None,None,None]*np.einsum("tiB,tjA->tiAjB",invT,invT)
            FF=F@F.transpose(0,2,1)
            C+=VISC*(np.einsum("ij,tBA->tiAjB",I,dc)+np.einsum("tiB,tjA->tiAjB",F,F)+np.einsum("AB,tij->tiAjB",I,FF)-(2/3)*np.einsum("tiA,tjB->tiAjB",F,F))
            d=np.zeros_like(X);d[free]=rng.normal(size=np.count_nonzero(free));d/=np.linalg.norm(d)
            dF=kin(d);dP=np.einsum("tiAjB,tjB->tiA",C,dF)
            hvp=scatter(dP)+mass[:,None]/DT**2*d
            parts.extend([struct.pack("<I",tag),binary(q,"<f8"),binary(prev,"<f8"),binary(vel,"<f8"),binary(gravity,"<f8"),binary(g,"<f8"),binary(d,"<f8"),binary(hvp,"<f8"),struct.pack("<2d",float(J.min()),float(V@J/V.sum()))])
        parts.append(struct.pack("<I",2))
        for tag,key in enumerate(("nh_lean","nh_inverted"),1):
            frames=z[key+"_positions"]
            gravity=np.asarray(meta["cases"][key]["gravity_m_s2"],float)
            parts.extend([struct.pack("<2I",tag,120),binary(gravity,"<f8"),binary(frames,"<f8")])
    return b"".join(parts),cases,raw_control_res

def independent_trajectory(mesh,trace,rows,ends):
    data=json.loads(mesh.read_bytes());X=np.asarray(data["v"],float);t=np.asarray(data["tets"],np.int64);cap=np.asarray(data["cap"],np.int64)
    free=np.ones((N,3),bool);free[cap]=False
    D=np.stack([X[t[:,k]]-X[t[:,0]] for k in (1,2,3)],axis=2)
    V=np.linalg.det(D)/6;inv=np.linalg.inv(D);G=np.concatenate([-inv.sum(axis=1,keepdims=True),inv],axis=1)
    mass=np.zeros(N)
    for k in range(4):np.add.at(mass,t[:,k],V*RHO/4)
    I=np.eye(3)
    def kin(q):return np.einsum("tki,tkj->tij",q[t],G)
    def dev(C):return C-np.trace(C,axis1=1,axis2=2)[:,None,None]*I/3
    report={};raw={"rest_positions":X}
    with np.load(trace,allow_pickle=False) as z:
        for tag,key in enumerate(("nh_lean","nh_inverted"),1):
            rr=[r for r in rows if r["case"]==tag];end=ends[tag]
            need(end["completed"]==len(rr) and end["accepted"]==(len(rr)==120),"actual accepted prefix")
            need([r["frame"] for r in rr]==list(range(1,len(rr)+1)),"contiguous retained prefix")
            q0=X.copy();v0=np.zeros_like(X);r0=X;ref=z[key+"_positions"]
            gravity=np.array([9.81,0.,0.] if tag==1 else [0.,0.,9.81])
            maxq=maxv=maxg=max_report_difference=max_volume=0.;minJ=float("inf")
            allq=[];allv=[]
            for k,r in enumerate(rr):
                q=np.asarray(r["q"],float).reshape(N,3);v=np.asarray(r["v"],float).reshape(N,3)
                need(np.all(np.isfinite(q)) and np.all(np.isfinite(v)),"finite raw native states")
                need(np.array_equal(q[cap],X[cap]) and np.array_equal(v[cap],np.zeros((NC,3))) and np.all(q[:,2]>=0),"fixed cap and halfspace")
                need(np.array_equal(v,(q-q0)/DT),"exact accepted velocity update")
                F=kin(q);Fp=kin(q0);J=np.linalg.det(F);invt=np.linalg.inv(F).transpose(0,2,1)
                dc=dev(F.transpose(0,2,1)@F)-dev(Fp.transpose(0,2,1)@Fp)
                P=MU*F+(LAM*np.log(J)-MU)[:,None,None]*invt+VISC*F@dc
                local=np.einsum("tij,tkj,t->tki",P,G,V);g=np.zeros((N,3))
                for a in range(4):np.add.at(g,t[:,a],local[:,a])
                g+=mass[:,None]/DT**2*(q-(q0+DT*v0))-mass[:,None]*gravity
                resid=float(np.max(np.abs(g[free])));vr=float(V@J/V.sum());j=float(J.min())
                pe=float(np.linalg.norm(q-ref[k],axis=1).max());ve=float(np.linalg.norm(v-(ref[k]-r0)/DT,axis=1).max())
                need(resid<TOL and j>.05 and abs(vr-1)<=.03 and pe<2e-6 and ve<2e-4,"independent strict native-state gates")
                discrepancy=max(abs(resid-r["residual_N"]),abs(vr-r["volume_ratio"]),abs(j-r["min_J"]),abs(pe-r["position_error_m"]),abs(ve-r["velocity_error_m_s"]))
                need(discrepancy<1e-9,"native report vs independent recomputation")
                maxq=max(maxq,pe);maxv=max(maxv,ve);maxg=max(maxg,resid);max_report_difference=max(max_report_difference,discrepancy);minJ=min(minJ,j);max_volume=max(max_volume,abs(vr-1))
                allq.append(q);allv.append(v);q0=q;v0=v;r0=ref[k]
            raw[key+"_positions"]=np.asarray(allq,float).reshape(-1,N,3);raw[key+"_velocities"]=np.asarray(allv,float).reshape(-1,N,3)
            raw[key+"_steps"]=np.arange(1,len(rr)+1,dtype="<i8")
            report[key]=dict(completed=len(rr),accepted=end["accepted"],max_position_error_m=maxq,max_velocity_error_m_s=maxv,max_independent_residual_N=maxg,min_J=minJ if rr else None,max_volume_error=max_volume,max_report_discrepancy=max_report_difference,total_newton=sum(rs["newton"] for rs in rr),total_pcg=sum(rs["pcg"] for rs in rr),max_frame_pcg=max([rs["pcg"] for rs in rr],default=0),total_backtracks=sum(rs["backtracks"] for rs in rr))
    return report,raw
def main():
    p=argparse.ArgumentParser();p.add_argument("--exe",type=Path);p.add_argument("--mesh",required=True,type=Path);p.add_argument("--trace",required=True,type=Path);p.add_argument("--controls-only",action="store_true");p.add_argument("--raw-out",type=Path);a=p.parse_args()
    try:
        buf,cases,res=packet(a.mesh,a.trace)
        if a.controls_only:
            need(a.exe is None and a.raw_out is None,"controls only no executable/output")
            print(json.dumps(dict(mode="independent_packet_only_no_cpp_execution",fixture_sha256=MESH_SHA,trace_sha256=TRACE_SHA,control_frames=cases,control_max_residual_N=max(res),packet_bytes=len(buf),packet_sha256=hashlib.sha256(buf).hexdigest())))
        else:
            need(a.exe is not None,"compiled C++ executable required")
            r=subprocess.run([str(a.exe.resolve())],input=buf,capture_output=True,check=False,timeout=1800)
            receipts=[json.loads(line) for line in r.stdout.splitlines()]
            need(receipts and r.returncode in (0,2),"standalone prerequisite refusal: "+r.stderr.decode(errors="replace"))
            out=receipts[0];need(out["passed"] is True and out["mode"]=="native_curved_cpu_standalone_not_engine" and out["replayed_frames"]==len(cases),"actual C++ receipt")
            rows=[x for x in receipts[1:] if x["kind"]=="trajectory_frame"]
            endlist=[x for x in receipts[1:] if x["kind"]=="trajectory_end"];ends={x["case"]:x for x in endlist}
            need(len(endlist)==2 and set(ends)=={1,2} and len(rows)+len(endlist)==len(receipts)-1,"complete native receipt layout")
            need(all(x["case"] in ends for x in rows),"known native case")
            report,raw=independent_trajectory(a.mesh,a.trace,rows,ends)
            accepted=all(x["accepted"] for x in report.values())
            need(accepted==(r.returncode==0),"process status matches actual prefixes")
            out.update(passed=accepted,trajectories=report,refusal=r.stderr.decode(errors="replace"),one_step_passed=True)
            if a.raw_out is not None:
                raw["metadata_json_utf8"]=np.frombuffer(json.dumps(dict(mode="native_curved_cpu_standalone_not_engine",fixture_sha256=MESH_SHA,trace_sha256=TRACE_SHA,trajectories=report,dt=DT)).encode(),dtype=np.uint8)
                with a.raw_out.open("xb") as f:np.savez_compressed(f,**raw)
                out["raw_sha256"]=sha(a.raw_out)
            out.update(fixture_sha256=MESH_SHA,trace_sha256=TRACE_SHA,control_frames=cases,control_max_residual_N=max(res),packet_bytes=len(buf),packet_sha256=hashlib.sha256(buf).hexdigest())
            print(json.dumps(out,indent=2,allow_nan=False))
            return 0 if accepted else 2
        return 0
    except Exception as e:
        print(json.dumps(dict(mode="curved_n4_harness_refused",passed=False,reason=str(e))))
        return 1
if __name__=="__main__":raise SystemExit(main())

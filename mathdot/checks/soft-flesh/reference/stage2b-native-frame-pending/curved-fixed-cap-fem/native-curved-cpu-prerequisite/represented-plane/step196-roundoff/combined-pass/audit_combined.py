"""Feed authenticated N4 geometry and independent raw gradient/HVP controls to C++.
No solver import, no Python physics trajectory rerun, no data changes.
Compile: g++ -O2 -std=c++17 -Wall -Wextra -Werror -pedantic curved_n4_cpu.cpp -o curved_n4_cpu
Run: python audit_curved_n4_cpu.py --exe ./curved_n4_cpu --mesh fixture-4.json --trace n4-positions.npz
"""
import argparse, hashlib, json, struct, subprocess, sys
from pathlib import Path
import numpy as np
MESH_SHA="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
TRACE_SHA="18d67aba0ea57164f7b8e6073066bf97bdf49dafcb8c4c5fa61cd7e8e0a7a236"
SCHEDULE_SHA="b3d8545a8adc0e452b30bf1820e6462074f1f2e48749ed5b7a166224796d86b5"
PLANES=[]
THICKNESS=0.019999999552965164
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
def schedule(step):
    need(len(PLANES)==252 and 1<=step<=252,"actual measured schedule required")
    return PLANES[step-1]

class Audit:
    def __init__(self,mesh,trace):
        need(sha(mesh)==MESH_SHA and sha(trace)==TRACE_SHA,"exact source fixture and front raw trace required")
        data=json.loads(mesh.read_bytes());self.X=np.asarray(data["v"],float);self.t=np.asarray(data["tets"],np.int64);self.cap=np.asarray(data["cap"],np.int64);self.boundary=np.asarray(data["boundary"],np.int64)
        X,t,cap=self.X,self.t,self.cap
        need(X.shape==(N,3) and t.shape==(T,4) and cap.shape==(NC,) and self.boundary.shape==(512,3),"pinned geometry")
        self.free=np.ones((N,3),bool);self.free[cap]=False
        D=np.stack([X[t[:,k]]-X[t[:,0]] for k in (1,2,3)],axis=2)
        self.V=np.linalg.det(D)/6;need(np.all(self.V>0),"positive rest tets")
        inv=np.linalg.inv(D);self.G=np.concatenate([-inv.sum(axis=1,keepdims=True),inv],axis=1)
        self.mass=np.zeros(N)
        for k in range(4):np.add.at(self.mass,t[:,k],self.V*RHO/4)
        self.I=np.eye(3)
        with np.load(trace,allow_pickle=False) as z:
            meta=json.loads(z["metadata_json_utf8"].tobytes())
            need(meta["mesh_sha256"]==MESH_SHA and meta["dt"]==DT and meta["mu_Pa"]==MU and meta["bulk_Pa"]==35000. and meta["rho"]==RHO and meta["viscosity_lag_s"]==LAG and meta["plate_thickness_m"]==THICKNESS and meta["represented_plane_schedule_sha256"]==SCHEDULE_SHA and meta["incremental_gravity_m_s2"]==[0.,0.,0.] and meta["accepted"] and meta["completed"]==252,"exact metadata")
            need(np.array_equal(z["rest_positions"],X) and np.array_equal(z["steps"],np.arange(1,253)),"actual trace geometry/sequence")
            self.frames=z["positions"];self.planes=z["plate_bottom_z_m"];self.rows=meta["per_frame_diagnostics"]
            need(self.frames.shape==(252,N,3) and np.array_equal(self.planes,[schedule(i) for i in range(1,253)]),"exact original plate schedule")
    def kin(self,q):return np.einsum("tki,tkj->tij",q[self.t],self.G)
    def dev(self,C):return C-np.trace(C,axis1=1,axis2=2)[:,None,None]*self.I/3
    def scatter(self,P):
        local=np.einsum("tij,tkj,t->tki",P,self.G,self.V);g=np.zeros((N,3))
        for k in range(4):np.add.at(g,self.t[:,k],local[:,k])
        return g
    def state(self,q,x,v,plane,d=None):
        need(np.all(np.isfinite(q)) and np.array_equal(q[self.cap],self.X[self.cap]) and np.all(np.abs(q[:,:2])<.125) and np.all(q[:,2]>=0) and np.all(q[:,2]<=plane),"exact finite plate/holder/cap")
        F=self.kin(q);Fp=self.kin(x);J=np.linalg.det(F);need(np.all(J>.05),"determinant")
        invT=np.linalg.inv(F).transpose(0,2,1);bb=LAM*np.log(J)-MU
        dc=self.dev(F.transpose(0,2,1)@F)-self.dev(Fp.transpose(0,2,1)@Fp)
        P=MU*F+bb[:,None,None]*invT+VISC*F@dc
        g=self.scatter(P)+self.mass[:,None]/DT**2*(q-(x+DT*v))
        low=(q[:,2]==0)&self.free[:,2];high=(q[:,2]==plane)&self.free[:,2]
        need(np.all(np.isin(np.flatnonzero(low|high),self.boundary)),"noncap contacts must be boundary")
        up=high&(g[:,2]<0);down=low&(g[:,2]>0)
        pg=g.copy();pg[up|down,2]=0
        resid=float(np.max(np.abs(pg[self.free])));vr=float(self.V@J/self.V.sum());j=float(J.min())
        upper=-float(g[up,2].sum());lower=float(g[down,2].sum())
        comp=float(max(np.abs(g[up,2]*(plane-q[up,2])).max(initial=0),np.abs(g[down,2]*q[down,2]).max(initial=0)))
        need(resid<TOL and abs(vr-1.)<=.03 and comp<1e-8*MU*.065**3,"strict projected stationarity/volume/complementarity")
        result=dict(residual_N=resid,upper_force_N=upper,lower_force_N=lower,comp_J=comp,touch=int(high.sum()),loaded=int(up.sum()),min_J=j,volume_ratio=vr)
        # Contact patch exact represented plane equality and projected face area.
        tris=q[self.boundary];hit=np.all(tris[:,:,2]==plane,axis=1);xy=tris[hit,:,:2]
        cross=(xy[:,1,0]-xy[:,0,0])*(xy[:,2,1]-xy[:,0,1])-(xy[:,1,1]-xy[:,0,1])*(xy[:,2,0]-xy[:,0,0])
        result["contact_area_m2"]=float(.5*np.abs(cross).sum())
        result["area_faces"]=int(np.count_nonzero(cross))
        if d is None:return result,g,None
        I=self.I
        C=MU*np.einsum("ij,AB->iAjB",I,I)[None]+LAM*np.einsum("tiA,tjB->tiAjB",invT,invT)-bb[:,None,None,None,None]*np.einsum("tiB,tjA->tiAjB",invT,invT)
        FF=F@F.transpose(0,2,1)
        C+=VISC*(np.einsum("ij,tBA->tiAjB",I,dc)+np.einsum("tiB,tjA->tiAjB",F,F)+np.einsum("AB,tij->tiAjB",I,FF)-(2/3)*np.einsum("tiA,tjB->tiAjB",F,F))
        h=self.scatter(np.einsum("tiAjB,tjB->tiA",C,self.kin(d)))+self.mass[:,None]/DT**2*d
        return result,g,h
    def packet(self):
        cases=[1,36,47,80,123,180,206,252];steps=252
        parts=[struct.pack("<6I",0x4e344650,N,T,NC,len(cases),steps),binary(self.X,"<f8"),binary(self.t,"<u4"),binary(self.cap,"<u4"),binary(self.boundary,"<u4")]
        rng=np.random.default_rng(1604)
        stats=[]
        for s in cases:
            q=self.frames[s-1];x=self.X if s==1 else self.frames[s-2]
            older=self.X if s<=2 else self.frames[s-3];v=np.zeros_like(x) if s==1 else (x-older)/DT;plane=self.planes[s-1]
            d=np.zeros_like(q);d[self.free]=rng.normal(size=np.count_nonzero(self.free));d/=np.linalg.norm(d)
            r,g,h=self.state(q,x,v,plane,d);stats.append(r)
            ref=self.rows[s-1]
            need(abs(r["upper_force_N"]-ref["upper_force_N"])<1e-9 and r["touch"]==ref["upper_bound_vertices"] and r["loaded"]==ref["upper_loaded_vertices"] and abs(r["contact_area_m2"]-ref["exact_plane_contact"]["projected_area_m2"])<1e-15,"raw contact reference control")
            parts.extend([struct.pack("<Id",s,plane),binary(q,"<f8"),binary(x,"<f8"),binary(v,"<f8"),binary(g,"<f8"),binary(d,"<f8"),binary(h,"<f8"),struct.pack("<4d2I",r["min_J"],r["volume_ratio"],r["upper_force_N"],r["lower_force_N"],r["touch"],r["loaded"])])
        for s in range(steps):
            ref=self.rows[s];parts.extend([struct.pack("<2d2I",self.planes[s],ref["upper_force_N"],ref["upper_bound_vertices"],ref["upper_loaded_vertices"]),binary(self.frames[s],"<f8")])
        return b"".join(parts),cases,stats
    def audit(self,rows,end):
        need(end["completed"]==len(rows) and end["accepted"]==(len(rows)==252) and [r["frame"] for r in rows]==list(range(1,len(rows)+1)),"retained contiguous prefix")
        x=self.X;v=np.zeros_like(x);refprev=self.X;qs=[];vs=[];maxg=maxpe=maxve=maxreact=maxvol=maxarea=0.;minJ=1e9;maxload=0;totalpcg=0;release_retries=[];stable_retries=[];combined_retries=[]
        for s,row in enumerate(rows):
            q=np.asarray(row["q"],float).reshape(N,3);vel=np.asarray(row["v"],float).reshape(N,3);plane=self.planes[s]
            need(row["plane"]==plane and np.array_equal(vel,(q-x)/DT),"actual schedule/velocity")
            r,_,_=self.state(q,x,v,plane)
            for k in ("residual_N","upper_force_N","lower_force_N","comp_J","min_J","volume_ratio"):need(abs(r[k]-row[k])<1e-9,"independent report "+k)
            need(r["touch"]==row["touch"] and r["loaded"]==row["loaded"],"exact contact count")
            pe=float(np.linalg.norm(q-self.frames[s],axis=1).max());ve=float(np.linalg.norm(vel-(self.frames[s]-refprev)/DT,axis=1).max())
            re=abs(r["upper_force_N"]-self.rows[s]["upper_force_N"])
            need(pe<2e-6 and ve<2e-4 and re<1e-4 and r["touch"]==self.rows[s]["upper_bound_vertices"] and r["loaded"]==self.rows[s]["upper_loaded_vertices"],"independent reference comparison")
            maxpe=max(maxpe,pe);maxve=max(maxve,ve);maxg=max(maxg,r["residual_N"]);maxreact=max(maxreact,re);maxvol=max(maxvol,abs(r["volume_ratio"]-1));minJ=min(minJ,r["min_J"]);maxarea=max(maxarea,r["contact_area_m2"]);maxload=max(maxload,r["loaded"]);totalpcg+=row["pcg"]
            if row["release_warm_start_retry"]:
                need(s>0 and plane>self.planes[s-1] and plane-self.planes[s-1]<=.1*min(np.linalg.norm(self.X[self.t[:,i]]-self.X[self.t[:,j]],axis=1).min() for i in range(4) for j in range(i+1,4)) and rows[s-1]["loaded"]>0,"true release retry gate");release_retries.append(s+1)
            if row["stable_cap_then_warm_retry"]:
                need(row["retry_reason"]=="original_line_search_refusal_then_stable_Newton_cap_then_prior_active_warm" and row["release_warm_start_retry"] and s>0 and rows[s-1]["upper_force_N"]>0,"combined retry provenance")
                # Prior frame's loaded positive multipliers were independently
                # recomputed when it was audited; warm retry also passed the
                # exact outward plane and previous load guard above.
                combined_retries.append(s+1)
            else:need(row["retry_reason"]=="ordinary_existing_route","unrecognized retry route")
            ev=row["stable_events"]
            need(bool(ev)==bool(row["stable_line_search_retry"]),"stable retry must contain actual events")
            if ev:
                for e in ev:
                    need(0<=e["iteration"]<40 and e["ties"]>=1 and 0<e["alpha"]<1 and 0<e["delta_m"]<=e["coordinate_limit_m"] and abs(e["direct_difference_J"])<=8*e["energy_ulp_J"],"tiny exact event guard")
                    need(e["directional_J"]<0 and e["reserve_J"]>=0 and e["strict_rhs_J"]<=1e-4*e["directional_J"] and e["stable_difference_J"]+e["reserve_J"]<=e["strict_rhs_J"],"unchanged strict Armijo")
                    guard=64*np.finfo(float).eps*max(1.,e["condition_inf"])
                    need(np.isfinite(guard) and guard<1e-6 and e["inverse_residual_inf"]<=guard,"inverse conditioning")
                stable_retries.append(dict(frame=s+1,events=ev))
            qs.append(q);vs.append(vel);x=q;v=vel;refprev=self.frames[s]
        out=dict(completed=len(rows),accepted=end["accepted"],max_position_error_m=maxpe,max_velocity_error_m_s=maxve,max_independent_residual_N=maxg,max_reaction_error_N=maxreact,max_volume_error=maxvol,min_J=minJ if rows else None,max_area_m2=maxarea,max_loaded_nodes=maxload,total_pcg=totalpcg,release_warm_start_retries=release_retries,stable_line_search_retries=stable_retries,stable_cap_then_warm_retries=combined_retries)
        return out,dict(rest_positions=self.X,positions=np.asarray(qs).reshape(-1,N,3),velocities=np.asarray(vs).reshape(-1,N,3),steps=np.arange(1,len(rows)+1,dtype="<i8"),plate_bottom_z_m=self.planes[:len(rows)])
def main():
    p=argparse.ArgumentParser();p.add_argument("--exe",type=Path);p.add_argument("--mesh",required=True,type=Path);p.add_argument("--trace",required=True,type=Path);p.add_argument("--raw-out",type=Path);p.add_argument("--controls-only",action="store_true");p.add_argument("--schedule",type=Path,required=True);p.add_argument("--old-prefix",type=Path);a=p.parse_args()
    need(sha(a.schedule)==SCHEDULE_SHA,"exact measured schedule file")
    rows=json.loads(a.schedule.read_bytes())["rows"];need(len(rows)==252 and [r["step"] for r in rows]==list(range(1,253)),"measured schedule sequence")
    PLANES.extend(r["exact_difference_of_represented_components_m"] for r in rows)
    try:
        audit=Audit(a.mesh,a.trace);packet,cases,stats=audit.packet()
        out=dict(mode="front_independent_packet_only_not_native",fixture_sha256=MESH_SHA,trace_sha256=TRACE_SHA,controls=cases,control_stats=stats,packet_bytes=len(packet),packet_sha256=hashlib.sha256(packet).hexdigest())
        if a.controls_only:need(a.exe is None and a.raw_out is None,"controls-only no output");print(json.dumps(out));return 0
        need(a.exe is not None,"executable")
        r=subprocess.run([str(a.exe.resolve())],input=packet,capture_output=True,check=False,timeout=1800)
        rr=[json.loads(line) for line in r.stdout.splitlines()]
        need(r.returncode in (0,2) and len(rr)>=2 and rr[0]["kind"]=="front_controls" and rr[0]["passed"] and rr[-1]["kind"]=="front_end","native control refusal "+r.stderr.decode(errors="replace"))
        report,raw=audit.audit(rr[1:-1],rr[-1]);need(report["accepted"]==(r.returncode==0),"native status")
        need(a.old_prefix is not None and sha(a.old_prefix)=="37480df49beed3bd87b4287634f42d41b74b393ff89f6454c5ca435dbe37ad3c","exact retained measured old prefix")
        with np.load(a.old_prefix,allow_pickle=False) as previous:
            need(report["completed"]>=195,"at least old prefix accepted")
            for key in ("positions","velocities","steps","plate_bottom_z_m"):
                need(previous[key].tobytes()==raw[key][:195].tobytes(),"byte exact previous195 "+key)
        out["old195_prefix_bitwise"]=True
        out.update(mode="standalone_Cpp_front_full_press_release_not_engine",passed=report["accepted"],native_controls=rr[0],trajectory=report,refusal=r.stderr.decode(errors="replace"))
        if a.raw_out is not None:
            raw["metadata_json_utf8"]=np.frombuffer(json.dumps(out).encode(),dtype=np.uint8)
            with a.raw_out.open("xb") as f:np.savez_compressed(f,**raw)
            out["raw_sha256"]=sha(a.raw_out)
        print(json.dumps(out,indent=2,allow_nan=False));return r.returncode
    except Exception as e:print(json.dumps(dict(passed=False,reason=str(e))));return 1
if __name__=="__main__":raise SystemExit(main())

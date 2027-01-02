#!/usr/bin/env python3
"""DIAGNOSTIC ONLY: original acceptance refused route mismatch. Continue remaining checks to isolate cause, never declare accepted. All other assertions unchanged."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
MESH="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
SCHEDULE="b3d8545a8adc0e452b30bf1820e6462074f1f2e48749ed5b7a166224796d86b5"
REF="18d67aba0ea57164f7b8e6073066bf97bdf49dafcb8c4c5fa61cd7e8e0a7a236"
N=405;DOF=1215;DT=1/60;MU=700.;LAM=35000.-2*MU/3;VISC=MU*.012/DT
QV=2*DOF*8;VB=258*12;IB=1536*4;NB=258*12
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def packet(p,claimed):
    need(sha(p)==claimed,"packet digest")
    b=p.read_bytes();need(len(b)>QV+VB+IB+NB,"packet full surface")
    q,v=np.frombuffer(b[:QV],dtype="<f8").reshape(2,N,3)
    verts=np.frombuffer(b[QV:QV+VB],dtype="<f4").reshape(258,3)
    idx=np.frombuffer(b[QV+VB:QV+VB+IB],dtype="<i4")
    normals=np.frombuffer(b[QV+VB+IB:QV+VB+IB+NB],dtype="<f4").reshape(258,3)
    return b,q.copy(),v.copy(),verts,idx,normals
def main():
    p=argparse.ArgumentParser()
    for k in ("capture","fixture","schedule","reference","out"):p.add_argument(k,type=Path)
    p.add_argument("--engine-sha",required=True)
    p.add_argument("--previous-first60",required=True,type=Path)
    p.add_argument("--standalone-full252",required=True,type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    need(sha(a.fixture)==MESH and sha(a.schedule)==SCHEDULE and sha(a.reference)==REF,"pinned fixture/schedule/reference")
    need(sha(a.previous_first60)=="60374f96d82d5d3ae7b990946d0ec8dee8f1c044e4b1fb8d8e0d529ad7557702","authenticated earlier native first60")
    need(sha(a.standalone_full252)=="d70589d1445162b67956583d14df773b30abbf1a702b16e891d1fd867ee3daaf","authenticated standalone full252")
    previous=np.load(a.previous_first60,allow_pickle=False);standalone=np.load(a.standalone_full252,allow_pickle=False)
    doc=json.loads((a.capture/"native-front252.json").read_text())
    need(doc["scope"].startswith("actual linked Mathdot CPU FEM test-only full252") and doc["engine"]["hash"]==a.engine_sha and doc["renderer"]=="forward_plus" and doc["driver"]=="vulkan" and doc["owner_tag"]==104 and doc["fixture_sha256"]==MESH and doc["frames"]==252 and doc["fps_requested"]==60,"actual linked capture identity")
    fixture=json.loads(a.fixture.read_text());skin=np.array(fixture["skin"]);cap=np.array(fixture["cap"]);t=np.array(fixture["tets"]);boundary=np.array(fixture["boundary"])
    inv=np.full(N,-1);inv[skin]=np.arange(len(skin));indices=inv[boundary[:,[0,2,1]]].flatten()
    need(np.array_equal(doc["skin_ids"],skin) and np.array_equal(doc["skin_indices"],indices),"skin mapping")
    A,B=doc["primary_identity"],doc["sibling_identity"]
    need(A["owner"]!=B["owner"] and A["mesh_id"]!=B["mesh_id"] and A["holder"]["body_rid"]!=B["holder"]["body_rid"] and A["plate"]["body_rid"]!=B["plate"]["body_rid"],"distinct fresh owner/geometry")
    b,X,v0,_,_,_=packet(a.capture/A["initial_packet"],A["initial_sha256"])
    bp,*_=packet(a.capture/B["initial_packet"],B["initial_sha256"])
    fixture_X=np.array(fixture["v"]);need(bp==b and np.max(np.abs(X-fixture_X))<=1e-15 and np.array_equal(X.astype(np.float32),fixture_X.astype(np.float32)) and np.all(v0==0),"initial byte identity")
    D=np.stack([X[t[:,k]]-X[t[:,0]] for k in (1,2,3)],axis=2);vol=np.linalg.det(D)/6
    invD=np.linalg.inv(D);G=np.concatenate([-invD.sum(axis=1,keepdims=True),invD],axis=1);mass=np.zeros(N)
    for k in range(4):np.add.at(mass,t[:,k],vol*1000/4)
    I=np.eye(3);free=np.ones((N,3),bool);free[cap]=False
    def dev(C):return C-np.trace(C,axis1=1,axis2=2)[:,None,None]*I/3
    def kin(q):return np.einsum("tki,tkj->tij",q[t],G)
    def kkt(q,x,v,plane):
        F=kin(q);Fp=kin(x);J=np.linalg.det(F)
        need(np.all(J>.05),"positive determinant")
        invT=np.linalg.inv(F).transpose(0,2,1);bb=LAM*np.log(J)-MU
        dc=dev(F.transpose(0,2,1)@F)-dev(Fp.transpose(0,2,1)@Fp)
        P=MU*F+bb[:,None,None]*invT+VISC*F@dc
        local=np.einsum("tij,tkj,t->tki",P,G,vol);g=np.zeros((N,3))
        for k in range(4):np.add.at(g,t[:,k],local[:,k])
        g+=mass[:,None]/DT**2*(q-(x+DT*v))
        low=(q[:,2]==0)&free[:,2];high=(q[:,2]==plane)&free[:,2]
        need(np.all(np.isin(np.flatnonzero(low|high),boundary)),"actual boundary contact")
        up=high&(g[:,2]<0);down=low&(g[:,2]>0);pg=g.copy();pg[up|down,2]=0
        r=float(np.max(np.abs(pg[free])));vr=float(vol@J/vol.sum())
        comp=float(max(np.abs(g[up,2]*(plane-q[up,2])).max(initial=0),np.abs(g[down,2]*q[down,2]).max(initial=0)))
        need(r<2.9575e-6 and abs(vr-1.)<=.03 and comp<1e-8*700*.065**3,"independent strict KKT")
        mask=np.zeros((N,3),dtype=int);mask[up,2]=1
        tris=q[boundary];xy=tris[np.all(tris[:,:,2]==plane,axis=1),:,:2]
        cross=(xy[:,1,0]-xy[:,0,0])*(xy[:,2,1]-xy[:,0,1])-(xy[:,1,1]-xy[:,0,1])*(xy[:,2,0]-xy[:,0,0])
        area=float(.5*np.abs(cross).sum())
        return dict(residual_N=r,min_J=float(J.min()),volume_ratio=vr,upper_force_N=-float(g[up,2].sum()),lower_force_N=float(g[down,2].sum()),complementarity_J=comp,touch=int(high.sum()),loaded=int(up.sum())),mask.flatten().tolist(),area
    schedule=json.loads(a.schedule.read_text())["rows"]
    ref=np.load(a.reference,allow_pickle=False)
    primary=doc["primary"];sibling=doc["sibling"]
    need(len(primary)==len(sibling)==252,"complete full252")
    need(A["long_double_digits"]>53 and B["long_double_digits"]==A["long_double_digits"],"stable fallback precision")
    initial_contact=dict(valid=False,loaded=0,plane_m=0.,upper_force_N=0.,positive_upper_mask=[0]*DOF)
    need(A["initial_contact"]==B["initial_contact"]==initial_contact,"initial active metadata zero")
    prior=initial_contact;warm=[];stable=[];combined=[];areas=[];max_standalone_position=0.;max_standalone_velocity=0.
    Q=[];V=[];stats=[];old=X.copy();oldv=v0.copy();max_coordinate_error=0.;max_mesh_error=0.
    for i,(r,s) in enumerate(zip(primary,sibling)):
        plane=schedule[i]["exact_difference_of_represented_components_m"]
        need(r["step"]==s["step"]==i+1 and abs(r["time_s"]-(i+1)/60)<1e-15 and r["native_plane_m"]==s["native_plane_m"]==plane and ref["plate_bottom_z_m"][i]==plane,"actual represented schedule")
        b,q,v,verts,idx,norms=packet(a.capture/r["packet"],r["sha256"])
        bp,*_=packet(a.capture/s["packet"],s["sha256"])
        need(b==bp and len(b)==r["packet_bytes"]==s["packet_bytes"],"fresh sibling complete bytes")
        need(np.all(np.isfinite(q)) and np.all(np.isfinite(v)) and np.array_equal(q[cap],X[cap]) and np.all(v[cap]==0) and np.min(q[:,2])>=0 and np.max(q[:,2])<=plane and np.max(abs(q[:,:2]))<.125,"exact physical bounds")
        need(np.max(np.abs(v-(q-old)/DT))<1e-12,"velocity map")
        need(np.array_equal(verts,q[skin].astype(np.float32)) and np.array_equal(idx,indices) and np.all(np.isfinite(norms)),"actual render geometry byte identity")
        # Normal check using outward geometry, allowance for stock normal storage.
        n=np.cross(verts[idx[2::3]]-verts[idx[0::3]],verts[idx[1::3]]-verts[idx[0::3]])
        accum=np.zeros((258,3),float)
        for j in range(3):np.add.at(accum,idx[j::3],n)
        accum/=np.linalg.norm(accum,axis=1)[:,None]
        need(np.all(np.einsum("ij,ij->i",norms,accum)>.99),"actual outward normals")
        stat,mask,area=kkt(q,old,oldv,plane);stats.append(stat);areas.append(area)
        contact=r["contact_state"]
        need(contact==s["contact_state"] and r["prior_contact_state"]==s["prior_contact_state"]==prior,"independent committed prior-active state continuity")
        need(contact["valid"] is True and contact["loaded"]==stat["loaded"] and contact["plane_m"]==plane and contact["positive_upper_mask"]==mask and abs(contact["upper_force_N"]-stat["upper_force_N"])<=1e-9,"independent positive upper multipliers")
        prior=contact
        for k in ("release_warm_start_retry","stable_line_search_retry","stable_cap_then_warm_retry","retry_reason","stable_events"):need(r[k]==s[k],"independent sibling retry metadata "+k)
        if r["release_warm_start_retry"]:warm.append(i+1)
        if r["stable_line_search_retry"]:stable.append(i+1)
        if r["stable_cap_then_warm_retry"]:combined.append(i+1)
        if r["stable_line_search_retry"]:need(len(r["stable_events"])>0,"stable route event required")
        for e in r["stable_events"]:
            need(all(np.isfinite(x) for x in e.values()),"finite stable event metadata")
            need(e["stable_difference_J"]+e["reserve_J"]<=e["strict_rhs_J"] and e["delta_m"]<=e["coordinate_limit_m"],"strict stable incremental acceptance")
        max_standalone_position=max(max_standalone_position,float(np.max(abs(q-standalone["positions"][i]))))
        max_standalone_velocity=max(max_standalone_velocity,float(np.max(abs(v-standalone["velocities"][i]))))
        for k,val in stat.items():
            tol=0 if k in ("touch","loaded") else (1e-9 if k.endswith("_N") else 1e-12)
            need(abs(val-r[k])<=tol and abs(val-s[k])<=tol,"independent native stat "+k)
        max_coordinate_error=max(max_coordinate_error,float(np.max(abs(q-ref["positions"][i]))))
        max_mesh_error=max(max_mesh_error,float(np.max(abs(verts.astype(float)-q[skin]))))
        Q.append(q);V.append(v);old,oldv=q,v
    need(max_coordinate_error<2e-6,"measured Python reference coordinate gate")
    need(np.asarray(Q)[:60].tobytes()==previous["positions"].tobytes() and np.asarray(V)[:60].tobytes()==previous["velocities"].tobytes() and previous["rest_positions"].tobytes()==X.tobytes(),"preserve actual earlier native first60 q/v exact bytes")
    need(np.array_equal(standalone["plate_bottom_z_m"],ref["plate_bottom_z_m"]),"standalone exact represented planes")
    need(max_standalone_position<2e-6,"standalone agreement under unchanged coordinate tolerance")
    original_route_match=warm==[181,182,183,184,185,186,187,188,189,193,196] and stable==[] and combined==[196]
    original_step196_match=primary[195]["retry_reason"]=="original_line_search_refusal_then_stable_Newton_cap_then_prior_active_warm"
    need(areas[119]>0 and areas[179]>0 and areas[251]==0 and stats[-1]["loaded"]==0,"physical contact press hold and release")
    need([rb["step"] for rb in doc["rollback"]]==[60,196],"both actual candidate rollbacks")
    for rb in doc["rollback"]:
        step=rb["step"];before=a.capture/f"rollback-{step:04d}-before.bin";after=a.capture/f"rollback-{step:04d}-after.bin";candidate=a.capture/f"rollback-{step:04d}-candidate-qv.bin"
        need(rb["retry_qv_bitwise_equal"] and sha(before)==rb["before_sha256"] and sha(after)==rb["after_sha256"] and before.read_bytes()==after.read_bytes()==(a.capture/primary[step-2]["packet"]).read_bytes(),"rollback exact old packet")
        need(sha(candidate)==rb["candidate_qv_sha256"] and candidate.read_bytes()==(a.capture/primary[step-1]["packet"]).read_bytes()[:QV],"discarded candidate equals retry")
        need(rb["candidate_max_q_delta_m"]>1e-5 and rb["candidate_max_v_delta_m_s"]>1e-5,"meaningful candidate")
        need(rb["before_contact"]==rb["after_contact"]==primary[step-2]["contact_state"] and rb["failed_retry_reason"]==primary[step-1]["retry_reason"] and rb["failed_stable_events"]==primary[step-1]["stable_events"],"rollback prior active metadata exact")
    if doc["mode"]=="native-render":
        from PIL import Image
        need(doc["display"].lower()!="headless" and len(doc["images"])==252,"actual displayed native PNGs")
        for i,row in enumerate(doc["images"]):
            name=f"frame_{i:04d}.png";path=a.capture/name
            need(row["filename"]==name and row["source_step"]==i+1 and row["state_packet_sha256"]==primary[i]["sha256"] and sha(path)==row["sha256"],"actual accepted frame SHA")
            with Image.open(path) as im:need(im.size==(960,540) and im.format=="PNG","actual viewport dimensions")
    else:need(not doc["images"],"check-only capture no images")
    np.savez_compressed(a.out/"actual-native-full252.npz",rest_positions=X,positions=np.asarray(Q),velocities=np.asarray(V),steps=np.arange(1,253),plate_bottom_z_m=np.array([v["exact_difference_of_represented_components_m"] for v in schedule[:252]]))
    summary=dict(scope="actual linked Mathdot CPU test-only full252, independent measured-plane KKT and byte replay",steps=252,previous_first60_bitwise_exact=True,release_warm_start_retries=warm,stable_line_search_retries=stable,stable_cap_then_warm_retries=combined,max_contact_area_m2=max(areas),max_standalone_position_error_m=max_standalone_position,max_standalone_velocity_error_m_s=max_standalone_velocity,rollback_exact=True,sibling_byte_exact=True,actual_render_frames=len(doc["images"]),max_q_error_vs_independent_reference_m=max_coordinate_error,max_mesh_upload_error_m=max_mesh_error,max_independent_residual_N=max(s["residual_N"] for s in stats),max_independent_loaded=max(s["loaded"] for s in stats),min_J=min(s["min_J"] for s in stats),max_volume_error=max(abs(s["volume_ratio"]-1.) for s in stats),actual_npz_sha256=sha(a.out/"actual-native-full252.npz"))
    summary.update(acceptance_status="HOLD_ORIGINAL_ROUTE_GATE_FAILED", original_route_gate=original_route_match, original_step196_gate=original_step196_match, original_step196_actual_reason=primary[195]["retry_reason"], diagnostic_only=True)
    (a.out/"native-front252-audit.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary))
if __name__=="__main__":main()

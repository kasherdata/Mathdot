#!/usr/bin/env python3
"""Read-only independent actual-parser-rest replay of the linked full252 refusal.

Original dyadic standalone gate remains failed; this is an additional control.
The solver receives only parser-derived q0 as its initial state. Captured
native/reference frames are independent comparison/differential controls,
never future states for the solver. No routes are hard-coded.
"""
import argparse,base64,hashlib,importlib.util,io,json,re,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
ARTIFACT_SHA="15c771a9ddd3a5ed9c2870c6fcdcb773c4bbb0838ef6b3d0883298616572f6da"
MESH_SHA="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
TRACE_SHA="18d67aba0ea57164f7b8e6073066bf97bdf49dafcb8c4c5fa61cd7e8e0a7a236"
SCHEDULE_SHA="b3d8545a8adc0e452b30bf1820e6462074f1f2e48749ed5b7a166224796d86b5"
DYADIC_SHA="d70589d1445162b67956583d14df773b30abbf1a702b16e891d1fd867ee3daaf"
AUDITOR_BLOB="a455fea81da1331772a46894ea074073e80b8b21"
BINARY_SHA="f6549f2cc9a8406ae328d2f3e6de2fc021addde1784c24e3d0bad66123e676a8"
PARSER_SOURCE="core/string/ustring.cpp@7a6fdf3f033b8e4559dc5f594b7d6ee9330c08a6; core/io/json.cpp@6663afe6685c9741d220d122f32bb91872d89449"
def need(x,msg): 
    if not bool(x):raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):return sha(p.read_bytes())
def git_blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def godot_decimal(s):
    # Independent transcription of the bounded pinned built_in_strtod arithmetic
    # for the decimal syntax actually present in this exact JSON fixture.
    m=re.fullmatch(r"([+-]?)([0-9]+)(?:\.([0-9]*))?(?:[eE]([+-]?\d+))?",s)
    need(m is not None,"unsupported fixture decimal")
    sign,I,F,exp=m.groups();F=F or "";digits=(I+F)[:18]
    frac_exp=len(I)-len(digits)+(int(exp) if exp else 0)
    if len(digits)>9:a=int(digits[:-9]);b=int(digits[-9:])
    else:a=0;b=int(digits)
    fraction=1.0e9*a+b
    exponent=abs(frac_exp);need(exponent<=511,"fixture exponent")
    powers=(10.,100.,1e4,1e8,1e16,1e32,1e64,1e128,1e256);scale=1.;i=0
    while exponent:
        if exponent&1:scale*=powers[i]
        exponent>>=1;i+=1
    fraction=fraction/scale if frac_exp<0 else fraction*scale
    return -fraction if sign=="-" else fraction
def routes(rows,key="frame"):
    return dict(release=[r[key] for r in rows if r["release_warm_start_retry"]],stable=[r[key] for r in rows if r["stable_line_search_retry"]],combined=[r[key] for r in rows if r["stable_cap_then_warm_retry"]])
def main():
    p=argparse.ArgumentParser()
    for k in ("artifact","mesh","reference","schedule","dyadic","audit-module","exe","old-native-dir"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--raw-out",type=Path);p.add_argument("--serve-raw",action="store_true");a=p.parse_args()
    need(not(a.raw_out and a.serve_raw),"one output mode")
    for path,expected in ((a.artifact,ARTIFACT_SHA),(a.mesh,MESH_SHA),(a.reference,TRACE_SHA),(a.schedule,SCHEDULE_SHA),(a.dyadic,DYADIC_SHA),(a.exe,BINARY_SHA)):need(fsha(path)==expected,"exact "+str(path))
    need(git_blob(a.audit_module.read_bytes())==AUDITOR_BLOB,"exact independent auditor")
    spec=importlib.util.spec_from_file_location("pinned_audit",a.audit_module);h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
    h.PLANES.extend(r["exact_difference_of_represented_components_m"] for r in json.loads(a.schedule.read_bytes())["rows"])
    A=h.Audit(a.mesh,a.reference)
    fixture=a.mesh.read_text();dyadic_rest=np.array(json.loads(fixture)["v"],dtype="<f8")
    rest=np.array(json.loads(fixture,parse_float=godot_decimal)["v"],dtype="<f8")
    need(rest.shape==(405,3) and np.array_equal(rest.astype("<f4"),dyadic_rest.astype("<f4")) and not np.array_equal(rest,dyadic_rest),"actual parser rest distinct only binary64")
    root="native-curved-full252/capture/"
    olddoc=json.loads((a.old_native_dir/"native-front60.json").read_bytes())
    with zipfile.ZipFile(a.artifact) as z:
        doc=json.loads(z.read(root+"native-front252.json"))
        initial=z.read(root+doc["primary_identity"]["initial_packet"])
        native_rest=np.frombuffer(initial[:9720],"<f8").reshape(405,3)
        need(rest.tobytes()==native_rest.tobytes(),"every parser-derived rest coordinate must match actual capture")
        need(np.all(np.frombuffer(initial[9720:19440],"<f8")==0),"initial zero velocity")
        q=[];v=[];old_pass=0
        for i,row in enumerate(doc["primary"]):
            data=z.read(root+row["packet"]);sib=z.read(root+doc["sibling"][i]["packet"])
            need(sha(data)==row["sha256"] and data==sib,"actual primary/sibling raw packet")
            q.append(np.frombuffer(data[:9720],"<f8").reshape(405,3));v.append(np.frombuffer(data[9720:19440],"<f8").reshape(405,3))
            if i<60:
                oldrow=olddoc["primary"][i];olddata=(a.old_native_dir/oldrow["packet"]).read_bytes()
                need(sha(olddata)==oldrow["sha256"] and olddata==data,"previous actual linked full packet prefix")
                old_pass+=1
        for row in doc["rollback"]:need(row["before_sha256"]==row["after_sha256"] and row["before_contact"]==row["after_contact"] and row["retry_qv_bitwise_equal"],"actual rollback")
    q=np.array(q);v=np.array(v)
    need(q.shape==v.shape==(252,405,3) and old_pass==60,"complete linked raw trajectories")
    # Recompute all mechanics using independently parser-derived rest, not
    # dyadic Python JSON and not an initial state copied from the native capture.
    A.X=rest;tets=A.t
    D=np.stack([rest[tets[:,k]]-rest[tets[:,0]] for k in (1,2,3)],axis=2)
    A.V=np.linalg.det(D)/6;inv=np.linalg.inv(D);A.G=np.concatenate([-inv.sum(axis=1,keepdims=True),inv],axis=1)
    A.mass=np.zeros(405)
    for k in range(4):np.add.at(A.mass,tets[:,k],A.V*1000/4)
    minedge=min(np.linalg.norm(rest[tets[:,i]]-rest[tets[:,j]],axis=1).min() for i in range(4) for j in range(i+1,4))
    px=rest;pvel=np.zeros_like(rest);refprev=dyadic_rest;oldcontact=doc["primary_identity"]["initial_contact"]
    maxres=maxq=maxv=maxreaction=maxreport=maxvol=maxarea=maxforce=0.;minJ=1e9;maxloaded=0;minmargin=1e9;control_rows=[]
    for i,row in enumerate(doc["primary"]):
        plane=row["native_plane_m"];need(np.array_equal(v[i],(q[i]-px)/h.DT) and plane==A.planes[i],"actual measured schedule/velocity")
        st,g,_=A.state(q[i],px,pvel,plane)
        for key,source in (("residual_N","residual_N"),("upper_force_N","upper_force_N"),("lower_force_N","lower_force_N"),("comp_J","complementarity_J"),("min_J","min_J"),("volume_ratio","volume_ratio")):
            e=abs(st[key]-row[source]);maxreport=max(maxreport,e);need(e<1e-9,"independent reported physical value")
        need(st["loaded"]==row["loaded"] and st["touch"]==row["touch"],"actual contact count")
        mask=np.zeros((405,3),np.uint8);mask[:,2]=((q[i,:,2]==plane)&A.free[:,2]&(g[:,2]<0.)).astype(np.uint8)
        need(mask.ravel().tolist()==row["contact_state"]["positive_upper_mask"] and row["prior_contact_state"]==oldcontact,"exact current/prior positive multiplier mask")
        if row["release_warm_start_retry"]:
            need(i>0 and 0<plane-A.planes[i-1]<=.1*minedge and oldcontact["loaded"]>0 and oldcontact["upper_force_N"]>0,"guarded prior release")
        if row["stable_line_search_retry"]:
            need(row["stable_events"],"actual stable evidence")
            for e in row["stable_events"]:
                need(0<=e["iteration"]<40 and e["ties"]>=1 and 0<e["alpha"]<1 and 0<e["delta_m"]<=e["coordinate_limit_m"] and abs(e["direct_difference_J"])<=8*e["energy_ulp_J"],"stable event guard")
                need(e["directional_J"]<0 and e["reserve_J"]>=0 and e["strict_rhs_J"]<=1e-4*e["directional_J"] and e["stable_difference_J"]+e["reserve_J"]<=e["strict_rhs_J"],"stable strict Armijo")
                guard=64*np.finfo(float).eps*max(1.,e["condition_inf"]);need(guard<1e-6 and e["inverse_residual_inf"]<=guard,"stable conditioned inverse")
        pe=float(np.linalg.norm(q[i]-A.frames[i],axis=1).max());ve=float(np.linalg.norm(v[i]-(A.frames[i]-refprev)/h.DT,axis=1).max());re=abs(st["upper_force_N"]-A.rows[i]["upper_force_N"])
        need(pe<2e-6 and ve<2e-4 and re<1e-4 and st["loaded"]==A.rows[i]["upper_loaded_vertices"] and st["touch"]==A.rows[i]["upper_bound_vertices"],"unchanged independent physical comparator")
        maxq=max(maxq,pe);maxv=max(maxv,ve);maxreaction=max(maxreaction,re);maxres=max(maxres,st["residual_N"]);maxvol=max(maxvol,abs(st["volume_ratio"]-1));minJ=min(minJ,st["min_J"]);maxarea=max(maxarea,st["contact_area_m2"]);maxforce=max(maxforce,st["upper_force_N"]);maxloaded=max(maxloaded,st["loaded"]);minmargin=min(minmargin,.125-float(np.max(abs(q[i,:,:2]))))
        control_rows.append(dict(upper_force_N=row["upper_force_N"],upper_bound_vertices=row["touch"],upper_loaded_vertices=row["loaded"],exact_plane_contact=dict(projected_area_m2=st["contact_area_m2"])))
        px=q[i];pvel=v[i];refprev=A.frames[i];oldcontact=row["contact_state"]
    actual_routes=routes(doc["primary"],"step")
    with np.load(a.dyadic,allow_pickle=False) as old:
        oldmeta=json.loads(old["metadata_json_utf8"].tobytes());d=oldmeta["trajectory"]
        dyadic_routes=dict(release=d["release_warm_start_retries"],stable=[v["frame"] for v in d["stable_line_search_retries"]],combined=d["stable_cap_then_warm_retries"])
        need(np.array_equal(old["rest_positions"],dyadic_rest) and np.array_equal(old["plate_bottom_z_m"],A.planes),"unchanged dyadic control")
    result=dict(mode="additional_actual_parser_rest_control_not_original_acceptance",artifact_sha256=ARTIFACT_SHA,fixture_sha256=MESH_SHA,parser_source=PARSER_SOURCE,actual_rest_sha256=sha(rest.tobytes()),parser_exact_native_initial=True,rest_changed_coordinates=int(np.count_nonzero(rest!=dyadic_rest)),max_rest_difference_m=float(np.max(abs(rest-dyadic_rest))),exact_float32_rest=True,old_first60_raw_packets_exact=old_pass,sibling_packets_exact=252,rollback_exact=True,original_dyadic_route_gate_passed=actual_routes==dyadic_routes,dyadic_routes=dyadic_routes,native_routes=actual_routes,physical=dict(frames=252,max_residual_N=maxres,max_q_vs_reference_m=maxq,max_v_vs_reference_m_s=maxv,max_reaction_error_N=maxreaction,max_report_error=maxreport,max_volume_error=maxvol,min_J=minJ,max_area_m2=maxarea,max_upper_force_N=maxforce,max_loaded=maxloaded,min_plate_margin_m=minmargin,rest_volume_m3=float(A.V.sum())))
    # Independent route replay: only parser-derived rest initializes the solver.
    # Actual capture frames are controls/reference comparisons, never stepping input.
    A.frames=q;A.rows=control_rows
    packet,cases,_=A.packet()
    result.update(packet_bytes=len(packet),packet_sha256=sha(packet),binary_sha256=BINARY_SHA,control_frames=cases)
    print(json.dumps({"preflight":result}),flush=True)
    run=subprocess.run([str(a.exe.resolve())],input=packet,capture_output=True,timeout=1800)
    rr=[json.loads(line) for line in run.stdout.splitlines()]
    need(rr and rr[0]["kind"]=="front_controls" and rr[0]["passed"],"actual standalone controls")
    replay=rr[1:-1];end=rr[-1];rx=np.asarray([row["q"] for row in replay]).reshape(-1,405,3);rv=np.asarray([row["v"] for row in replay]).reshape(-1,405,3)
    route=routes(replay);result.update(replay_returncode=run.returncode,replay_completed=end["completed"],replay_refusal=run.stderr.decode(),replay_routes=route,replay_routes_exact_native=route==actual_routes,replay_q_frames_exact=sum(rx[i].tobytes()==q[i].tobytes() for i in range(len(rx))),replay_v_frames_exact=sum(rv[i].tobytes()==v[i].tobytes() for i in range(len(rv))),max_q_native_component=float(np.max(abs(rx-q[:len(rx)]),initial=0.)),max_v_native_component=float(np.max(abs(rv-v[:len(rv)]),initial=0.)),max_reported_KKT_N=max((row["residual_N"] for row in replay),default=0.),native_full_acceptance_claim=False)
    raw=io.BytesIO()
    np.savez_compressed(raw,rest_positions=rest,positions=rx,velocities=rv,steps=np.arange(1,len(rx)+1,dtype="<i8"),plate_bottom_z_m=A.planes[:len(rx)],metadata_json_utf8=np.frombuffer(json.dumps(result,allow_nan=False).encode(),dtype=np.uint8))
    b=raw.getvalue();result.update(replay_raw_bytes=len(b),replay_raw_sha256=sha(b))
    print(json.dumps({"result":result},allow_nan=False),flush=True)
    if a.raw_out:
        with a.raw_out.open("xb") as f:f.write(b)
    if a.serve_raw:
        # Read-only executor transfer: data remain in process memory; no files are written.
        part=24000
        for i in range(0,len(b),part):
            need(sys.stdin.readline().strip()=="next","raw transfer request")
            print("RAW_PART "+str(i//part)+" "+base64.b64encode(b[i:i+part]).decode(),flush=True)
    return 0 if run.returncode==0 and len(rx)==252 and route==actual_routes and result["replay_q_frames_exact"]==result["replay_v_frames_exact"]==252 else 2
if __name__=="__main__":raise SystemExit(main())

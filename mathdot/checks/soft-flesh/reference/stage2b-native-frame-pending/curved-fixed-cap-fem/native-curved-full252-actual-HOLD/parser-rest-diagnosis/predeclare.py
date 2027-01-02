#!/usr/bin/env python3
"""Predeclare parser-rest predictions without any native capture input.

Prediction inputs: exact fixture JSON, independent measured Python reference
trajectory and schedule, historical correctly-rounded dyadic control, pinned
auditor, and unchanged standalone solver. Native captures are not opened until
a separate compare command after a frozen prediction receipt exists.

The original hosted dyadic-route gate remains failed; this is a separate
representation-matched comparator, not a waiver or production claim.
"""
import argparse, hashlib, importlib.util, json, re, subprocess, zipfile
from pathlib import Path
import numpy as np

MESH_SHA="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
TRACE_SHA="18d67aba0ea57164f7b8e6073066bf97bdf49dafcb8c4c5fa61cd7e8e0a7a236"
SCHEDULE_SHA="b3d8545a8adc0e452b30bf1820e6462074f1f2e48749ed5b7a166224796d86b5"
DYADIC_SHA="d70589d1445162b67956583d14df773b30abbf1a702b16e891d1fd867ee3daaf"
AUDITOR_BLOB="a455fea81da1331772a46894ea074073e80b8b21"
SOLVER_BLOB="3bdd98f7439507954b864179f401b95cdb438cfd"
OLD_EXE_SHA="f6549f2cc9a8406ae328d2f3e6de2fc021addde1784c24e3d0bad66123e676a8"
ARTIFACT_SHA="15c771a9ddd3a5ed9c2870c6fcdcb773c4bbb0838ef6b3d0883298616572f6da"
PARSER_SOURCE="core/string/ustring.cpp@7a6fdf3f033b8e4559dc5f594b7d6ee9330c08a6; core/io/json.cpp@6663afe6685c9741d220d122f32bb91872d89449"
N=405
def need(x,msg):
    if not bool(x):raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):return sha(p.read_bytes())
def git_blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def outjson(p,d):
    b=(json.dumps(d,indent=2,allow_nan=False)+"\n").encode()
    if p:
        with p.open("xb") as f:f.write(b)
    print(b.decode(),end="")
    if p:print("receipt_sha256",sha(b))
def godot_decimal(s):
    # Exact independent transcription of the bounded pinned built_in_strtod
    # arithmetic for the decimal syntax actually present in this fixture.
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
    return dict(release=[r[key] for r in rows if r["release_warm_start_retry"]],
                stable=[r[key] for r in rows if r["stable_line_search_retry"]],
                combined=[r[key] for r in rows if r["stable_cap_then_warm_retry"]])
def import_audit(path,schedule):
    need(git_blob(path.read_bytes())==AUDITOR_BLOB,"exact independent auditor")
    spec=importlib.util.spec_from_file_location("pinned_audit",path);h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
    h.PLANES.extend(r["exact_difference_of_represented_components_m"] for r in json.loads(schedule.read_bytes())["rows"])
    return h
def make_prediction_packet(a):
    for path,expected in ((a.mesh,MESH_SHA),(a.reference,TRACE_SHA),(a.schedule,SCHEDULE_SHA),(a.dyadic,DYADIC_SHA)):
        need(fsha(path)==expected,"exact "+str(path))
    h=import_audit(a.audit_module,a.schedule)
    audit=h.Audit(a.mesh,a.reference)
    fixture=a.mesh.read_text()
    dyadic_rest=np.array(json.loads(fixture)["v"],dtype="<f8")
    rest=np.array(json.loads(fixture,parse_float=godot_decimal)["v"],dtype="<f8")
    need(rest.shape==(N,3) and np.array_equal(dyadic_rest,audit.X) and np.array_equal(rest.astype("<f4"),dyadic_rest.astype("<f4")) and not np.array_equal(rest,dyadic_rest),"parser rest representation")
    # The previous independent measured reference was evaluated on correctly
    # rounded dyadic rest. Its fixed cap is exactly assigned to that rest.
    # Convert ONLY these constant cap coordinates to the parser-derived
    # representation to permit exact fixed-cap control checks. All noncap
    # reference positions and plate planes remain byte-identical. This is a
    # comparison/control representation conversion, NOT future solver state.
    ref_original=audit.frames
    reference_frames=ref_original.copy()
    reference_frames[:,audit.cap,:]=rest[audit.cap]
    noncap=np.setdiff1d(np.arange(N),audit.cap)
    need(reference_frames[:,noncap,:].tobytes()==ref_original[:,noncap,:].tobytes(),"no changes to independent noncap controls")
    cap_delta=float(np.max(abs(reference_frames-ref_original),initial=0.))
    need(cap_delta<=float(np.max(abs(rest-dyadic_rest))),"only exact cap representation conversion")
    audit.X=rest;t=audit.t
    D=np.stack([rest[t[:,k]]-rest[t[:,0]] for k in (1,2,3)],axis=2)
    audit.V=np.linalg.det(D)/6;need(np.all(audit.V>0.),"positive parser-rest tetrahedra")
    inv=np.linalg.inv(D);audit.G=np.concatenate([-inv.sum(axis=1,keepdims=True),inv],axis=1)
    audit.mass=np.zeros(N)
    for k in range(4):np.add.at(audit.mass,t[:,k],audit.V*1000/4)
    audit.frames=reference_frames
    # Authenticated prior independent measured metadata remains unchanged;
    # existing packet auditor rechecks the representation-adjusted controls
    # against the original reaction/count/area metadata at strict thresholds.
    packet,cases,stats=audit.packet()
    with np.load(a.dyadic,allow_pickle=False) as old:
        d=json.loads(old["metadata_json_utf8"].tobytes())["trajectory"]
        need(np.array_equal(old["rest_positions"],dyadic_rest) and np.array_equal(old["plate_bottom_z_m"],audit.planes) and d["accepted"] and d["completed"]==252,"historical dyadic standalone retained")
        dyadic_routes=dict(release=d["release_warm_start_retries"],stable=[v["frame"] for v in d["stable_line_search_retries"]],combined=d["stable_cap_then_warm_retries"])
    result=dict(mode="predeclared_parser_rest_prediction_without_native_capture",
                fixture_sha256=MESH_SHA,independent_reference_sha256=TRACE_SHA,schedule_sha256=SCHEDULE_SHA,
                historical_dyadic_sha256=DYADIC_SHA,independent_auditor_blob=AUDITOR_BLOB,solver_source_blob=SOLVER_BLOB,
                parser_source=PARSER_SOURCE,parser_rest_sha256=sha(rest.tobytes()),dyadic_rest_sha256=sha(dyadic_rest.tobytes()),
                rest_changed_coordinates=int(np.count_nonzero(rest!=dyadic_rest)),max_rest_difference_m=float(np.max(abs(rest-dyadic_rest))),
                exact_float32_rest=True,constant_cap_conversion_max_m=cap_delta,noncap_reference_bytes_unchanged=True,
                packet_sha256=sha(packet),packet_bytes=len(packet),controls=cases,control_stats=stats,dyadic_routes=dyadic_routes,
                native_capture_used=False,original_historical_dyadic_gate_failed_preserved=True)
    return audit,packet,result

def predict(a):
    audit,packet,result=make_prediction_packet(a)
    if a.controls_only:
        need(a.exe is None and a.solver_source is None and a.output is None,"controls-only no execution/output")
        result["prediction_executed"]=False;outjson(None,result);return 0
    need(a.exe is not None and a.solver_source is not None and a.output is not None,"solver/exact source/output required")
    need(git_blob(a.solver_source.read_bytes())==SOLVER_BLOB,"exact solver source")
    binary_sha=fsha(a.exe)
    need(binary_sha==a.binary_sha256,"explicit pinned standalone binary")
    run=subprocess.run([str(a.exe.resolve())],input=packet,capture_output=True,timeout=1800)
    rr=[json.loads(line) for line in run.stdout.splitlines()]
    need(rr and rr[0]["kind"]=="front_controls" and rr[0]["passed"],"actual standalone differential controls")
    rows=rr[1:-1];end=rr[-1];report,raw=audit.audit(rows,end)
    need(report["accepted"]==(run.returncode==0),"actual standalone status")
    frames=[]
    for i,r in enumerate(rows):
        q=raw["positions"][i].astype("<f8",copy=False).tobytes();v=raw["velocities"][i].astype("<f8",copy=False).tobytes()
        frames.append(dict(step=i+1,plane_m=r["plane"],q_sha256=sha(q),v_sha256=sha(v),qv_sha256=sha(q+v),
                           release_warm_start_retry=r["release_warm_start_retry"],stable_line_search_retry=r["stable_line_search_retry"],
                           stable_cap_then_warm_retry=r["stable_cap_then_warm_retry"],retry_reason=r["retry_reason"],stable_events=r["stable_events"]))
    result.update(prediction_executed=True,prediction_accepted=report["accepted"],prediction_completed=report["completed"],binary_sha256=binary_sha,
                  standalone_returncode=run.returncode,refusal=run.stderr.decode(),predicted_routes=routes(rows),predicted_frames=frames,
                  strict_independent_physics=report,standalone_controls=rr[0],q_trajectory_sha256=sha(raw["positions"].astype("<f8",copy=False).tobytes()),
                  v_trajectory_sha256=sha(raw["velocities"].astype("<f8",copy=False).tobytes()))
    outjson(a.output,result);return 0 if report["accepted"] else 2

def compare(a):
    need(fsha(a.prediction)==a.prediction_sha256,"frozen independently predeclared prediction")
    need(fsha(a.artifact)==a.artifact_sha256,"exact actual native artifact")
    pred=json.loads(a.prediction.read_bytes())
    need(pred["mode"]=="predeclared_parser_rest_prediction_without_native_capture" and pred["native_capture_used"] is False and
         pred["prediction_executed"] and pred["prediction_accepted"] and pred["prediction_completed"]==252 and
         pred["fixture_sha256"]==MESH_SHA and pred["independent_reference_sha256"]==TRACE_SHA and pred["schedule_sha256"]==SCHEDULE_SHA and
         pred["historical_dyadic_sha256"]==DYADIC_SHA and pred["solver_source_blob"]==SOLVER_BLOB and pred["original_historical_dyadic_gate_failed_preserved"],
         "eligible predeclared strict prediction")
    olddoc=json.loads((a.old_native_dir/"native-front60.json").read_bytes())
    root="native-curved-full252/capture/"
    with zipfile.ZipFile(a.artifact) as z:
        doc=json.loads(z.read(root+"native-front252.json"))
        need(doc["fixture_sha256"]==MESH_SHA and doc["frames"]==252 and len(doc["primary"])==len(doc["sibling"])==len(doc["images"])==252,"complete actual linked evidence")
        initial=z.read(root+doc["primary_identity"]["initial_packet"])
        need(sha(initial[:9720])==pred["parser_rest_sha256"] and np.all(np.frombuffer(initial[9720:19440],"<f8")==0),"every independently predicted actual rest byte")
        oldexact=0
        for row,sib,expected,img in zip(doc["primary"],doc["sibling"],pred["predicted_frames"],doc["images"]):
            step=row["step"];need(step==sib["step"]==expected["step"]==img["source_step"],"actual frame sequence")
            data=z.read(root+row["packet"]);other=z.read(root+sib["packet"])
            need(sha(data)==row["sha256"] and data==other and sha(data[:9720])==expected["q_sha256"] and
                 sha(data[9720:19440])==expected["v_sha256"] and sha(data[:19440])==expected["qv_sha256"],"exact independent q/v and sibling bytes")
            need(row["native_plane_m"]==expected["plane_m"],"exact independent represented physical plane")
            for k in ("release_warm_start_retry","stable_line_search_retry","stable_cap_then_warm_retry","retry_reason"):
                need(row[k]==expected[k] and sib[k]==expected[k],"exact independently predicted retry route")
            need(len(row["stable_events"])==len(expected["stable_events"]) and row["stable_events"]==sib["stable_events"],"actual sibling stable event count")
            # Stable event arithmetic is recomputed by prediction/physical audit;
            # exact route count and event identity are required, not invented
            # cross-toolchain byte equality of diagnostic extended precision.
            for ev,exp in zip(row["stable_events"],expected["stable_events"]):
                need(ev["iteration"]==exp["iteration"] and ev["ties"]==exp["ties"] and ev["alpha"]==exp["alpha"],"exact independently predicted stable event identity")
                need(ev["directional_J"]<0 and ev["stable_difference_J"]+ev["reserve_J"]<=ev["strict_rhs_J"],"actual strict stable arithmetic")
            image=z.read(root+img["filename"]);need(sha(image)==img["sha256"] and img["state_packet_sha256"]==row["sha256"],"actual image provenance")
            if step<=60:
                prior=olddoc["primary"][step-1];old=(a.old_native_dir/prior["packet"]).read_bytes()
                need(sha(old)==prior["sha256"] and old==data,"historical linked first60 packet exact");oldexact+=1
        need(oldexact==60 and len(doc["rollback"])==2,"historical exact prefix and actual rollback")
        for rr in doc["rollback"]:need(rr["before_sha256"]==rr["after_sha256"] and rr["before_contact"]==rr["after_contact"] and rr["retry_qv_bitwise_equal"],"actual rollback")
        actual_routes=routes(doc["primary"],"step")
        need(actual_routes==pred["predicted_routes"],"independent predeclared parser-rest routes")
    outjson(a.output,dict(mode="separate_actual_capture_comparison_to_frozen_parser_rest_prediction",
                         prediction_sha256=a.prediction_sha256,artifact_sha256=a.artifact_sha256,
                         actual_parser_rest_exact=True,actual_q_v_exact_frames=252,actual_routes_exact=True,actual_routes=actual_routes,
                         old_linked_first60_packets_exact=oldexact,sibling_packets_exact=252,rollback_exact=True,actual_images_bound_to_state=252,
                         historical_dyadic_routes=pred["dyadic_routes"],original_historical_dyadic_gate_failed_preserved=True,
                         this_comparator_passed=True,native_full_acceptance_claim=False,
                         limitation="Separate representation-matched comparator; independent actual full physical and exact geometry acceptance remains separately required. Historical run's original failed route gate is not retroactively changed."))
    return 0

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="mode",required=True)
    x=sub.add_parser("predict")
    for name in ("mesh","reference","schedule","dyadic","audit-module"):x.add_argument("--"+name,type=Path,required=True)
    x.add_argument("--exe",type=Path);x.add_argument("--solver-source",type=Path);x.add_argument("--binary-sha256",default=OLD_EXE_SHA);x.add_argument("--output",type=Path);x.add_argument("--controls-only",action="store_true")
    y=sub.add_parser("compare")
    y.add_argument("--prediction",type=Path,required=True);y.add_argument("--prediction-sha256",required=True);y.add_argument("--artifact",type=Path,required=True);y.add_argument("--artifact-sha256",default=ARTIFACT_SHA)
    y.add_argument("--old-native-dir",type=Path,required=True);y.add_argument("--output",type=Path)
    a=p.parse_args();return predict(a) if a.mode=="predict" else compare(a)
if __name__=="__main__":raise SystemExit(main())

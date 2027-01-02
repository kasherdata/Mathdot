"""DRAFT independent raw trace exporter for one-pad contact-free holder.
No solver calls. Verify frozen report/NPZ/fixture and exact represented holder
constraints, stored velocity and support schedule independently. Export ALL
committed samples, including rest/refusal prefixes, in <=1000-frame JSON
chunks for the separate exact boundary audit (1fe22c3f...). No silent skips.
CLI: python export_holder.py fixture-4.json RUN_DIR NEW_EXPORT_DIR
      --summary-sha256 SHA --wrapper-sha256 SHA
Then run the pinned exact geometry auditor on every chunk as printed.
"""
import argparse
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

import numpy as np

MESH_SHA="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
SIDE_SHA="98d1c016074088e0b453a4c1388fbba346ed11ce0f2d04f08069a49f82cc09d7"
REF_SHA="ed59bace8d546bf7d01460773da7b39c8a7ddf591ccd931cce320dc27c408580"
PLAN_BLOB="4963197a00b41532e1a47b46a8f7b0e831149583"
AUDIT_BLOB="1fe22c3f2a0e3a0fdb0ac9e3f82a04c6e2e307a2"
R=.065;CENTER=1.08*R;AMP=R/10.;SLIP=1.10*R
RATES=(20,30,60,120)
def need(c,m):
    if not bool(c):raise ValueError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def q(x):return Fraction.from_float(float(x))
def same(a,b):return a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes()
def drive(i,hz,zero):
    if zero or i<=0 or i>=hz:x=0.
    elif 2*i==hz:x=AMP
    else:x=AMP/2*(1-math.cos(2*math.pi*i/hz))
    return np.array([x,0.,0.],dtype="<f8")
def frame_checks(X,cap,noncap,z,a):
    need(same(X[cap,2],z[cap,2]),"exact cap normal bytes")
    need(np.all(z[:,2]>=0) and np.all(z[noncap,2]>0),"floor/contact-free bound")
    # Direct independent rational checks; don't reuse interval-rounding code.
    ax=q(a[0]);ay=q(a[1]);center=q(CENTER);limit=q(.25)
    slip=q(SLIP);half=q(.5*R)
    for x,y,_ in z:
        need(abs(q(x)+center-ax)<limit and abs(q(y))<limit,"finite holder exact")
    for i in cap:
        for k,aa in ((0,ax),(1,ay)):
            d=q(z[i,k])-q(X[i,k])-aa
            need(abs(d)<slip and abs(d)<=half,"original strict / supplementary exact slide")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixture",type=Path);p.add_argument("run_dir",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--summary-sha256",required=True);p.add_argument("--wrapper-sha256",required=True)
    a=p.parse_args()
    need(sha(a.fixture)==MESH_SHA,"exact fixture")
    doc=json.loads(a.fixture.read_bytes())
    X=np.array(doc["v"],dtype="<f8");cap=np.array(doc["cap"],dtype=np.int64)
    need(X.shape==(405,3) and cap.shape==(81,) and len(set(cap))==81 and
        np.all(cap>=0) and np.all(cap<405) and np.all(np.isfinite(X)),
        "fixture shape")
    need(len(doc["tets"])==1536 and len(doc["boundary"])==512 and
        doc["summary"]["N"]==4 and doc["summary"]["boundary_topological_certificate"] and
        doc["summary"]["exact_volume_closed"],"prior exact topology certificate")
    noncap=np.setdiff1d(np.arange(405),cap)
    sp=a.run_dir/"summary.json"
    need(sha(sp)==a.summary_sha256,"summary SHA")
    S=json.loads(sp.read_bytes())
    need(S["plan_blob"]==PLAN_BLOB and S["current_source_SHA256"]==a.wrapper_sha256 and
        S["source_pins"]==dict(side=SIDE_SHA,reference=REF_SHA,fixture=MESH_SHA),
        "reviewed source and fixture pins")
    mode=S["mode"]
    need(mode in ("zero-control","pilot","full") and
         S["accepted_work_order"] is False and S["strict_exact_boundary_audit_required"] is True,
         "test-only scope")
    expect_rates=[60] if mode=="pilot" else list(RATES)
    zero=mode=="zero-control"
    receipt=S["report_files"]
    need(0<len(receipt)<=len(expect_rates) and len(receipt)==len(S["cases"]),
         "ordered nonempty trace receipts")
    need(not a.out.exists(),"new export output required")
    a.out.mkdir(parents=True,exist_ok=False)
    chunks=[];stats=[]
    for j,row in enumerate(receipt):
        hz=expect_rates[j]
        need(row["trace"]==f"{hz}hz.npz" and row["report"]==f"{hz}hz.json",
             "exact ordered receipt paths")
        tp=a.run_dir/row["trace"];rp=a.run_dir/row["report"]
        need(sha(tp)==row["trace_sha256"] and sha(rp)==row["report_sha256"],
             "trace/report SHA")
        r=json.loads(rp.read_bytes());n=r["completed"]
        need(type(n) is int and 0<=n<=r["expected"]==(1 if zero else 13*hz) and
             r["rate_hz"]==hz and r["zero_control"]==zero and len(r["rows"])==n,
             "explicit completed prefix count")
        need(r["physical_acceptance_claim"] is False and r["native_claim"] is False,
             "no physical/native claim")
        if not r["numerical_completed"]:need(j==len(receipt)-1,"no silent subsequent rate after refusal")
        with np.load(tp,allow_pickle=False) as z:
            mandatory={"rest_positions","positions","velocities","holder_translation","steps","times"}
            need(set(z.files)==mandatory or (not r["numerical_completed"] and
                set(z.files)==mandatory|{"refused_candidate_not_committed"}),
                "raw trace fields; never audit refused candidate as committed")
            X0=z["rest_positions"];P=z["positions"];V=z["velocities"];A=z["holder_translation"]
            steps=z["steps"];times=z["times"]
        need(P.shape==(n+1,405,3) and V.shape==P.shape and A.shape==(n+1,3) and
             same(X0,X) and same(P[0],X) and same(V[0],np.zeros_like(X)),
             "exact trace rest and zero initial velocity")
        need(P.dtype==V.dtype==A.dtype==np.dtype("<f8") and
             np.all(np.isfinite(P)) and np.all(np.isfinite(V)) and np.all(np.isfinite(A)),
             "finite binary64 trace")
        need(np.array_equal(steps,np.arange(n+1)) and
             np.array_equal(times,np.arange(n+1,dtype="<f8")/hz),"exact frame schedule")
        for i in range(n+1):
            need(same(A[i],drive(i,hz,zero)),"independent drive schedule")
            frame_checks(X,cap,noncap,P[i],A[i])
            if i:
                need(same(V[i],(P[i]-P[i-1])/(1./hz)),
                     "exact represented velocity")
                d=r["rows"][i-1]
                need(d["step"]==i and d["time_s"]==times[i] and
                     d["stationarity_N"]<1e-6*700.*R**2 and
                     d["independent_residual_N"]<1e-6*700.*R**2 and
                     d["min_J"]>.05 and abs(d["volume_ratio"]-1.)<=.03 and
                     d["interior_no_bound_reaction"] and d["complementarity_J"]==0.,
                     "reported committed step gates")
                need(all(k["p95"]<1.4 and k["worst5_mean"]<1.4 and k["max"]<1.4
                         for k in (d["skin_edge"],d["dome_edge"])),
                     "reported all-skin and visible stretch gates")
        for first in range(0,n+1,1000):
            end=min(n+1,first+1000)
            out=a.out/f"{hz}hz_{first:04d}_{end-1:04d}.json"
            frames=[dict(label=f"{hz}hz_step_{i:04d}",positions=P[i].tolist())
                    for i in range(first,end)]
            out.write_text(json.dumps(frames,separators=(",",":"),allow_nan=False)+"\n")
            chunks.append(dict(rate=hz,first=first,last=end-1,count=end-first,
              frames=out.name,sha256=sha(out)))
        stats.append(dict(rate=hz,committed=n,including_rest=n+1,
             raw_exact_holder_and_velocity_checks=True,numerical_completed=r["numerical_completed"],
             explicit_failure=r["failure"]))
    manifest=dict(scope="raw trace provenance, exact cap/holder/velocity and all-frame export only; independent exact boundary audit not run by this exporter",
        fixture_sha256=MESH_SHA,summary_sha256=a.summary_sha256,wrapper_sha256=a.wrapper_sha256,
        exact_boundary_auditor_blob=AUDIT_BLOB,rates=stats,chunks=chunks,
        total_samples=sum(x["count"] for x in chunks),no_swept_native_or_acceptance_claim=True)
    out=a.out/"export-manifest.json"
    out.write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
    print(out.read_text())
    for c in chunks:
        print("node <exact_holder_auditor.cjs> <fixture-4.json> "+
              str(a.out/c["frames"])+" "+MESH_SHA+" "+c["sha256"])
if __name__=="__main__":main()

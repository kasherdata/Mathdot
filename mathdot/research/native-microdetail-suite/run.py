#!/usr/bin/env python3
"""Fixed local CPU/native QA. Not a service, no arbitrary scripts."""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent if (HERE.parent / "frontier-phase-footprint").is_dir() else HERE.parent / "mathdot-main-research/mathdot/research"
CASES = (
    ("phase-footprint", "frontier-phase-footprint", "benchmark.js", "results.json"),
    ("slope-covariance", "frontier-microdetail-band", "slope-covariance.js", "slope-results.json"),
    ("spectral-lod", "frontier-mip-spectral-lod", "benchmark.js", "results.json"),
    ("joint-material", "frontier-mip-joint-material", "benchmark.js", "results.json"),
    ("tiny-filter", "frontier-microdetail-conservative", "tiny-filter.js", "tiny-results.json"),
    ("hybrid", "frontier-phase-second-order", "hybrid.js", "hybrid-results.json"),
    ("native-reference", "native-microdetail-reference-fixture", None, "results-matched.json"),
    ("native-capped", "native-phase-capped-fixture", None, "results-matched.json"),
)
SENTINELS = {"native-reference": "NATIVE_MICRODETAIL_REFERENCE_CHECKS=81 FAILED=0", "native-capped": "NATIVE_PHASE_CAPPED_CHECKS=189 FAILED=0"}

def need(test, why):
    if not test:
        raise ValueError(why)

def compare(x, r, path=""):
    """Check complete deterministic result shape and values, not timings."""
    need(type(x) == type(r) or (type(x) in (int, float) and type(r) in (int, float)), path + ": type")
    if isinstance(r, dict):
        need(x.keys() == r.keys(), path + ": keys")
        for k in r:
            if k == "ms" and path.startswith("/times/"):
                need(type(x[k]) in (int, float) and math.isfinite(x[k]) and x[k] >= 0, path + ": invalid timing")
            else:
                compare(x[k], r[k], path + "/" + k)
    elif isinstance(r, list):
        need(len(x) == len(r), path + ": length")
        for i, (a,b) in enumerate(zip(x,r)):
            compare(a,b,path+"/"+str(i))
    elif type(r) in (int,float):
        need(math.isfinite(x) and (x == r if isinstance(r,int) else math.isclose(x,r,rel_tol=1e-6,abs_tol=2e-11)), path + ": numeric drift")
    else:
        need(x == r, path + ": value")

def invariants(case, a):
    if case == "phase-footprint":
        for k in ("initial","holdout"):
            t=a[k]
            need(len(t["rows"]) == 25 and sum(r["n"] for r in t["rows"])==1200, "footprint coverage")
            need(t["viol"]==0 and t["maxRef"]<1e-10 and t["maxExact"]<1e-12,"analytic/reference mismatch")
    elif case=="slope-covariance":
        need(len(a)==9 and all(r["n"]==16000 and r["det"]>=-1e-8 and r["rel"]<=.065 for r in a),"covariance PSD/agreement")
    elif case=="spectral-lod":
        need(a["stress"]["grid"]==4950099,"spectral grid")
        need(a["stress"]["identicalLevelHalfBlend"]=={"trueUnresolved":0,"naiveIndependent":.5},"identical level identity")
        need(all(r["mixRel"]<.06 and r["physicalRel"]<.06 and max(r["heightRel"])<.06 and r["identityMax"]<1e-10 and r["gapDet"]>=-1e-10 for r in a["mc"]),"spectral covariance agreement")
        need(all(r["maxEndpoint"]<=1e-12 and r["maxJensen"]<=1e-10 and r["maxMismatchIdentity"]<=1e-10 for r in a["train"]+a["holdout"]),"LOD endpoints and Jensen")
    elif case=="joint-material":
        need(len(a["train"])==len(a["holdout"])==6 and all(r["bad"]==0 for r in a["train"]+a["holdout"]),"joint invalid sample")
        for r in a["holdout"]: need(r["n"]==2400 and r["tn"]==2280 and len(r["rms"])==4,"joint heldout coverage")
    elif case=="tiny-filter":
        need(len(a)==6 and all(r["n"]==480 and r["nonfinite"]==r["viol"]==0 for r in a),"tiny guard")
        need(a[-1]["collapsed"]>0 and a[-1]["guarded"]==480 and a[-1]["maxGuardDiff"]<1e-6,"tiny pathological coverage")
    elif case=="hybrid":
        need(len(a["rows"])==6 and all(r["n"]==200 and r["accepted"]==sum(r["route"].values()) and r["overshoot"]==0 and r["certMax"]<=.02001 for r in a["rows"]),"hybrid route/certificate")
        need(a["rows"][0]["accepted"]==200 and a["rows"][-1]["accepted"]<200,"hybrid fallback coverage")
    elif case=="native-reference":
        need(a["checks"]==81 and a["failures"]==0 and a["gpu_validated"] is False,"reference checks")
        need(a["affine_max_error"]<1e-12 and a["reference_midpoint_delta"]<1e-4 and a["analytic4_rms"]<a["midpoint16_rms"]<a["point_rms"],"native reference math")
    elif case=="native-capped":
        need(a["checks"]==189 and a["failures"]==0 and a["gpu_validated"] is False,"capped checks")
        need(a["accepted"]+a["refused"]==60 and a["corrected"]+a["affine"]==a["accepted"] and sum(a["routes"].values())==60 and a["refused"]>0 and a["accepted_max_error"]<.02 and a["reference_delta"]<2e-5,"capped route/reference")

def parse_output(case, output):
    if case not in SENTINELS:
        return json.loads(output)
    need(output.splitlines().count(SENTINELS[case])==1,"native sentinel missing/duplicate")
    lines=[line for line in output.splitlines() if line.startswith("{")]
    need(len(lines)==1,"native JSON missing/duplicate")
    return json.loads(lines[0])

def validate(case, result, reference):
    compare(result, reference)
    invariants(case,result)

def read_reference(d, r):
    return json.loads((ROOT/d/r).read_text())

def selftest():
    count=0
    for case,d,s,r in CASES:
        ref=read_reference(d,r)
        validate(case,ref,ref)
        bad=copy.deepcopy(ref)
        if isinstance(bad,list): bad[0]["n"]=0
        else: bad.pop(next(iter(bad)))
        invariant_bad=copy.deepcopy(ref)
        if case == "phase-footprint": invariant_bad["holdout"]["maxExact"]=1.0
        elif case == "slope-covariance": invariant_bad[0]["det"]=-1
        elif case == "spectral-lod": invariant_bad["mc"][0]["identityMax"]=1
        elif case == "joint-material": invariant_bad["holdout"][0]["bad"]=1
        elif case == "tiny-filter": invariant_bad[-1]["guarded"]=0
        elif case == "hybrid": invariant_bad["rows"][0]["overshoot"]=1
        elif case == "native-reference": invariant_bad["gpu_validated"]=True
        elif case == "native-capped": invariant_bad["refused"]=0
        try: invariants(case,invariant_bad)
        except ValueError: count+=1
        else: raise RuntimeError("invariant accepted invalid "+case)
        for mutation in (bad, None, invariant_bad):
            try: validate(case,mutation,ref)
            except (ValueError,TypeError): count+=1
            else: raise RuntimeError("validator accepted invalid "+case)
    for case in SENTINELS:
        for output in ("{}", SENTINELS[case]+"\n{}\n{}"):
            try: parse_output(case,output)
            except ValueError: count+=1
            else: raise RuntimeError("native parse accepted invalid output")
    return count

def digest(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def binary(value):
    x=shutil.which(value)
    if not x: raise SystemExit("trusted executable not found: "+value)
    return Path(x).resolve()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True,help="trusted local Godot CLI binary")
    ap.add_argument("--node",default="node",help="trusted local Node executable")
    args=ap.parse_args()
    engine,node=binary(args.godot),binary(args.node)
    out=Path(tempfile.mkdtemp(prefix="mathdot-microdetail-"))
    summary={"gpu_validated":False,"node_sha256":digest(node),"godot_sha256":digest(engine),"negative_controls":selftest(),"groups":[]}
    print("results:",out,flush=True)
    started=time.monotonic()
    for case,d,s,r in CASES:
        work=out/case
        work.mkdir()
        row={"case":case}
        st=time.monotonic()
        try:
            ref=read_reference(d,r)
            env={k:v for k,v in os.environ.items() if k in ("PATH","LANG","LC_ALL","LD_LIBRARY_PATH","SYSTEMROOT","WINDIR")}
            for key in ("HOME","XDG_DATA_HOME","XDG_CONFIG_HOME","XDG_CACHE_HOME","TMPDIR"):
                p=work/key
                p.mkdir()
                env[key]=str(p)
            env["GODOT_SILENCE_ROOT_WARNING"]="1"
            if s:
                shutil.copyfile(ROOT/d/s,work/s)
                cmd=[str(node),s]
                row["sources"]={s:digest(work/s)}
            else:
                files=("project.godot","main.tscn","footprint.gdshader","validate.gd")
                for f in files: shutil.copyfile(ROOT/d/"fixture"/f,work/f)
                cmd=[str(engine),"--headless","--path",str(work),"--script","validate.gd"]
                row["sources"]={f:digest(work/f) for f in files}
            p=subprocess.run(cmd,cwd=work,env=env,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=120)
            (work/"stdout.log").write_text(p.stdout)
            (work/"stderr.log").write_text(p.stderr)
            need(p.returncode==0,"nonzero exit "+str(p.returncode))
            need("SCRIPT ERROR" not in p.stderr and "ERROR:" not in p.stderr,"runtime diagnostic")
            result=parse_output(case,p.stdout)
            validate(case,result,ref)
            (work/"result.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
            row["status"]="pass"
        except (ValueError,KeyError,TypeError,OSError,subprocess.TimeoutExpired) as e:
            row.update(status="fail",error=str(e))
        row["seconds"]=round(time.monotonic()-st,3)
        summary["groups"].append(row)
        print(case,row["status"],row["seconds"],row.get("error",""),flush=True)
    summary["seconds"]=round(time.monotonic()-started,3)
    summary["passed"]=sum(r["status"]=="pass" for r in summary["groups"])
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(f'{summary["passed"]}/{len(CASES)} passed, {summary["seconds"]}s, {summary["negative_controls"]} negative controls')
    return 0 if summary["passed"]==len(CASES) else 1

if __name__=="__main__":
    raise SystemExit(main())

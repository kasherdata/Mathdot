"""Compare actual 3-run posed diagnostic + StandardMaterial3D readbacks.
Usage: python verify_pose.py BASE_OFF.log REVIEW_OFF.log REVIEW_ON.log
All measurements come from the native fixture logs, never synthesized.
"""
import json, sys
from pathlib import Path

MARKER="MATHDOT_POSED_TANGENT_JSON "
FIXED=["reflected4","reflected8_negative_w","reflected8_encoder_seam"]
UNCHANGED=["proper4","near_singular_refused8","keep_volume_reflected4","no_skeleton"]

def read(path):
    hits=[json.loads(line[len(MARKER):]) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.startswith(MARKER)]
    if len(hits)!=1:
        raise ValueError(f"missing/duplicate native fixture result: {path}")
    return hits[0]

def equal_patch(a,b):
    return a["hex"]==b["hex"]

def patch_difference(a,b):
    x,y=bytes.fromhex(a["hex"]),bytes.fromhex(b["hex"])
    if len(x)!=len(y) or not x:
        raise ValueError("invalid patch geometry")
    d=[abs(i-j) for i,j in zip(x,y)]
    return {"changed_bytes":sum(v!=0 for v in d),"max":max(d),"mae":sum(d)/len(d)}

def main():
    baseline,off,on=map(read,sys.argv[1:4])
    errors=[]
    if baseline["enabled"] or off["enabled"] or not on["enabled"]:
        errors.append("wrong settings; test separate processes")
    if not off["setting_present"] or not on["setting_present"]:
        errors.append("review setting missing")
    if any(r["failures"] for r in (baseline,off,on)):
        errors.append({"native_failures":[r["failures"] for r in (baseline,off,on)]})
    if len({r["renderer"] for r in (baseline,off,on)})!=1 or len({r["adapter"] for r in (baseline,off,on)})!=1:
        errors.append("different renderer/adapter invalidates parity")
    cases=[{row["name"]:row for row in r["rows"]} for r in (baseline,off,on)]
    if any(set(c)!=set(FIXED+UNCHANGED) for c in cases):
        raise ValueError("missing/extra cases")
    report={}
    for name in FIXED+UNCHANGED:
        b,d,e=[c[name] for c in cases]
        if any("error" in c for c in (b,d,e)):
            errors.append((name,"empty readback"))
            continue
        if b["matrix"]!=d["matrix"] or d["matrix"]!=e["matrix"]:
            errors.append((name,"different represented skeleton pose"))
        if b["expected_b"]!=d["expected_b"] or d["expected_b"]!=e["expected_b"]:
            errors.append((name,"different analytic bitangent"))
        row={}
        for k in ("diagnostic","lit","diffuse"):
            if any(float(c[k]["reference_repeat"]["mae"])!=0.0 for c in (b,d,e)):
                errors.append((name,k,"temporal repeat non-identical"))
            row[k]={"baseline_reference_mae":b[k]["mae"],"disabled_reference_mae":d[k]["mae"],"enabled_reference_mae":e[k]["mae"],
                    "default_skin_parity":patch_difference(b[k]["skin"],d[k]["skin"]),
                    "default_reference_parity":patch_difference(b[k]["reference"],d[k]["reference"]),
                    "opt_in_reference_parity":patch_difference(d[k]["reference"],e[k]["reference"]),
                    "opt_in_skin_delta":patch_difference(d[k]["skin"],e[k]["skin"])}
            if any(row[k][p]["changed_bytes"] for p in ("default_skin_parity","default_reference_parity","opt_in_reference_parity")):
                errors.append((name,k,"exact default/reference parity failed"))
            if name in UNCHANGED and row[k]["opt_in_skin_delta"]["changed_bytes"]:
                errors.append((name,k,"fallback/proper/no-skeleton parity failed"))
        row["analytic_expected_b"]=e["expected_b"]
        row["disabled_signed_debug_delta"]=d["signed_debug_delta"]
        row["enabled_signed_debug_delta"]=e["signed_debug_delta"]
        if name in FIXED:
            if not d["signed_debug_delta"] < -20:
                errors.append((name,"unconfirmed baseline directional reversal"))
            if not e["diagnostic"]["mae"]<=2 or not e["lit"]["mae"]<=3 or not e["diffuse"]["mae"]<=3:
                errors.append((name,"corrected frame/lit reference mismatch"))
            if not d["lit"]["mae"]>5 or not d["diffuse"]["mae"]>5:
                errors.append((name,"insufficient baseline real normal-map contrast"))
        if name in ("proper4","no_skeleton") and (e["diagnostic"]["mae"]>2 or e["lit"]["mae"]>3 or e["diffuse"]["mae"]>3):
            errors.append((name,"ordinary reference mismatch"))
        report[name]=row
    print(json.dumps({"ok":not errors,"adapter":on["adapter"],"renderer":on["renderer"],"report":report,"errors":errors},indent=2))
    if errors:
        raise SystemExit(1)

if __name__=="__main__":
    main()

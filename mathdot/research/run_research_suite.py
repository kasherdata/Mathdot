"""Run fixed Mathdot CPU/headless research checks. No GPU or real game access."""
from __future__ import annotations
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
MATH = ("frontier-layered-optics", "frontier-integral-textures", "frontier-sg-cap",
        "frontier-volume-lod", "frontier-shutter-coverage", "frontier-swept-skinning",
        "frontier-disk-visibility", "frontier-sphere-box-sweep",
        "frontier-ridge-normal-moments", "frontier-ridge-moment-packing",
        "frontier-weighted-disk", "frontier-crossed-ridge-modes",
        "frontier-skinny-barycentric", "frontier-alpha-cutout-cdf",
        "frontier-positive-emitter-profile",
        "frontier-inverse-quad-probe", "frontier-filtered-value-noise",
        "frontier-multistencil-navigation", "frontier-chain-constraint",
        "frontier-hdr-exposure-consensus")

def check_math(name, data):
    if name == "frontier-layered-optics":
        a = data["aggregate"]
        return (a["n"] == 28000 and a["tn"] == 27300
                and not any(a["violations"]) and a["rmse"][7] < .55*a["rmse"][1]
                and a["temporal"][7] < .55*a["temporal"][1])
    if name == "frontier-integral-textures":
        selected = [r for r in data["hybrid"] if r["route"] == 1]
        initial = data["initial"]
        return (len(initial) == 8 and len(data["hybrid"]) == 24
                and len(selected) > 0 and all(r["held"]["mse"][1] <= r["held"]["mse"][0] for r in selected)
                and initial["6"]["rank5"][0] > initial["6"]["bc4_64"][0]
                and initial["7"]["rank5"][0] > initial["7"]["bc4_64"][0])
    if name == "frontier-sg-cap":
        s = data["out"]["Canon24"]
        return (data["n"] == 23584 and data["maxRef"] < 1e-10
                and s["bad1e5"] == 0 and s["evals"] < data["out"]["Arc24"]["evals"]
                and sum(x["bad1e5"] for x in data["precision"][2:]) > 0)
    if name == "frontier-volume-lod":
        x = data["meshes"]
        return len(x)==6 and all(m["volume"]["manifold"] and m["volume"]["vol"]<1e-10 for m in x.values()) and data["crease"]["volume"]["retained"] and data["crease"]["volume"]["f"]>48
    if name == "frontier-shutter-coverage":
        x = data["normal"]
        return sum(y["n"] for y in x)==9600 and all(y["rmse"][3]<y["rmse"][0] for y in x) and sum(y["fallback"] for y in data["stress_guard"])>0 and data["stress_raw"][2]["rmse"][3]>data["stress_raw"][2]["rmse"][0]
    if name == "frontier-swept-skinning":
        x=data["stats"]
        return sum(y["n"] for y in x.values())==67392 and data["precision"]<1e-8 and x["bend"]["rmse"][6]<.001 and x["combined"]["rmse"][6]<.001 and x["linear_authored"]["rmse"][6]==0
    if name == "frontier-disk-visibility":
        return len(data["normal"])==5 and len(data["stress"])==3 and max(data["invariants"])<1e-12 and all(y["stats"][2]["worst"]<1e-5 for y in data["normal"]+data["stress"]) and all(y["d"]==0 for y in data["fair"])
    if name == "frontier-sphere-box-sweep":
        cases=[f["hybrid"] for group in [data["result"],data["holdout"]] for f in group["by"].values()]
        return sum(x["n"] for x in cases)==42000 and all(x["fn"]==x["fp"]==x["unresolved"]==0 and x["max"]<1e-8 for x in cases) and data["precision"]["inputClassificationChanges"]>0
    if name == "frontier-ridge-normal-moments":
        return sum(x["n"] for x in data["normal"]+data["stress"])==25600 and all(x["rmse"][3]<1e-12 for x in data["normal"]+data["stress"] if x["family"] in (0,1)) and data["quantization"]["st"]["16"]["rmse"]<data["quantization"]["st"]["8"]["rmse"]
    if name == "frontier-ridge-moment-packing":
        x=data["constant"]; y=x["results"]
        return sum(data[k]["n"] for k in ["constant","binary","varyingAmplitude"])==28800 and x["maxGrouping"]<1e-12 and y["occ8"]["rmse"]<y["raw8"]["rmse"] and abs(y["occ8"]["rmse"]-y["scaled_raw8"]["rmse"])<1e-12
    if name == "frontier-weighted-disk":
        return len(data["results"])==10 and data["centerMax"]<1e-12 and all(x["stats"][3]["worst"]<1e-5 for x in data["results"])
    if name == "frontier-crossed-ridge-modes":
        f=data["families"]
        return sum(x["n"] for x in f)==36000 and all(x["violations"]==0 for x in f) and all(x["st"]["complete3"]["rmse"]<1e-12 for x in f if x["type"]!="misclassified") and data["ambiguity"]["positive"]>data["ambiguity"]["negative"]
    if name == "frontier-skinny-barycentric":
        f=[v["hybrid"] for k in ("result","holdout") for v in data[k].values()]
        return sum(x["n"] for x in f)==40000 and all(x["wrongClass"]==0 for x in f)
    if name == "frontier-alpha-cutout-cdf":
        f=data["variable"]
        return sum(x["n"] for x in data["fixed"]+f)==10240 and sum(x["st"]["specialist2"]["sq"] for x in f)<sum(x["st"]["gaussian2"]["sq"] for x in f) and sum(x["st"]["fixed_coverage"]["sq"] for x in data["fixed"])<sum(x["st"]["a2c_mean"]["sq"] for x in data["fixed"])
    if name == "frontier-positive-emitter-profile":
        r=data["results"]
        return data["n"]*len(r)==1024 and sum(x["l1"]["bound"]<=.025 for x in r)==3 and all(x["stats"][1].get("l1viol",0)==0 for x in r) and sum(x["stats"][4]["sq"] for x in r)<sum(x["stats"][2]["sq"] for x in r)
    if name == "frontier-inverse-quad-probe":
        x=data["holdout"]
        return sum(y["n"] for y in x)==61440 and x[0]["route"]==120 and x[0]["stats"][4]["rms"]<1e-6 and x[6]["route"]==120 and x[6]["stats"][4]["rms"]>.5
    if name == "frontier-filtered-value-noise":
        return sum(x["n"] for x in data["groups"])==864 and all(x["scores"][2]["rmse"]<1e-12 and x["scores"][3]["rmse"]<x["scores"][1]["rmse"] for x in data["groups"]) and all(x["nonfinite"]==0 for x in data["tiny"])
    if name == "frontier-multistencil-navigation":
        return len(data["rows"])==8 and all(x["rows"]["f8"]["field"]["unreachable"]==0 for x in data["rows"]) and data["rows"][4]["rows"]["f8"]["field"]["rms"]<data["rows"][4]["rows"]["d16"]["field"]["rms"]
    if name == "frontier-chain-constraint":
        expected = {f"{family}-{size}" for family in
                    ("straight", "bent", "folded", "pinned", "collapsed", "infeasible")
                    for size in (16, 64, 128)}
        if data["dense"]["n"] != 120 or not 0 <= data["dense"]["max"] < 1e-10:
            return False
        for split in ("result", "holdout"):
            rows = data[split]
            if set(rows) != expected:
                return False
            for label, methods in rows.items():
                if set(methods) != {"gs", "block", "guarded"}:
                    return False
                for v in methods.values():
                    if (v["n"] != 40 or v["nonfinite"] or v["lowerBoundViolations"]
                            or v["fixedMax"] != 0 or not 0 <= v["comMax"] < 1e-10
                            or not 0 <= v["rms"] or not math.isfinite(v["rms"])
                            or not 0 <= v["cost"] <= 1000):
                        return False
                g, b = methods["guarded"], methods["gs"]
                if g["rms"] > b["rms"] + 1e-12:
                    return False
                if label.startswith("straight-") and not 0 <= g["straightMax"] < 1e-10:
                    return False
                if label.startswith("infeasible-") and (g["refused"] != 40
                        or abs(g["rms"]-b["rms"]) > 1e-12):
                    return False
        return True
    if name == "frontier-hdr-exposure-consensus":
        for split,n in (("training",1920),("holdout",3840)):
            rows=data[split]
            if [x["family"] for x in rows] != list(range(7)):
                return False
            for row in rows:
                if row["violations"] != 0 or not 0 <= row["groupRoutes"] <= n:
                    return False
                for stats in row["methods"].values():
                    if (stats["n"] != n or stats["pixN"] != n*8
                            or not all(0 <= stats[k] and math.isfinite(stats[k])
                                       for k in ("expSq","renderSq","temporal"))):
                        return False
        held=data["holdout"]
        choice=data["choice"]
        if choice["stableTile"]!=1 or choice["stableMedian"]!=1 or choice["stableAvg"]!=1:
            return False
        stable=[held[i]["methods"] for i in (0,1,2,6)]
        if not all(x["tile1"]["exposureRMSE"] < 1e-10 for x in stable[:3]):
            return False
        if not all(sum(x["tile1"][k] for x in stable) < sum(x[method][k] for x in stable)
                   for method in ("avg1","median1") for k in ("expSq","renderSq","temporal")):
            return False
        return (held[4]["methods"]["tile1"]["exposureRMSE"] > .1
                and held[4]["methods"]["avg1"]["exposureRMSE"] < 1e-10
                and held[4]["methods"]["median1"]["exposureRMSE"] < 1e-10)
    return False

def resolve_program(name):
    p = shutil.which(name)
    if p is None:
        p = str(Path(name).expanduser().resolve())
    if not Path(p).is_file():
        raise ValueError("Missing required executable: " + name)
    return str(Path(p).resolve())

def run(args, cwd, env, output, validator, timeout):
    start = time.monotonic()
    status, rc = "failed", None
    try:
        proc = subprocess.run(args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, errors="replace", timeout=timeout)
        rc = proc.returncode
        output.write_text(proc.stdout, encoding="utf-8")
        output.with_suffix(output.suffix + ".stderr").write_text(proc.stderr, encoding="utf-8")
        if rc == 0 and validator(proc.stdout, proc.stderr):
            status = "passed"
    except subprocess.TimeoutExpired:
        status = "timeout"
    except (ValueError, KeyError, TypeError, IndexError, OSError) as e:
        output.with_suffix(output.suffix + ".error").write_text(type(e).__name__, encoding="utf-8")
    return {"status": status, "returncode": rc, "elapsed_s": round(time.monotonic()-start, 3)}

def isolated_env(base):
    env = dict(os.environ)
    for key, dirname in (("XDG_DATA_HOME", "data"), ("XDG_CONFIG_HOME", "config"),
                         ("XDG_CACHE_HOME", "cache"), ("APPDATA", "appdata"),
                         ("LOCALAPPDATA", "localappdata")):
        p = base / dirname
        p.mkdir(parents=True)
        env[key] = str(p)
    return env

def no_engine_errors(stdout, stderr):
    return not any(line.lstrip().startswith(("ERROR:", "SCRIPT ERROR:", "SHADER ERROR:"))
                   for line in (stdout+"\n"+stderr).splitlines())

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine", required=True, help="Trusted locally installed Godot/Mathdot executable")
    p.add_argument("--node", default="node", help="Trusted local Node.js executable")
    p.add_argument("--output", type=Path, required=True, help="New output directory (never overwritten)")
    p.add_argument("--headless-editor", action="store_true", help="Also run stable Mathdot headless editor regressions (stock engine may fail)")
    p.add_argument("--timeout", type=int, choices=range(30,601), default=180, metavar="30..600")
    a = p.parse_args()
    engine, node = resolve_program(a.engine), resolve_program(a.node)
    output = a.output.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=False)
    results = {}
    def save(name, value):
        results[name] = value
        print(name + ": " + value["status"], flush=True)
        (output/"summary.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="mathdot-research-suite-") as t:
        base = Path(t)
        for name in MATH:
            source = ROOT/name/"benchmark.js"
            save(name, run([node, str(source)], source.parent, os.environ, output/(name+".json"),
                           lambda o,e,n=name: not e.strip() and check_math(n,json.loads(o)), a.timeout))
        precision=ROOT/"frontier-sphere-box-sweep/precision.js"
        def validate_sweep_precision(o,e):
            d=json.loads(o)
            rows=[v for k in ("initial","holdout") for row in d[k].values() for t in ("world","local") for v in row[t].values()]
            return sum(x["n"] for x in rows)==160000 and all(x["decidedWrong"]==x["inputErrorBoundFailures"]==0 for x in rows)
        save("sphere-box-precision",run([node,str(precision)],precision.parent,os.environ,output/"sphere-box-precision.json",validate_sweep_precision,a.timeout))
        # Existing standalone GPU-lab startup checks are intentionally headless parse/logic tests.
        save("pc-labs",run([sys.executable,str(ROOT/"run_pc_tests.py"),"--engine",engine,
                            "--output",str(output/"pc-labs-results"),"--timeout",str(a.timeout)],
                           ROOT,os.environ,output/"pc-labs.log",lambda o,e: True,a.timeout*8))
        rig = base/"rig"
        shutil.copytree(ROOT/"agent-rig-validation", rig, ignore=shutil.ignore_patterns(".godot","*.uid","*.log"))
        rig_env = isolated_env(base/"rig-profile")
        def validate_rig(o,e):
            lines = [json.loads(l) for l in o.splitlines() if l.startswith('{"fixture":')]
            return len(lines)==8 and all(x["match"] for x in lines) and "VALIDATION_FAILURES=0" in o and no_engine_errors(o,e)
        save("rig-validation",run([engine,"--headless","--path",str(rig),"--script","validate.gd"],
                                  rig,rig_env,output/"rig-validation.log",validate_rig,a.timeout))
        diagnostics = base/"diagnostics"
        shutil.copytree(ROOT/"native-game-diagnostics",diagnostics,ignore=shutil.ignore_patterns(".godot","*.uid",".runtime","*-results.json"))
        def validate_diagnostics(o,e):
            d=json.loads(o)
            return d["cases"]==8 and d["comparison_selftests"]==5 and d["median_paired_ratio"]>=3
        save("game-diagnostics",run([sys.executable,str(diagnostics/"run_tests.py"),"--godot",engine],
                                    diagnostics,os.environ,output/"game-diagnostics.json",validate_diagnostics,a.timeout))
        asset = ROOT/"native-import-asset-proof"
        def validate_asset(o,e):
            d=json.loads(o)
            return ("PREFLIGHT_CASES 8" in d["preflight"] and
                    "NATIVE_GLTF_CASES=17 FAILURES=0" in d["direct"] and
                    "NATIVE_GLTF_CASES=17 FAILURES=0" in d["imported"] and
                    d["fixture_sha256"]=="0ef369b6d7dbbb88f4c71f0f029952b28262c026bbd94d6fb59e6804cb1e8bfd")
        save("asset-import",run([sys.executable,str(asset/"run.py"),engine],
                               asset,os.environ,output/"asset-import.json",validate_asset,a.timeout*3))
        for name, marker, editor, extra in [
            ("native-animation-fixture","NATIVE_ANIMATION_EDIT_CHECKS=20 FAILED=0",True,[]),
            ("native-terrain-edit-fixture","NATIVE_TERRAIN_CHECKS=26 FAILED=0",True,[]),
            ("native-animation-preview","NATIVE_ANIMATION_PREVIEW_CHECKS=54 FAILED=0",False,["--script","preview.gd"]),
            ("native-animation-regression","NATIVE_ANIMATION_REGRESSION_CHECKS=18 FAILED=0",False,["--script","regression.gd"]),
            ("registered-role-edit","NATIVE_REGISTERED_ROLE_CHECKS=54 FAILED=0",True,[])
        ]:
            project=base/name
            shutil.copytree(ROOT/name/"fixture",project,ignore=shutil.ignore_patterns(".godot","*.uid"))
            env=isolated_env(base/(name+"-profile"))
            argv=[engine,"--headless"]+(["--editor"] if editor else [])+["--path",str(project)]+extra
            save(name,run(argv,project,env,output/(name+".log"),lambda o,e,m=marker:m in o and no_engine_errors(o,e),a.timeout))
        inventory = base/"native-animation-inventory"
        shutil.copytree(ROOT/"native-animation-inventory"/"fixture",inventory,
                        ignore=shutil.ignore_patterns(".godot","*.uid"))
        def validate_inventory(o,e):
            prefix="ANIMATION_INVENTORY_EVIDENCE="
            rows=[json.loads(line[len(prefix):]) for line in o.splitlines()
                  if line.startswith(prefix)]
            expected=json.loads((ROOT/"native-animation-inventory"/"results-review.json").read_text(encoding="utf-8"))
            return (len(rows)==1 and rows[0]==expected
                    and o.splitlines().count("NATIVE_ANIMATION_INVENTORY_CHECKS=27 FAILED=0")==1
                    and no_engine_errors(o,e))
        save("native-animation-inventory",run([engine,"--headless","--path",str(inventory),"--script","inventory.gd"],
              inventory,isolated_env(base/"native-animation-inventory-profile"),output/"native-animation-inventory.log",
              validate_inventory,a.timeout))
        validation=ROOT/"native-project-validation-fixture"
        def validate_project(o,e):
            marker="NATIVE_PROJECT_VALIDATION_CHECKS=25 PASS"
            # The child runner has checked broken-fixture native parse errors as expected
            # internally; its own stdout is a report followed by one PASS line.
            lines=o.strip().splitlines()
            if not lines or lines[-1]!=marker or lines.count(marker)!=1 or e.strip():
                return False
            report=json.loads("\n".join(lines[:-1]))
            expected=json.loads((validation/"matched-results.json").read_text(encoding="utf-8"))
            return report==expected
        save("native-project-validation-fixture",run([sys.executable,str(validation/"run.py"),engine],
              validation,os.environ,output/"native-project-validation-fixture.log",validate_project,a.timeout*3))
        release=ROOT/"native-release-pack-fixture"
        save("release-pack",run([sys.executable,str(release/"run.py"),engine],release,os.environ,
                                output/"release-pack.log",lambda o,e:"NATIVE_RELEASE_PACK_CHECKS=23 PASS" in o,a.timeout*3))
        manifest=ROOT/"native-project-manifest"
        save("project-manifest",run([sys.executable,str(manifest/"run.py"),engine],manifest,os.environ,output/"project-manifest.log",lambda o,e:"NATIVE_MANIFEST_INVENTORY_CHECKS=20 PASS" in o,a.timeout*3))
        if a.headless_editor:
            save("headless-editor",run([sys.executable,str(ROOT/"headless-editor-tests/run.py"),"--engine",engine],
                                      ROOT,os.environ,output/"headless-editor.log",
                                      lambda o,e: o.count("PASS (exit 0)")==2,a.timeout*2))
    return 0 if all(r["status"]=="passed" for r in results.values()) else 1

if __name__ == "__main__":
    raise SystemExit(main())

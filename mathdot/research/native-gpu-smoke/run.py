"""Fixed two-scene native GPU smoke test. No arbitrary scene/script inputs."""
from __future__ import annotations
import argparse, hashlib, json, re, shutil, subprocess, tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
NAMES=("project.godot","main.tscn","footprint.gdshader")
FIXTURES={
 "native-microdetail-reference-fixture":("8693bc3fa8efe174fad7675fa11238982a1b785ca80eaeec21fda419858d52a9","463edfd174adc14dc4ff5317451d73057d4ccd2bd7efbb21916408ff7a117088","13669b9ba91645fc000887ddb9021d40e9d8cb4280e1661be75eadd6b803e2f4"),
 "native-phase-capped-fixture":("94667081fe1de205a7e235952150a61157c948f4fc75d5be1901e3c3cc650d32","e2f6d557b76a2d5c1416d1e1deaa1efad905118baf274e75b0ab21da8bdf82e2","2f607fe661380cced4e664f5a9fa0de60e053d75c3bb36f483c82366fb7cd2a6")}
def sha(data): return hashlib.sha256(data).hexdigest()
def validate(code, log, picture):
    errors=re.findall(r"(?m)^(?:ERROR|SCRIPT ERROR|SHADER ERROR):",log)
    markers=[s.split("=",1)[1] for s in log.splitlines() if s.startswith("GPU_SMOKE_RESULT=")]
    if code != 0 or errors or len(markers)!=1: raise ValueError(f"exit={code}, error lines={len(errors)}, markers={len(markers)}")
    data=json.loads(markers[0])
    adapter=data.get("adapter","").lower()
    if not adapter or any(s in adapter for s in ("llvmpipe","lavapipe","swiftshader","basic render","software")):
        raise ValueError("Physical GPU not identified")
    if data.get("renderer")!="forward_plus" or data.get("driver")!="vulkan" or data.get("rendered_frames")!=16 or data.get("size")!=[960,540]:
        raise ValueError("Unexpected renderer or frame coverage")
    if data.get("red_max",0)-data.get("red_min",1)<.02: raise ValueError("Uniform capture")
    if not picture.is_file() or not picture.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"): raise ValueError("Missing PNG")
    data["png_sha256"]=sha(picture.read_bytes())
    return data
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot",required=True,help="absolute trusted local executable; console wrapper on Windows")
    a=p.parse_args(); g=Path(a.godot)
    if not g.is_absolute() or not g.is_file(): p.error("choose existing trusted absolute executable")
    g=g.resolve(); out=Path(tempfile.mkdtemp(prefix="mathdot-native-gpu-smoke-")); print(f"output: {out}",flush=True)
    results=[]
    for name, pins in FIXTURES.items():
        dest=out/name; dest.mkdir()
        try:
            for file,pin in zip(NAMES,pins,strict=True):
                data=(HERE.parent/name/"fixture"/file).read_bytes().replace(b"\r\n",b"\n")
                if sha(data)!=pin: raise ValueError(f"{name}/{file} changed; review fixture")
                (dest/file).write_bytes(data)
            shutil.copyfile(HERE/"smoke.gd",dest/"smoke.gd")
            cmd=[str(g),"--path",str(dest),"--rendering-method","forward_plus","--rendering-driver","vulkan","--audio-driver","Dummy","--script","res://smoke.gd","--quit-after","150"]
            proc=subprocess.run(cmd,cwd=dest,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60,check=False)
            log=proc.stdout.decode("utf-8",errors="replace"); (dest/"run.log").write_text(log,encoding="utf-8")
            data=validate(proc.returncode,log,dest/"screen.png")
            results.append({"fixture":name,"status":"pass","data":data})
        except (OSError,ValueError,subprocess.TimeoutExpired) as exc:
            results.append({"fixture":name,"status":"fail","error":str(exc)})
    report={"executable_sha256":sha(g.read_bytes()),"results":results,"scope":"fixed real-render smoke only; no timing or quantitative fidelity"}
    sibling=g.with_name(g.name.replace(".console.exe",".exe"))
    if sibling!=g and sibling.is_file(): report["native_executable_sha256"]=sha(sibling.read_bytes())
    (out/"summary.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2)); return 0 if all(x["status"]=="pass" for x in results) else 1
if __name__=="__main__": raise SystemExit(main())

"""Fixed quantitative GPU fixture: copy only pinned known scenes and bounded local script."""
import argparse, hashlib, json, re, shutil, subprocess, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
FIXTURES={
 "micro":("native-microdetail-reference-fixture",("8693bc3fa8efe174fad7675fa11238982a1b785ca80eaeec21fda419858d52a9","463edfd174adc14dc4ff5317451d73057d4ccd2bd7efbb21916408ff7a117088","13669b9ba91645fc000887ddb9021d40e9d8cb4280e1661be75eadd6b803e2f4")),
 "capped":("native-phase-capped-fixture",("94667081fe1de205a7e235952150a61157c948f4fc75d5be1901e3c3cc650d32","e2f6d557b76a2d5c1416d1e1deaa1efad905118baf274e75b0ab21da8bdf82e2","2f607fe661380cced4e664f5a9fa0de60e053d75c3bb36f483c82366fb7cd2a6"))}
NAMES=("project.godot","main.tscn","footprint.gdshader")
def sha(b): return hashlib.sha256(b).hexdigest()
def repl(s,a,b):
    if s.count(a)!=1: raise ValueError("unexpected shader marker: "+a)
    return s.replace(a,b)
def shader(s,kind):
    s=repl(s,"void fragment() {","uniform float capture_phase = 0.0;\nuniform int capture_mode = -1;\nvoid fragment() {")
    old="float m=animate ? 3.0*mod(TIME,100.0) : 0.0;" if kind=="micro" else "float m=animate ? mod(TIME,100.0)*6.28318530718 : 0.0;"
    s=repl(s,old,"float m=capture_phase;" if kind=="micro" else "float m=capture_phase*6.28318530718;")
    s=repl(s,"if (UV.x<0.5) {" if kind=="micro" else "if(UV.x<0.5) {","if(capture_mode == 0 || (capture_mode < 0 && UV.x < 0.5)) {")
    if not s.rstrip().endswith("}"): raise ValueError("shader ending")
    return s.rstrip()[:-1]+"""    if(capture_mode==2) {
        float t=clamp((UV.x*960.0-0.5)/959.0,0.0,1.0);
        COLOR=vec4(mix(vec3(0.23,0.28,0.32),vec3(0.79,0.83,0.86),t),1.0);
    }
}\n"""
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--godot",required=True);a=p.parse_args()
    g=Path(a.godot)
    if not g.is_absolute() or not g.is_file():p.error("trusted local absolute Godot executable required")
    out=Path(tempfile.mkdtemp(prefix="mathdot-native-gpu-paired-"));print(f"out: {out}",flush=True)
    results=[]
    for kind,(name,pins) in FIXTURES.items():
        d=out/kind;d.mkdir()
        try:
            for f,pin in zip(NAMES,pins,strict=True):
                data=(HERE.parent/name/"fixture"/f).read_bytes().replace(b"\r\n",b"\n")
                if sha(data)!=pin:raise ValueError("fixture changed: "+f)
                (d/f).write_bytes(shader(data.decode(),kind).encode() if f.endswith("gdshader") else data)
            (d/"capture.gd").write_text(repl((HERE/"capture.gd").read_text(encoding="utf-8"),'const KIND = "micro"',f'const KIND = "{kind}"'),encoding="utf-8")
            cmd=[str(g),"--path",str(d),"--rendering-method","forward_plus","--rendering-driver","vulkan","--audio-driver","Dummy","--script","res://capture.gd","--quit-after","1400"]
            proc=subprocess.run(cmd,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240,check=False)
            log=proc.stdout.decode("utf-8",errors="replace");(d/"run.log").write_text(log,encoding="utf-8")
            marks=[x.split("=",1)[1] for x in log.splitlines() if x.startswith("FIXED_GPU_RESULT=")]
            if proc.returncode or len(marks)!=1 or re.search(r"(?m)^(ERROR|SCRIPT ERROR|SHADER ERROR):",log):raise ValueError(f"render failed exit={proc.returncode}, markers={len(marks)}")
            r=json.loads(marks[0]);adapter=r.get("adapter","").lower()
            if r.get("kind")!=kind or r.get("driver")!="vulkan" or r.get("renderer")!="forward_plus" or not adapter or any(s in adapter for s in ("llvmpipe","lavapipe","swiftshader","basic render","software")):raise ValueError("actual Vulkan device not confirmed")
            if len(r.get("records",[]))!=3 or any(len(k.get("frames",[]))!=3 for k in r["records"]):raise ValueError("incomplete captures")
            results.append({"fixture":kind,"status":"rendered","data":r})
        except (ValueError,OSError,subprocess.TimeoutExpired) as exc:results.append({"fixture":kind,"status":"failed","error":str(exc)})
    report={"results":results,"scope":"fixed synthetic paired scalar field, color-space calibrated; GPU timestamps viewport-wide not shader-only","launcher_sha256":sha(g.read_bytes())}
    sib=g.with_name(g.name.replace(".console.exe",".exe"))
    if sib!=g and sib.is_file():report["native_sha256"]=sha(sib.read_bytes())
    (out/"summary.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2));return 0 if all(x["status"]=="rendered" for x in results) else 1
if __name__=="__main__":raise SystemExit(main())

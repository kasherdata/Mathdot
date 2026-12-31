"""Native hardware capture harness. Invoke only in an authorized real graphics session."""
import argparse,pathlib,subprocess,json,sys
p=argparse.ArgumentParser();p.add_argument("--engine",required=True,type=pathlib.Path);p.add_argument("--driver",required=True,choices=["vulkan","d3d12"]);p.add_argument("--out",required=True,type=pathlib.Path);p.add_argument("--scale",type=int,choices=[2,4,8],default=4);p.add_argument("--frames",type=int,default=2);p.add_argument("--parse-only",action="store_true")
a=p.parse_args()
if sys.byteorder!='little':p.error('raw fixture requires little-endian host')
if not 2<=a.frames<=8:p.error("2–8 frames required")
here=pathlib.Path(__file__).resolve().parent;exe=a.engine.resolve();out=a.out.resolve()
if not exe.is_file() or out.exists():p.error("existing engine and new output required")
out.mkdir(parents=True)
base=[str(exe),"--path",str(here)]
def invoke(cmd,log,expected=0,timeout=180):
    x=subprocess.run(cmd,cwd=here,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors="replace",timeout=timeout)
    log.write_text(x.stdout,encoding="utf-8")
    if x.returncode!=expected or "SCRIPT ERROR:" in x.stdout or "Parse Error:" in x.stdout or "Shader compilation failed" in x.stdout:
        raise RuntimeError(f"unexpected process result {log}: {x.returncode}")
    return x.stdout
invoke(base+["--headless","--check-only","--script","res://capture.gd"],out/"parse.log")
if a.parse_only:sys.exit(0)
graphics=base+["--rendering-method","forward_plus","--rendering-driver",a.driver,"--script","res://capture.gd","--"]
for neg in ("interpenetrating","duplicate_layer"):
    log=invoke(graphics+["mode=near","out="+str(out/neg),"negative="+neg,"scale="+str(a.scale),"frames="+str(a.frames)],out/(neg+".log"),4)
    if "DOF_FIXTURE_REFUSED "+neg not in log:raise RuntimeError("ownership refusal not confirmed "+neg)
    if (out/neg).exists():raise RuntimeError("negative produced an artifact")
for mode in ("pin","native","near","focus","far"):
    dest=out/mode
    log=invoke(graphics+["mode="+mode,"out="+str(dest),"scale="+str(a.scale),"frames="+str(a.frames)],out/(mode+".log"),timeout=300)
    rec=[json.loads(x.split("DOF_RECEIPT ",1)[1]) for x in log.splitlines() if x.startswith("DOF_RECEIPT ")]
    caps=[json.loads(x.split("DOF_FRAME ",1)[1]) for x in log.splitlines() if x.startswith("DOF_FRAME ")]
    expected=[256,192] if mode in ("pin","native") else [306*a.scale,242*a.scale]
    if len(rec)!=1 or rec[0]["mode"]!=mode or rec[0]["renderer"]!="forward_plus" or rec[0]["driver"]!=a.driver or rec[0]["size"]!=expected:
        raise RuntimeError("bad driver/size receipt "+mode)
    if rec[0]["dof_quality"]!=3 or rec[0]["dof_shape"]!=2 or rec[0]["dof_jitter"] or rec[0]["native_dof"]!=(mode=="native"):
        raise RuntimeError("native DOF settings mismatch")
    if len(caps)!=a.frames or sorted(x["frame"] for x in caps)!=list(range(a.frames)) or "DOF_DONE "+str(a.frames) not in log:
        raise RuntimeError("missing frames "+mode)
    for x in caps:
        item=dest/("%03d.raw"%x["frame"])
        factor={"rgba16f":8,"rgba32f":16}.get(x["format"],0)
        if not factor or [x["width"],x["height"]]!=expected or x["bytes"]!=factor*expected[0]*expected[1] or item.stat().st_size!=x["bytes"]:
            raise RuntimeError("raw extent/format invalid")
    rec[0]["frames"]=caps
    (dest/"receipt.json").write_text(json.dumps(rec[0],indent=2),encoding="utf-8")
print("Capture finished; use score.py to validate actual HDR color, masks, geometry and projection before comparing.")

"""Native hardware-only capture fixture. No editor, no owner PC unless permitted."""
import argparse,pathlib,subprocess,json,statistics,sys
p=argparse.ArgumentParser();p.add_argument("--engine",required=True,type=pathlib.Path);p.add_argument("--driver",required=True,choices=["vulkan","d3d12"]);p.add_argument("--out",required=True,type=pathlib.Path)
p.add_argument("--jobs",default="native_limiter:1,native_off:1,native_taa:1,native_msaa8:1,standard_limiter:1,standard_off:8,standard_off:16,native_off:4,native_off:8,native_off:16,custom_point:1,custom_point:4,custom_point:8,custom_point:16,specialist:1,mask:1,bound:1")
p.add_argument("--frames",type=int,default=2);p.add_argument("--parse-only",action="store_true");p.add_argument("--bench",action="store_true")
a=p.parse_args();here=pathlib.Path(__file__).resolve().parent;exe=a.engine.resolve();out=a.out.resolve()
if sys.byteorder!="little" or not exe.is_file() or out.exists() or not 2<=a.frames<=8:p.error("little endian, existing engine, new output and 2–8 frames required")
allowed={"native_limiter","native_off","native_taa","native_msaa8","standard_limiter","standard_off","custom_point","specialist","mask","bound"}
jobs=[]
for j in a.jobs.split(","):
    m,s=j.split(":");s=int(s)
    if m not in allowed or s not in (1,2,4,8,16,32):p.error("bad job")
    if m in ("mask","bound","specialist") and s!=1:p.error("specialist diagnostics require base 1x")
    if m in ("native_taa","native_msaa8") and s!=1:p.error("native AA baseline at 1x")
    jobs.append((m,s))
if len(jobs)!=len(set(jobs)):p.error("duplicate jobs")
out.mkdir(parents=True)
base=[str(exe),"--path",str(here)]
def invoke(cmd,log,expect=0,timeout=1200):
    x=subprocess.run(cmd,cwd=here,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors="replace",timeout=timeout)
    log.write_text(x.stdout,encoding="utf-8")
    if x.returncode!=expect or "SCRIPT ERROR:" in x.stdout or "Parse Error:" in x.stdout or "Shader compilation failed" in x.stdout:
        raise RuntimeError(f"process failure: {log}, exit={x.returncode}")
    return x.stdout
invoke(base+["--headless","--check-only","--script","res://capture.gd"],out/"parse.log",timeout=120)
if a.parse_only:sys.exit(0)
graphics=base+["--rendering-method","forward_plus","--rendering-driver",a.driver,"--script","res://capture.gd","--"]
for neg in ["perspective","normal_map","point"]:
    log=invoke(graphics+["mode=specialist","out="+str(out/neg),"negative="+neg,"scale=1","frames="+str(a.frames)],out/(neg+".log"),expect=4)
    if "GLINT_REFUSED "+neg not in log or (out/neg).exists():raise RuntimeError("negative missing or artifact created")
for m,s in jobs:
    name=f"{m}-{s}x";dest=out/name
    log=invoke(graphics+["mode="+m,"out="+str(dest),"scale="+str(s),"frames="+str(a.frames),"bench="+str(int(a.bench))],out/(name+".log"))
    rec=[json.loads(x.split("GLINT_RECEIPT ",1)[1]) for x in log.splitlines() if x.startswith("GLINT_RECEIPT ")]
    if len(rec)!=1 or rec[0]["mode"]!=m or rec[0]["scale"]!=s or rec[0]["size"]!=[256*s,192*s] or rec[0]["driver"]!=a.driver or rec[0]["renderer"]!="forward_plus" or not rec[0]["authored_guard"] or len(rec[0]["patch_manifest"])!=48:
        raise RuntimeError("bad actual renderer/shape receipt")
    if rec[0]["limiter_requested"]!=(m in ("native_limiter","native_taa","native_msaa8","standard_limiter")) or rec[0]["taa"]!=(m=="native_taa") or rec[0]["msaa"]!=(3 if m=="native_msaa8" else 0):raise RuntimeError("requested AA mode mismatch")
    if "GLINT_DONE "+str(a.frames) not in log:raise RuntimeError("incomplete")
    if a.bench:
        samples=[tuple(map(float,x.split()[2:])) for x in log.splitlines() if x.startswith("GLINT_BENCH ")]
        if len(samples)!=160 or any(len(x)!=2 for x in samples):raise RuntimeError("timing missing")
        gpu=[x[0] for x in samples[30:]];cpu=[x[1] for x in samples[30:]]
        if any(x<=0 for x in gpu+cpu):raise RuntimeError("timing unavailable")
        rec[0]["viewport_timing_ms"]={"gpu_median":statistics.median(gpu),"gpu_p90":sorted(gpu)[int(.9*(len(gpu)-1))],"cpu_median":statistics.median(cpu),"count":len(gpu)}
    else:
        caps=[json.loads(x.split("GLINT_FRAME ",1)[1]) for x in log.splitlines() if x.startswith("GLINT_FRAME ")]
        if len(caps)!=a.frames or sorted(x["frame"] for x in caps)!=list(range(a.frames)):raise RuntimeError("missing frame")
        for x in caps:
            f=dest/("%03d.raw"%x["frame"])
            unit={"rgba16f":8,"rgba32f":16}.get(x["format"],0)
            if not unit or x["size"]!=rec[0]["size"] or x["bytes"]!=256*192*s*s*unit or f.stat().st_size!=x["bytes"]:raise RuntimeError("raw size/format mismatch")
        rec[0]["frames"]=caps
    (dest/"receipt.json").write_text(json.dumps(rec[0],indent=2),encoding="utf-8")
print("Completed isolated viewport timing" if a.bench else "Completed actual captures; run score.py")

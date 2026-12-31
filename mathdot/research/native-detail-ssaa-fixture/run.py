"""Native screenshots, one fresh process per AA mode; no timing claims.
Run ONLY after owner allows hardware; always verify the target exe/driver.
"""
import argparse, pathlib, subprocess, json, sys
p=argparse.ArgumentParser()
p.add_argument("--engine", required=True, type=pathlib.Path)
p.add_argument("--out", required=True,type=pathlib.Path)
p.add_argument("--driver",choices=["vulkan","d3d12"],required=True)
p.add_argument("--width",type=int,default=640)
p.add_argument("--height",type=int,default=360)
p.add_argument("--frames",type=int,default=16)
p.add_argument("--modes",default="one,taa,msaa4,msaa8,smaa,native2,native2_taa,ssaa2,ssaa2_taa,ssaa4")
p.add_argument("--parse-only",action="store_true")
p.add_argument("--bench",action="store_true",help="Separate no-readback GPU viewport-timing run")
a=p.parse_args()
here=pathlib.Path(__file__).resolve().parent
exe=a.engine.resolve(); out=a.out.resolve()
if not exe.is_file(): p.error("engine must be existing absolute executable")
if out.exists(): p.error("output folder must be new")
modes=a.modes.split(",")
allowed={"one","taa","msaa4","msaa8","smaa","native2","native2_taa","msaa8_taa","ssaa2","ssaa2_taa","ssaa4","ref8"}
if set(modes)-allowed or len(modes)!=len(set(modes)): p.error("bad or duplicate mode")
if not 64<=a.width<=1920 or not 64<=a.height<=1080 or not 2<=a.frames<=32: p.error("size/frame limit exceeded")
if "ref8" in modes and a.width*a.height>640*360: p.error("8x reference restricted to low-res fixture")
out.mkdir(parents=True)
def call(cmd,log,timeout):
    x=subprocess.run(cmd,cwd=here,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                     text=True,errors="replace",timeout=timeout)
    log.write_text(x.stdout,encoding="utf-8")
    if x.returncode or "SCRIPT ERROR:" in x.stdout or "Parse Error:" in x.stdout:
        raise RuntimeError(f"{log}: exit or script error")
    return x.stdout
base=[str(exe),"--path",str(here)]
call(base+["--headless","--check-only","--script","res://capture.gd"],out/"parse.log",120)
if a.parse_only: sys.exit(0)
for mode in modes:
    dest=out/mode
    # Actual graphics driver; headless dummy displays cannot generate valid captures.
    cmd=base+["--rendering-method","forward_plus","--rendering-driver",a.driver,
              "--script","res://capture.gd","--",
              "mode="+mode,"out="+str(dest),"width="+str(a.width),
              "height="+str(a.height),"frames="+str(a.frames),"bench="+str(int(a.bench))]
    log=call(cmd,out/(mode+".log"),900)
    rec=[json.loads(x.split("SSAA_FIXTURE ",1)[1]) for x in log.splitlines() if x.startswith("SSAA_FIXTURE ")]
    if len(rec)!=1 or rec[0]["mode"]!=mode or rec[0]["driver"]!=a.driver or rec[0]["rendering_method"]!="forward_plus":
        raise RuntimeError("renderer/driver receipt mismatch")
    if "SSAA_FIXTURE_DONE "+str(a.frames) not in log or (not a.bench and len(list(dest.glob("*.png")))!=a.frames):
        raise RuntimeError("incomplete capture")
    if a.bench:
        import statistics
        samples=[tuple(map(float,x.split()[2:])) for x in log.splitlines() if x.startswith("BENCH ")]
        if len(samples)!=160 or any(len(x)!=2 for x in samples): raise RuntimeError("missing timing rows")
        gpu=[x[0] for x in samples[30:]];cpu=[x[1] for x in samples[30:]]
        if any(x<=0 for x in gpu+cpu): raise RuntimeError("timestamps unavailable")
        rec[0]["timing_ms"]={"gpu_median":statistics.median(gpu),"cpu_median":statistics.median(cpu),"gpu_p90":sorted(gpu)[int(.9*(len(gpu)-1))],"samples":len(gpu),"scope":"viewport only, excludes offline resolve/readback"}
    (dest/"receipt.json").write_text(json.dumps(rec[0],indent=2),encoding="utf-8")
print("VIEWPORT TIMINGS COMPLETE" if a.bench else "CAPTURE COMPLETE (not performance timing)")

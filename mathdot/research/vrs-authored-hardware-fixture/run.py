"""Sequential PC-only runner. Requires explicit externally queried adapter capability; never edits source project."""
import argparse,json,re,shutil,subprocess,tempfile,pathlib,math
P=pathlib.Path(__file__).resolve().parent
def parse_cap(args):
    raw=pathlib.Path(args.capability).read_bytes()
    content=raw.decode("utf-16" if raw.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig",errors="replace")
    lines=[x for x in content.splitlines() if x.startswith("adapter=") and args.adapter.casefold() in x.casefold()]
    if len(lines)!=1: raise SystemExit("Require exactly one matching capability-query adapter line")
    line=lines[0]
    if args.backend=="d3d12":
        m=re.search(r"tier=(\d+) tile=(\d+) additional=(\d+)",line)
        if not m: raise SystemExit("D3D12 OPTIONS6 result required")
        tier,tile,additional=map(int,m.groups())
        if tier<2 or tile!=8: raise SystemExit("Pinned D3D12 tile guard: requires Tier2 and actual tile8; tile16 source min/max mismatch needs correction first")
        msaa4=True
    else:
        m=re.search(r"attachment=(\d+) tile=(\d+)x(\d+) min=\S+ max=\S+ base=(\d+) additional=(\d+) msaa4base=(\d+)",line)
        if not m: raise SystemExit("Vulkan query result required")
        att,tile,ty,base,additional,msaa4=map(int,m.groups())
        if not att or not base or tile!=ty or tile not in (8,16): raise SystemExit("Require Vulkan fragment shading rate attachment, base rates and square tile8/16")
    if args.msaa and not msaa4:raise SystemExit("Required 4x MSAA base rates unavailable")
    maxrate=2 if args.msaa or args.cap2 or not additional else 4
    return line,tile,maxrate,additional
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--engine",required=True);p.add_argument("--backend",choices=["d3d12","vulkan"],required=True)
    p.add_argument("--capability",required=True);p.add_argument("--adapter",required=True)
    p.add_argument("--out",required=True);p.add_argument("--width",type=int,default=1920);p.add_argument("--height",type=int,default=1080)
    p.add_argument("--fsr2",action="store_true");p.add_argument("--scale",type=float,default=1.0)
    p.add_argument("--msaa",action="store_true");p.add_argument("--camera",action="store_true")
    p.add_argument("--cap2",action="store_true");p.add_argument("--gpu-index",type=int)
    p.add_argument("--repeats",type=int,default=1);p.add_argument("--cycles",type=int,default=8);p.add_argument("--timeout",type=int,default=300)
    p.add_argument("--scenes",nargs="+",choices=["palace","city","registered","unregistered"],default=["palace","city"])
    p.add_argument("--calibration-only",action="store_true")
    p.add_argument("--full-suite",action="store_true",help="include fixed max and coarse-everywhere negative controls")
    a=p.parse_args()
    if a.fsr2 and a.msaa:raise SystemExit("Separate FSR2 and MSAA runs")
    if a.repeats<1 or a.cycles<1:raise SystemExit("Positive repeats/cycles required")
    if not a.fsr2 and a.scale!=1:raise SystemExit("scale only with FSR2")
    capability,tile,maxrate,additional=parse_cap(a)
    engine=str(pathlib.Path(a.engine).resolve());out=pathlib.Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    if (out/"manifest.json").exists():raise SystemExit("Use a new result directory")
    meta=dict(vars(a));meta.update(capability_line=capability,tile=tile,maxrate=maxrate)
    (out/"manifest.json").write_text(json.dumps(meta,indent=2))
    rows=[]
    # Calibration: no camera motion or temporal scaling. Always separately first.
    for mode in ("off","calibration"):rows.append(("calibration",mode,.02,0,False,1.0,False,False))
    if not a.calibration_only:
        for rep in range(a.repeats):
            scenes=a.scenes if rep%2==0 else a.scenes[::-1]
            for scene in scenes:
                modes=[("off",.02),("static",.02),("guard",.02)]
                # Native code does not query optional coarse-rate capability; avoid unsupported native requests.
                if maxrate==4 and additional and not a.msaa:modes += [("adaptive",.02),("adaptive",.2)]
                if a.full_suite:modes += [("fixed",.02),("coarse",.02)]
                if rep%2:modes=modes[::-1]
                for mode,th in modes:rows.append((scene,mode,th,rep,a.fsr2,a.scale,a.msaa,a.camera))
    summary=[]
    for i,(scene,mode,th,rep,fsr,scale,msaa,camera) in enumerate(rows):
        tag=f"{i:03d}_{scene}_{mode}_{th:g}_r{rep}"
        dest=out/tag;dest.mkdir()
        # fresh process, override is read before first adaptive invocation
        with tempfile.TemporaryDirectory(prefix="mathdot_vrs_") as temp:
            temp=pathlib.Path(temp)
            for name in ("project.godot","run.gd","scene.gdshader"):shutil.copy2(P/name,temp/name)
            (temp/"override.cfg").write_text(f"[rendering]\nvrs/adaptive_threshold={th}\n",encoding="utf-8")
            cmd=[engine,"--path",str(temp),"--rendering-method","forward_plus","--rendering-driver",a.backend,"--verbose","--script","run.gd"]
            if a.gpu_index is not None:cmd[1:1]=["--gpu-index",str(a.gpu_index)]
            cmd+=["--",f"mode={mode}",f"scene={scene}",f"tile={tile}",f"maxrate={maxrate}",f"backend={a.backend}","capability_verified=1",f"width={a.width}",f"height={a.height}",f"fsr2={int(fsr)}",f"scale={scale}",f"msaa={int(msaa)}",f"camera={int(camera)}",f"cycles={a.cycles}",f"out={dest.as_posix()}"]
            (dest/"command.json").write_text(json.dumps(cmd,indent=2))
            with (dest/"engine.log").open("w",encoding="utf-8") as log:
                result=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=a.timeout)
            if result.returncode or not (dest/"timings.json").exists():raise SystemExit(f"Failed {tag}; inspect engine.log, no fabricated result")
            data=json.loads((dest/"timings.json").read_text())
            if fsr:
                log_text=(dest/"engine.log").read_text(encoding="utf-8",errors="replace")
                if "FSR 3D resolution scaling is not available" in log_text or "Falling back to bilinear scaling" in log_text:raise SystemExit("FSR2 fallback detected; row invalid")
            if data["driver"]!=a.backend or a.adapter.casefold() not in data["adapter"].casefold():raise SystemExit(f"Adapter/backend mismatch: {tag}")
            if mode=="adaptive" and (data["threshold"] is None or abs(data["threshold"]-th)>1e-6):raise SystemExit("Adaptive threshold not loaded; row invalid")
            if not math.isfinite(data["gpu_median_ms"]) or data["gpu_median_ms"]<=0:raise SystemExit("GPU timer unavailable; row invalid")
            if not all((dest/f"frame_{k:02d}.png").exists() for k in range(18)):raise SystemExit("Missing actual screenshots")
            data.update(tag=tag,rep=rep,requested_threshold=th)
            summary.append(data);(out/"summary.json").write_text(json.dumps(summary,indent=2))
            print(tag,data["gpu_median_ms"],"ms",flush=True)
            if scene=="calibration" and mode=="calibration":
                from analyze import compare
                check=compare(out,summary[0],data)
                (out/"calibration.json").write_text(json.dumps(check,indent=2))
                if not check["calibration_pattern_suggested_pass"]:raise SystemExit("Calibration heuristic failed; inspect orientation, rate bins, hardware capture before any other rows")
    print("Inspect calibration before interpreting other rows; run analyze.py.",flush=True)
if __name__=="__main__": main()

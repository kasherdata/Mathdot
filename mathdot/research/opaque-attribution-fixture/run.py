"""Sequential PC-only ABBA attribution experiment. No repository edits or auto GPU runs."""
from pathlib import Path
import argparse,tempfile,shutil,subprocess,json,math
P=Path(__file__).resolve().parent
def pairs_for(a):
    base={"grid":1,"layers":1,"lights":1,"pairs":1,"alu":1,"fetch":1,"order":"native","prepass":a.prepass}
    def variant(**k):return dict(base,**k)
    return {
     "triangles":(base,variant(grid=a.grid_high)),
     "fetch_total":(base,variant(pairs=a.pairs_high)),
     "texture_only":(variant(pairs=a.pairs_high,fetch=0),variant(pairs=a.pairs_high,fetch=1)),
     "alu":(base,variant(alu=a.alu_high)),
     "lights":(base,variant(lights=a.lights_high)),
     "layers_count":(variant(layers=1,order="near"),variant(layers=a.layers_high,order="near")),
     "overdraw":(variant(layers=a.layers_high,order="near"),variant(layers=a.layers_high,order="far")),
     "native_group":(variant(layers=a.layers_high,order="near"),variant(layers=a.layers_high,order="native")),
     "prepass_on":(variant(prepass="off",layers=a.layers_high,order="far"),variant(prepass="on",layers=a.layers_high,order="far")),
     "prepass_ssao":(variant(prepass="off",layers=a.layers_high,order="far"),variant(prepass="forced_ssao",layers=a.layers_high,order="far")),
     "prepass_ssr":(variant(prepass="off",layers=a.layers_high,order="far"),variant(prepass="forced_ssr",layers=a.layers_high,order="far")),
    }
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--engine",required=True);p.add_argument("--backend",choices=["d3d12","vulkan"],required=True)
    p.add_argument("--adapter",required=True,help="target GPU name substring")
    p.add_argument("--out",required=True);p.add_argument("--prepass",choices=["off","on","forced_ssao","forced_ssr"],default="on")
    p.add_argument("--factors",nargs="+",choices=["triangles","fetch_total","texture_only","alu","lights","layers_count","overdraw","native_group","prepass_on","prepass_ssao","prepass_ssr"],required=True)
    p.add_argument("--width",type=int,default=1920);p.add_argument("--height",type=int,default=1080);p.add_argument("--tex-size",type=int,default=1024)
    p.add_argument("--grid-high",type=int,default=128);p.add_argument("--pairs-high",type=int,default=32);p.add_argument("--alu-high",type=int,default=256);p.add_argument("--lights-high",type=int,default=32);p.add_argument("--layers-high",type=int,default=8)
    p.add_argument("--warm",type=int,default=60);p.add_argument("--frames",type=int,default=180);p.add_argument("--repeats",type=int,default=1);p.add_argument("--timeout",type=int,default=300);p.add_argument("--gpu-index",type=int)
    a=p.parse_args()
    if a.repeats<1 or a.frames<16 or a.warm<16:raise SystemExit("Invalid repetition/frame count")
    engine=str(Path(a.engine).resolve());out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    if (out/"manifest.json").exists():raise SystemExit("Use a new output directory")
    (out/"manifest.json").write_text(json.dumps(vars(a),indent=2))
    pairs=pairs_for(a);summary=[]
    for factor in a.factors:
        A,B=pairs[factor]
        if A==B:raise SystemExit(f"Factor {factor} has identical levels")
        for rep in range(a.repeats):
            seq=["A","B","B","A"] if rep%2==0 else ["B","A","A","B"]
            for slot,arm in enumerate(seq):
                config=A if arm=="A" else B;tag=f"{factor}_r{rep}_{slot}_{arm}"
                dest=out/tag;dest.mkdir()
                with tempfile.TemporaryDirectory(prefix="mathdot_opaque_") as tmp:
                    tmp=Path(tmp)
                    for name in ("project.godot","run.gd"):shutil.copy2(P/name,tmp/name)
                    setting="true" if config["prepass"]=="on" else "false"
                    (tmp/"override.cfg").write_text("[rendering]\ndriver/depth_prepass/enable="+setting+"\ndriver/depth_prepass/disable_for_vendors=\"\"\nlights_and_shadows/contact_shadow/enabled=false\n",encoding="utf-8")
                    cmd=[engine,"--path",str(tmp),"--rendering-method","forward_plus","--rendering-driver",a.backend,"--verbose","--script","run.gd"]
                    if a.gpu_index is not None:cmd[1:1]=["--gpu-index",str(a.gpu_index)]
                    cmd+=["--",f"backend={a.backend}",f"width={a.width}",f"height={a.height}",f"tex_size={a.tex_size}",f"warm={a.warm}",f"frames={a.frames}",f"out={dest.as_posix()}"]+[f"{k}={v}" for k,v in config.items()]
                    (dest/"command.json").write_text(json.dumps(cmd,indent=2))
                    with (dest/"engine.log").open("w",encoding="utf-8") as log:
                        proc=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=a.timeout)
                    if proc.returncode or not (dest/"result.json").exists():raise SystemExit(f"Failed {tag}; inspect engine.log")
                r=json.loads((dest/"result.json").read_text())
                if r.get("gpu_not_run",True) or r["backend"]!=a.backend or a.adapter.casefold() not in r["adapter"].casefold():raise SystemExit(f"Actual GPU/backend mismatch {tag}")
                if r["prepass"]!=config["prepass"] or r["target"]!=[a.width,a.height]:raise SystemExit("Actual mode or size mismatch")
                if r["viewport_gpu_ms"].get("n",0)<16 or not math.isfinite(r["viewport_gpu_ms"]["p50"]) or r["viewport_gpu_ms"]["p50"]<=0:raise SystemExit("GPU timer unavailable")
                if not (dest/"frame.png").exists():raise SystemExit("Missing actual frame")
                r.update(factor=factor,rep=rep,slot=slot,arm=arm,tag=tag,requested=config)
                summary.append(r);(out/"summary.json").write_text(json.dumps(summary,indent=2))
                print(tag,r["viewport_gpu_ms"]["p50"],"ms","markers OK" if r["attribution_valid"] and r["opaque_marker_seen"] else "MARKERS UNVERIFIED: need external capture",flush=True)
    print("Done. Analyze paired rows; hardware pipeline counters require separate RGP/PIX capture.",flush=True)
if __name__=="__main__":main()

import json, os, pathlib, random, subprocess, sys, statistics
base=pathlib.Path(__file__).resolve().parent
binary=sys.argv[1]
repeats=int(sys.argv[2]) if len(sys.argv)>2 else 3
cases=[("timer",n,"idle",0) for n in (0,100,1000,10000,100000)]
cases += [("timer",n,"churn",0) for n in (100,1000,10000,100000)]
cases += [("crowd",n,mode,thread) for n in (0,50,100,1000,10000) for mode in ("moving","static") for thread in ((0,1) if n>=1000 else (0,)) if n>0 or mode=="moving"]
rows=[]
(base/"engine_results.jsonl").write_text("")
env=os.environ.copy()
for k in ("cache","data","config"):
    path=base/"xdg"/k
    path.mkdir(parents=True,exist_ok=True)
    env[f"XDG_{k.upper()}_HOME"]=str(path)
for rep in range(repeats):
    order=cases[:]
    random.Random(110112+rep).shuffle(order)
    for case in order:
        cmd=[binary,"--headless","--disable-render-loop","--fixed-fps","60","--path",str(base/"engine"),"--script","bench.gd","--"]+list(map(str,case))
        p=subprocess.run(cmd,env=env,text=True,capture_output=True,timeout=180)
        found=[x[7:] for x in p.stdout.splitlines() if x.startswith("RESULT ")]
        if p.returncode or len(found)!=1: raise RuntimeError((case,p.returncode,p.stdout,p.stderr))
        row=json.loads(found[0]); row["rep"]=rep
        rows.append(row)
        with (base/"engine_results.jsonl").open("a") as f: f.write(json.dumps(row)+"\n")
        print(rep,case,"p50_us",row["frame_us"]["p50"],"p95_us",row["frame_us"]["p95"],"callbacks",row["callbacks"],"fired",row["fired"],flush=True)
print("SUMMARY")
for case in cases:
    rr=[r for r in rows if (r["kind"],r["count"],r["scenario"],int(r["threads"]))==case]
    print(case,"median_of_p50_us",statistics.median(r["frame_us"]["p50"] for r in rr),"median_of_p95_us",statistics.median(r["frame_us"]["p95"] for r in rr),"median_nav_peak_us",statistics.median([p for r in rr for p in r["nav_monitor_us"]] or [0]),"median_position_script_us",statistics.median(r["script_position_update_us_per_frame"] for r in rr), "samples",len(rr))

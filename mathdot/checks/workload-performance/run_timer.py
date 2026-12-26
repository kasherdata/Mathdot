import pathlib, subprocess, random, statistics
base=pathlib.Path(__file__).resolve().parent
cases=[(n,s) for n in (100,1000,10000,100000) for s in ("idle","churn","long","edge")]
rows=[]
for seed in (1,2,3):
    order=cases[:]; random.Random(seed+112).shuffle(order)
    for n,s in order:
        frames=600 if n>=100000 else 1200
        out=subprocess.check_output([str(base/"timer_bench"),str(n),s,str(frames),str(seed)],text=True,timeout=180)
        print(out.strip(),flush=True)
        rows.append(dict(x.split("=") for x in out.split()))
print("SUMMARY")
for n,s in cases:
    rr=[r for r in rows if (int(r["n"]),r["scenario"])==(n,s)]
    print(n,s,{k:statistics.median(float(r[k]) for r in rr) for k in ("scan_p50_us","scan_p95_us","wheel_p50_us","wheel_p95_us","add_mean_us")}, "bad_frames",sum(int(r["mismatched_frames"]) for r in rr),"fired",sum(int(r["fired"]) for r in rr),"missed",sum(int(r["missing_on_reference_frame"]) for r in rr),"extra",sum(int(r["extra_on_reference_frame"]) for r in rr))

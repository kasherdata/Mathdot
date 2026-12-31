import pathlib, subprocess, random, statistics
base=pathlib.Path(__file__).resolve().parent
cases=[(n,s,.5) for n in (100,1000,10000) for s in ("moving","static")]
cases += [(1000,s,.5) for s in ("dense","fast","filtered","ties")]
cases += [(10000,s,.5) for s in ("dense","fast")]
cases += [(10000,"moving",1.0),(10000,"moving",2.0)]
rows=[]
for seed in (1,2,3):
    order=cases[:]; random.Random(seed+110).shuffle(order)
    for count,scenario,margin in order:
        out=subprocess.check_output([str(base/"crowd_bench"),str(count),scenario,str(margin),"120",str(seed)],text=True,timeout=120)
        print(out.strip(),flush=True)
        row=dict(x.split("=") for x in out.split());rows.append(row)
print("SUMMARY")
for n,s,m in cases:
    rr=[r for r in rows if (int(r["n"]),r["scenario"],float(r["skin"]))==(n,s,m)]
    d={k:statistics.median(float(r[k]) for r in rr) for k in ("old_full_p50_us","new_full_p50_us","old_full_p95_us","new_full_p95_us","old_search_p50_us","new_search_p50_us","rebuilds","candidate_peak_bytes")}
    print(n,s,m,d,"set_mismatches",sum(int(r["set_mismatches"]) for r in rr),"vel_mismatches",sum(int(r["velocity_mismatches"]) for r in rr),"checks",sum(int(r["checks"]) for r in rr),"max_v_err",max(float(r["max_velocity_error"]) for r in rr))

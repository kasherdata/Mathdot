"""Same-setting paired ABBA comparison of actual captures. No GPU execution."""
import argparse,json,pathlib,statistics
import numpy as np
from PIL import Image
def img(path):return np.asarray(Image.open(path).convert("RGB"),dtype=np.float32)
def visual(a,b):
    if a.shape!=b.shape:raise ValueError("Different screenshot dimensions")
    d=np.abs(a-b)
    return {"mae_code":float(np.mean(d,dtype=np.float64)),"rmse_code":float(np.sqrt(np.mean(d*d,dtype=np.float64))),"max_code":float(d.max()),"pixels_over1_code_pct":float(100*np.mean(np.max(d,axis=2)>1))}
def metric(r,name):
    if name=="viewport_gpu":return r["viewport_gpu_ms"]["p50"]
    if name=="rd_frame_gpu":return r["rd_frame_gpu_ms"].get("p50")
    if name=="wall":return r["wall_ms_per_frame"]
    return r["rd_pass_intervals_ms"].get(name,{}).get("p50")
def engine_counts(r):
    return {k:statistics.median([x[k] for x in r["engine_visible_counters"]]) for k in r["engine_visible_counters"][0]} if r["engine_visible_counters"] else {}
def compare(root,rows):
    rows=sorted(rows,key=lambda x:x["slot"])
    if len(rows)!=4 or "".join(r["arm"] for r in rows) not in ("ABBA","BAAB"):raise ValueError("Incomplete ABBA repetition")
    A=[r for r in rows if r["arm"]=="A"];B=[r for r in rows if r["arm"]=="B"]
    if any(r["target"]!=rows[0]["target"] or r["adapter"]!=rows[0]["adapter"] or r["backend"]!=rows[0]["backend"] for r in rows):raise ValueError("Unmatched target or adapter")
    pairs=[(A[0],B[0]),(A[1],B[1])]
    labels=["viewport_gpu","rd_frame_gpu","wall","Render Opaque Pass","Render Depth Pre-Pass","GI + Render Depth Pre-Pass (Parallel)","Process SSAO","Process SSR","Bake 3D Cluster"]
    metrics={}
    for name in labels:
        aa=[metric(r,name) for r in A];bb=[metric(r,name) for r in B]
        if any(x is None for x in aa+bb):
            metrics[name]={"available":False,"A":aa,"B":bb};continue
        delta=[bb[i]-aa[i] for i in range(2)]
        metrics[name]={"available":True,"A_p50":statistics.median(aa),"B_p50":statistics.median(bb),"paired_delta_ms":delta,"median_delta_ms":statistics.median(delta)}
    captures={r["tag"]:img(root/r["tag"]/"frame.png") for r in rows}
    def v(a,b):return visual(captures[a["tag"]],captures[b["tag"]])
    va=v(A[0],A[1]);vb=v(B[0],B[1]);ab=[v(a,b) for a,b in pairs]
    effect_change=A[0]["prepass"]!=B[0]["prepass"] and ("forced" in A[0]["prepass"] or "forced" in B[0]["prepass"])
    # Deliberately strict display-code parity proxy. Any discrepancy is reported, not hidden.
    bound=max(1.,va["max_code"],vb["max_code"])
    within_repeat_noise=all(x["max_code"]<=bound and x["mae_code"]<=max(.1,va["mae_code"],vb["mae_code"]) for x in ab)
    near_parity=all(x["max_code"]<=1. and x["mae_code"]<=.1 for x in ab)
    marker_ok=all(r["attribution_valid"] and r["opaque_marker_seen"] for r in rows)
    return {"factor":rows[0]["factor"],"rep":rows[0]["rep"],"A_config":A[0]["requested"],"B_config":B[0]["requested"],"A_engine_counters":engine_counts(A[0]),"B_engine_counters":engine_counts(B[0]),"A_A_visual_noise":va,"B_B_visual_noise":vb,"AB_visual":ab,"near_parity":near_parity,"within_repeat_noise":within_repeat_noise,"effect_change_diagnostic_not_parity":effect_change,"attribution_valid":marker_ok,"metrics":metrics,"warning":"Public engine counters are not pixel/vertex shader invocations; actual pipeline counters need external capture. Pass marker intervals are not exclusive hardware execution times."}
def main():
    p=argparse.ArgumentParser();p.add_argument("out");a=p.parse_args();root=pathlib.Path(a.out)
    rows=json.loads((root/"summary.json").read_text());groups={}
    for r in rows:groups.setdefault((r["factor"],r["rep"]),[]).append(r)
    out=[]
    for pair,rr in groups.items():
        q=compare(root,rr);out.append(q);print(json.dumps(q),flush=True)
    (root/"analysis.json").write_text(json.dumps(out,indent=2))
if __name__=="__main__":main()

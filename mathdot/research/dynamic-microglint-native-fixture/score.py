"""Score actual RD native outputs. Required paired mode0/1; optional mode2/3 and CPU reference."""
import argparse,pathlib,json,hashlib
import numpy as np
from PIL import Image,ImageDraw
from prepare import assets,draw_mip,mip_chain,pose32,exact_box_atlas,draw_box
from study import fp,err,picture
from dynamic import query

def load_run(directory):
    p=pathlib.Path(directory);m=json.loads((p/"manifest.json").read_text());return p,m
def cache_levels(p,m,i):
    side=m["base_side"];a=np.fromfile(p/f"visit{i}-cache.rgba16f",dtype="<f2");res=[];off=0
    for _ in range(m['mip_levels']):
        count=side*side*4;res.append(a[off:off+count].reshape(side,side,4));off+=count;side//=2
    assert off==a.size and a.nbytes==m["cache_bytes"]
    if not np.isfinite(a).all():raise ValueError("Nonfinite native cache")
    if not np.all(a[3::4]==1):raise ValueError("All cache alpha must be one")
    return res
def draw(p,i):
    a=np.fromfile(p/f"visit{i}-draw.rgba16f",dtype="<f2").reshape(144,192,4)
    if not np.isfinite(a).all() or not np.all(a[...,3]==1):raise ValueError("Draw invalid")
    return a[..., :3].astype(float)
def mask(p,i):
    a=np.fromfile(p/f"visit{i}-mask.r32u",dtype="<u4").reshape(512,512)
    if not np.all((a==0)|(a==1)):raise ValueError("Mask write incomplete")
    return a.astype(bool)
def mip_check(levels):
    # reconstruct from actual native half level0; per-step compare actual half outputs.
    # Half 1 ULP allowed for GPU expression reordering, never relax without receipt.
    violations=0;max_abs=0
    for a,b in zip(levels,levels[1:]):
        f=a.astype(np.float32)
        want=(np.float32(.25)*(f[::2,::2]+f[::2,1::2]+f[1::2,::2]+f[1::2,1::2])).astype(np.float16)
        u=b.view("<u2").astype(np.int32);v=want.view("<u2").astype(np.int32)
        if np.any(b<0) or np.any(want<0):raise ValueError("Negative radiance")
        violations+=int(np.sum(np.abs(u-v)>1));max_abs=max(max_abs,float(np.max(np.abs(b.astype(float)-want.astype(float)))))
    return {"beyond_one_half_ulp":violations,"max_abs":max_abs}
def timings(m):
    r=m["rows"];sync=np.array([x["total_cpu_sync_us"] for x in r],float)
    vals=[];last_end=-1;last_frame=-1
    for x in r:
        k=x.get("gpu_ns",{})
        if all(n in k for n in ["update_begin","update_end","mip_end","draw_end"]):
            a=np.array([k[n] for n in ["update_begin","update_end","mip_end","draw_end"]],float)
            frame=x.get("gpu_timestamp_frame",-1)
            if a[0]>0 and a[0]>last_end and frame>last_frame and np.all(np.diff(a)>0):
                vals.append(np.diff(a)/1e6);last_end=a[-1];last_frame=frame
    return {"samples":len(r),"gpu_valid":len(vals),"median_gpu_ms_update_mip_draw":np.median(vals,axis=0).tolist() if len(vals)==len(r) else None,"p95_gpu_ms_update_mip_draw":np.percentile(vals,95,axis=0).tolist() if len(vals)==len(r) else None,"median_gpu_total_ms":float(np.median(np.sum(vals,axis=-1))) if len(vals)==len(r) else None,"median_total_cpu_sync_ms":float(np.median(sync)/1000),"p95_total_cpu_sync_ms":float(np.percentile(sync,95)/1000),"memory":{k:m[k] for k in ["mem_before","mem_after","cache_bytes"]}}
def compare(full,sparse,uniform4=None,reference8=None,cpu_ref=False,images=None):
    P,M=load_run(full);Q,N=load_run(sparse);assert M["mode"]==0 and N["mode"]==1 and M["kind"]==N["kind"] and M["explicit"]==N["explicit"]
    assert M["box"]==N["box"]
    assert M["source_sha256"]==N["source_sha256"] and M["cone_sha256"]==N["cone_sha256"]
    kind=M["kind"];w=24 if kind==1 else 16
    runs={"full":(P,M),"sparse":(Q,N)}
    if uniform4:runs["uniform4"]=load_run(uniform4)
    if reference8:runs["reference8"]=load_run(reference8)
    for label,(p,m) in runs.items():
        assert m["kind"]==kind and m["explicit"]==M["explicit"] and m["box"]==M["box"]
        assert m["source_sha256"]==M["source_sha256"] and m["cone_sha256"]==M["cone_sha256"]
        if label=="uniform4":assert m["mode"]==2
        if label=="reference8":assert m["mode"]==3
    if cpu_ref:
        raw,packed=assets(kind)
        assert hashlib.sha256(raw.tobytes()).hexdigest()==M["source_sha256"]
        assert hashlib.sha256(packed.tobytes()).hexdigest()==M["cone_sha256"]
        src=raw.astype(np.float32)*(2/255)-1
        F0=np.array([.86,.48,.15] if kind==1 else [.72,.78,.87],np.float32);alpha=.012 if kind==1 else .018
    if images:images=pathlib.Path(images);images.mkdir(parents=True,exist_ok=True)
    rows=[];failure=[]
    for i,t in enumerate([0,1,2,3,4,0]):
        a=cache_levels(P,M,i);b=cache_levels(Q,N,i)
        omitted=mask(Q,i);assert not mask(P,i).any()
        om=np.repeat(np.repeat(omitted,2,0),2,1)
        av=a[0][...,:3];bv=b[0][...,:3]
        omitted_over=int(np.sum(om&(av.max(-1)>.003+2e-6)))
        nonzero=int(np.sum(om&(bv.max(-1)!=0)))
        mismatch=int(np.sum(np.any((av.view("<u2")!=bv.view("<u2")),axis=-1)&~om))
        row={"visit":i,"pose":t,"actual_skip_fraction":float(omitted.mean()),"actual_shades_full":4194304,"actual_shades_sparse":4*int((~om).sum()),"omitted_above_threshold":omitted_over,"omitted_nonzero":nonzero,"non_omitted_bit_mismatch":mismatch,"broad_wrong_skip":int(omitted.sum()) if kind==2 else 0,"mips":{"full":mip_check(a),"sparse":mip_check(b)}}
        pred={};actual={};x,y=fp(t,w);box_checks={}
        for label,(p,m) in runs.items():
            lev=a if label=="full" else b if label=="sparse" else cache_levels(p,m,i)
            act=draw(p,i);actual[label]=act
            # Compare actual raster with actual mips and expected orientation, not assume:
            if m["box"]:
                s=m["base_side"];atlas=np.fromfile(p/f"visit{i}-box.rgba16f",dtype="<f2").reshape(s,s,4)
                assert np.isfinite(atlas).all() and np.all(atlas[...,3]==1) and np.all(atlas>=0)
                ideal=exact_box_atlas(lev[0][...,:3],int(w*s/512)).astype(np.float16)
                bits=atlas[...,:3].view("<u2").astype(np.int32)-ideal.view("<u2").astype(np.int32)
                box_checks[label]={"beyond_one_half_ulp":int(np.sum(np.abs(bits)>1)),"max_abs":float(np.max(np.abs(atlas[...,:3].astype(float)-ideal.astype(float))))}
                oracle=draw_box(atlas[...,:3],x,y,w)
                inv=draw_box(atlas[...,:3],x,y[::-1],w)
            else:
                oracle=draw_mip([v[..., :3] for v in lev],x,y,w)
                inv=draw_mip([v[..., :3] for v in lev],x,y[::-1],w)
            pred[label]={"cpu_from_native_mips_rms":err(act,oracle),"vertical_flip_control_rms":err(act,inv)}
        row["native_draw_sampler_model"]=pred
        row["box_checks"]=box_checks
        delta=np.abs(actual["sparse"]-actual["full"]);row["sparse_vs_full_hdr_max"]=float(delta.max());row["sparse_vs_full_tone_rms"]=err(actual["sparse"],actual["full"])
        if cpu_ref:
            L,V=pose32(t);truth=query(src,L,V,alpha,F0,x,y,w,8)
            row["actual_vs_cpu_exact_area"]={k:err(v,truth) for k,v in actual.items()}
            actual["cpu exact area"]=truth
        if "reference8" in actual:row["actual_vs_native8_mip"]={k:err(v,actual["reference8"]) for k,v in actual.items()}
        if images:
            keys=list(actual);im=Image.new("RGB",(192*len(keys),166),(18,18,18));d=ImageDraw.Draw(im)
            for j,key in enumerate(keys):d.text((192*j+4,4),key,fill="white");im.paste(picture(actual[key]),(192*j,22))
            im.save(images/f"visit{i}.png")
        if omitted_over or nonzero or mismatch or row["broad_wrong_skip"] or any(x["beyond_one_half_ulp"] for x in row["mips"].values()) or any(x["beyond_one_half_ulp"] for x in box_checks.values()) or row["sparse_vs_full_hdr_max"]>.0032 or any(x["cpu_from_native_mips_rms"][0]>.001 for x in pred.values()):
            failure.append(i)
        rows.append(row)
    repeat={}
    for label,(p,m) in runs.items():
        keys=["cache.rgba16f","draw.rgba16f"]+(["mask.r32u"] if m["mode"]<2 else [])+(["box.rgba16f"] if m["box"] else [])
        if len(m.get("first_last",[]))!=6 or not all(x["exact"] and all(v for v in x["first"].values()) for x in m["first_last"]):failure.append("first frame vs repeated "+label)
        repeat[label]={k:hashlib.sha256((p/f"visit0-{k}").read_bytes()).digest()==hashlib.sha256((p/f"visit5-{k}").read_bytes()).digest() for k in keys}
        if not all(repeat[label].values()):failure.append("repeat "+label)
    return {"kind":kind,"paired_exact_gates_failed":failure,"repeat":repeat,"rows":rows,"timings":{k:timings(m) for k,(p,m) in runs.items()}}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--full",required=True);p.add_argument("--sparse",required=True);p.add_argument("--uniform4");p.add_argument("--reference8");p.add_argument("--cpu-ref",action="store_true");p.add_argument("--images");a=p.parse_args()
    out=compare(a.full,a.sparse,a.uniform4,a.reference8,a.cpu_ref,a.images);print(json.dumps(out,indent=2));raise SystemExit(bool(out["paired_exact_gates_failed"]))

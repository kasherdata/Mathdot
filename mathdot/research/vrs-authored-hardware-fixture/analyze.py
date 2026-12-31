"""Analyze actual captured PNGs; no render. Python 3 + NumPy + Pillow."""
import argparse,json,re,pathlib
import numpy as np
from PIL import Image
def rgb(path):
    return np.asarray(Image.open(path).convert("RGB"),dtype=np.float32)/255.0
def rm(a):return float(np.sqrt(np.mean(a*a,dtype=np.float64)))
def face_mask(w,h,f,camera):
    shift=4*np.sin(2*np.pi*f/18) if camera else 0
    x=(np.arange(w)+.5)*192/w+shift;y=(np.arange(h)+.5)*128/h
    return ((x[None,:]-(45+3*f))/11.2)**2+((y[:,None]-57)/17.5)**2<1
def rate_info(folder,row,frame):
    p=folder/f"map_{frame:02d}.png"
    if not p.exists():p=folder/"map_last.png"
    if not p.exists():return None
    a=np.asarray(Image.open(p).convert("RGB"))
    m=re.fullmatch(r"\((\d+),\s*(\d+)\)",row["input_assumed"])
    if not m:raise ValueError("Invalid input assumed dimensions")
    iw,ih=map(int,m.groups());t=int(row["tile"])
    if a.shape[:2]!=((ih+t-1)//t,(iw+t-1)//t):raise ValueError("Rate map dimensions inconsistent with tile")
    if not np.isin(a[:,:,:2],[0,128,255]).all():raise ValueError("Non-source-compatible rate bins")
    rx=np.where(a[:,:,0]<64,1,np.where(a[:,:,0]<192,2,4))
    ry=np.where(a[:,:,1]<64,1,np.where(a[:,:,1]<192,2,4))
    if np.any(np.maximum(rx,ry)>2*np.minimum(rx,ry)):raise ValueError("Unsupported elongated rate")
    weights=np.minimum(t,iw-np.arange(a.shape[1])*t)[None,:]*np.minimum(t,ih-np.arange(a.shape[0])*t)[:,None]
    return {"area_work":float(np.sum(weights/(rx*ry))/(iw*ih)),"fine_area":float(np.sum(weights[(rx==1)&(ry==1)])/(iw*ih))}
def compare(root,ref,row):
    sq=0.;n=0;temp_sq=0.;temp_n=0;face_sq=0.;face_n=0;worst=0.;p95=[];maxerr=0.;changed=0;last=None
    w,h=int(row["width"]),int(row["height"]);cal=[]
    rate_maps=[]
    for f in range(18):
        a=rgb(root/ref["tag"]/f"frame_{f:02d}.png");b=rgb(root/row["tag"]/f"frame_{f:02d}.png")
        if a.shape!=b.shape or a.shape[:2]!=(h,w):raise ValueError("Mismatched screenshot dimensions")
        d=b-a; sq+=float(np.sum(d*d,dtype=np.float64));n+=d.size
        worst=max(worst,rm(d));me=np.max(np.abs(d),axis=2);maxerr=max(maxerr,float(me.max()));p95.append(float(np.quantile(me,.95)));changed+=int(np.count_nonzero(me>1/255+1e-7))
        m=face_mask(w,h,f,row["camera"]);v=d[m];face_sq+=float(np.sum(v*v,dtype=np.float64));face_n+=v.size
        if last is not None:
            td=d-last;temp_sq+=float(np.sum(td*td,dtype=np.float64));temp_n+=td.size
        last=d
        r=rate_info(root/row["tag"],row,f)
        if r:rate_maps.append(r)
        if row["scene"]=="calibration":
            # Exclude boundary tiles and output edge; static unscaled calibration only.
            t=2*int(row["tile"]);mx=w//2;my=h//2
            if mx<=2*t or my<=2*t:raise ValueError("Calibration resolution too small")
            cal.append([rm(d[t:my-t,t:mx-t]),rm(d[t:my-t,mx+t:w-t]),rm(d[my+t:h-t,t:mx-t]),rm(d[my+t:h-t,mx+t:w-t])])
    ret={"tag":row["tag"],"reference":ref["tag"],"display_rgb_rms":float(np.sqrt(sq/n)),"worst_frame_rms":worst,"mean_frame_p95_max_channel":float(np.mean(p95)),"max_channel":maxerr,"pixel_frames_over_1_code":changed,"face_core_rms":float(np.sqrt(face_sq/max(face_n,1))),"temporal_error_rms":float(np.sqrt(temp_sq/max(temp_n,1))),"gpu_ms":row["gpu_median_ms"],"gpu_ms_reference":ref["gpu_median_ms"],"gpu_frame_ratio":row["gpu_median_ms"]/ref["gpu_median_ms"],"map_cpu_ms":row["map_cpu_median_ms"]}
    if rate_maps:ret.update(mean_area_work=float(np.mean([r["area_work"] for r in rate_maps])),mean_fine_area=float(np.mean([r["fine_area"] for r in rate_maps])))
    if cal:
        q=np.mean(cal,axis=0).tolist();ret["calibration_quadrant_rms_TL_TR_BL_BR"]=q
        ret["calibration_pattern_suggested_pass"]=bool(q[3]<.004 and min(q[:3])>.01)
        ret["calibration_warning"]="Visual/capture validation still required; this heuristic does not read back actual packed hardware rate image."
    return ret
def key(r):
    return tuple(r[k] for k in ("scene","width","height","fsr2_requested","scale","msaa","camera","rep"))
def main():
    p=argparse.ArgumentParser();p.add_argument("out");a=p.parse_args();root=pathlib.Path(a.out)
    rows=json.loads((root/"summary.json").read_text());refs={key(r):r for r in rows if r["mode"]=="off"}
    results=[]
    for r in rows:
        if r["mode"]=="off":continue
        if key(r) not in refs:raise SystemExit("No matching full-rate reference")
        out=compare(root,refs[key(r)],r);results.append(out);print(json.dumps(out),flush=True)
    (root/"analysis.json").write_text(json.dumps(results,indent=2))
if __name__=="__main__":main()

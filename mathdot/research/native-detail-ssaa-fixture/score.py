"""Display-linear box filtering of LDR native screenshot samples.
Reference is a finite raster supersample, not path tracing or converged truth.
Requires NumPy and Pillow, no GPU. Run --self-test first.
"""
import argparse, pathlib,json
import numpy as np
from PIL import Image,ImageDraw
def decode(a): return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def encode(a):
    a=np.clip(a,0,1)
    return np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)
def box(a,f):
    h,w,c=a.shape
    if (h%f or w%f or c!=3): raise ValueError("bad box dimensions")
    return a.reshape(h//f,f,w//f,f,3).mean(axis=(1,3),dtype=np.float64)
def png(a): return Image.fromarray(np.rint(encode(a)*255).astype(np.uint8),"RGB")
def read_render(p,f,h,w):
    with Image.open(p) as im:
        if im.size!=(w*f,h*f) or im.mode not in ("RGB","RGBA"): raise ValueError(f"bad format {p}: {im.size}/{im.mode}")
        if im.mode=="RGBA" and np.min(np.asarray(im)[:,:,3])!=255: raise ValueError(f"non-opaque frame {p}")
        a=np.asarray(im.convert("RGB"),dtype=np.float64)/255
    return box(decode(a),f)
def err(a,b):
    d=np.mean((a-b)**2,axis=-1).ravel()
    n=max(1,int(np.ceil(len(d)*.01)))
    return [float(np.sqrt(d.mean())),float(np.sqrt(np.partition(d,-n)[-n:].mean()))]
def self_test():
    a=np.array([[[0.,0.,0.],[1.,1.,1.]],[[0.,0.,0.],[1.,1.,1.]]])
    assert np.allclose(box(a,2),.5)
    assert abs(encode(np.array(.5))-.735356983)<1e-8
    assert np.max(np.abs(decode(encode(np.linspace(0,1,1001)))-np.linspace(0,1,1001)))<2e-15
    assert err(a,a)==[0.,0.]
    b=a.copy(); b[0,0]=.5
    assert np.allclose(err(a,b),[.25,.5])
    print("PASS display-linear box, gamma, RMS/tail controls")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--captures",type=pathlib.Path)
    p.add_argument("--reference",choices=["ssaa4","ref8"],default="ssaa4")
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test: self_test();return
    if a.captures is None: p.error("--captures required")
    root=a.captures
    modes=sorted(x.name for x in root.iterdir() if (x/"receipt.json").is_file())
    if not set(("one",a.reference)).issubset(modes): raise ValueError("one/reference missing")
    one=json.loads((root/"one/receipt.json").read_text())
    w,h=one["size"]
    if min(w,h)<64: raise ValueError("capture dimensions")
    iref=4 if a.reference=="ssaa4" else 8
    frames=sorted(x.name for x in (root/"one").glob("*.png"))
    if len(frames)<2: raise ValueError("not enough frames")
    fac={"ssaa2":2,"ssaa2_taa":2,"ssaa4":4,"ref8":8}
    # Center-left fixed medallion region; human motion/near-edge visual review still required.
    region=(slice(int(h*.12),int(h*.86)),slice(int(w*.20),int(w*.60)))
    out=root/("scores-vs-"+a.reference)
    out.mkdir(exist_ok=False)
    rows={}
    prev={}
    prev_ref=None
    for frame in frames:
        ref=read_render(root/a.reference/frame,iref,h,w)
        if np.std(ref)<.015: raise ValueError("blank/invalid reference")
        pictures={}
        for m in modes:
            if sorted(x.name for x in (root/m).glob("*.png"))!=frames: raise ValueError("missing frame")
            im=read_render(root/m/frame,fac.get(m,1),h,w)
            if np.std(im)<.015: raise ValueError("blank capture "+m)
            residual=im-ref
            row={"frame":frame,"rms_tail":err(im,ref),"medallion_rms_tail":err(im[region],ref[region])}
            if prev_ref is not None: row["temporal_residual_rms"]=err(residual,prev[m])[0]
            rows.setdefault(m,[]).append(row)
            prev[m]=residual
            pictures[m]=png(im)
        # Full-resolution sheet, no added resampling of the benchmark.
        if frame in [frames[0],frames[len(frames)//2],frames[-1]]:
            cols=3; sh=Image.new("RGB",(w*cols,(h+22)*((len(modes)+cols-1)//cols)),(16,16,16));d=ImageDraw.Draw(sh)
            for j,m in enumerate(modes):
                x=j%cols*w;y=j//cols*(h+22);d.text((x+5,y+4),m,fill="white");sh.paste(pictures[m],(x,y+22))
            sh.save(out/("sheet-"+frame))
        prev_ref=ref
    summary={}
    for m,rs in rows.items():
        summary[m]={"rms":float(np.mean([r["rms_tail"][0] for r in rs])),"worst1pct":float(np.mean([r["rms_tail"][1] for r in rs])),
                    "medallion_rms":float(np.mean([r["medallion_rms_tail"][0] for r in rs])),
                    "temporal_residual_rms":float(np.mean([r["temporal_residual_rms"] for r in rs[1:]]))}
    (out/"score.json").write_text(json.dumps({"reference":a.reference,"summary":summary,"rows":rows},indent=2))
    print(json.dumps(summary,indent=2))
if __name__=="__main__": main()

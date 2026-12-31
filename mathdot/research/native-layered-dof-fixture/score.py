"""Actual native HDR capture acceptance and 4D CPU reference. No GPU timing claims."""
import argparse,pathlib,json
import numpy as np
from PIL import Image, ImageDraw
from scipy.signal import fftconvolve
from scene_model import W,H,X,Y,K,pts,layer,integrate,ray

PAD=25
def raw(path,frame,expected):
    receipt=json.loads((path/"receipt.json").read_text())
    r=next(x for x in receipt["frames"] if x["frame"]==frame)
    if [r["width"],r["height"]]!=expected or not receipt["hdr_2d"]:raise ValueError("wrong dimensions/encoding contract")
    dtype={"rgba16f":"<f2","rgba32f":"<f4"}.get(r["format"])
    if not dtype:raise ValueError("unknown format")
    b=(path/("%03d.raw"%frame)).read_bytes()
    if len(b)!=r["bytes"]:raise ValueError("wrong byte count")
    a=np.frombuffer(b,dtype=dtype).reshape(expected[1],expected[0],4).astype(np.float32)
    if not np.isfinite(a).all() or a.min()<-0.002:raise ValueError("invalid HDR")
    return a
def validate_layer(a,i,t,s):
    xx=(np.arange((W+2*PAD)*s,dtype=np.float32)+.5)/s-PAD
    yy=(np.arange((H+2*PAD)*s,dtype=np.float32)+.5)/s-PAD
    x,y=np.meshgrid(xx,yy)
    mask,c=layer(i,x,y,t)
    alpha=a[...,3]
    if np.any(np.minimum(np.abs(alpha),np.abs(alpha-1))>.002):raise ValueError("alpha not binary; unsupported coverage")
    actual=alpha>.5
    mism=float(np.mean(actual!=mask))
    ac=actual&mask
    if not ac.any():raise ValueError("no overlapping layer content")
    err=np.abs(a[...,:3][ac]-c[ac])/(1+np.abs(c[ac]))
    p99=float(np.quantile(err,.99));mean=float(err.mean());tails=float(np.mean(err>.03))
    if mism>.002 or p99>.004 or mean>.001 or tails>.001:
        raise ValueError(f"layer {i} actual source differs from CPU calibration: mask {mism}, p99 {p99}, mean {mean}, tail {tails}")
    if i==2 and (a[...,:3].max()<8 or not actual.all()):raise ValueError("far HDR clipping or incomplete opaque far card")
    return {"mask_disagreement":mism,"color_p99_rel":p99,"color_mean_rel":mean,"color_tail_gt_0_03":tails,"max_hdr":float(a[...,:3].max())}
def premult(a):
    # Binary alpha required and validated; no premult-vs-straight ambiguity at 0/1.
    m=(a[...,3]>.5).astype(np.float32)
    return np.concatenate((a[...,:3]*m[...,None],m[...,None]),-1)
def disk(r,s):
    rad=abs(r)*s; R=int(np.ceil(rad))
    y,x=np.mgrid[-R:R+1,-R:R+1]
    k=((x*x+y*y)<=rad*rad).astype(np.float32);return k/k.sum()
def down(a,s):
    return a.reshape(H,s,W,s,a.shape[-1]).mean(axis=(1,3),dtype=np.float64)
def compose(p):
    return p[0][...,:3]+(1-p[0][...,3,None])*(p[1][...,:3]+(1-p[1][...,3,None])*p[2][...,:3])
def layered(layers,s):
    results=[]
    for i,a in enumerate(layers):
        a=premult(a)
        if i!=1:
            k=disk(K[i],s)
            a=np.stack([fftconvolve(a[...,j],k,mode="same") for j in range(4)],-1)
        cropped=a[PAD*s:(PAD+H)*s,PAD*s:(PAD+W)*s]
        cropped=np.maximum(cropped,0);cropped[...,3]=np.clip(cropped[...,3],0,1)
        results.append(cropped)
    # Correct film compositing order for exact focus-plane masks; remaining lens correlation not solved.
    return down(compose(results),s)
def actual_layer_rays(layers,s,table):
    out=np.zeros((H,W,3),np.float64)
    for fx,fy,ax,ay in table:
        picks=[]
        for i,k in enumerate(K):
            ix=np.floor((X+fx+k*ax+PAD)*s).astype(int)
            iy=np.floor((Y+fy+k*ay+PAD)*s).astype(int)
            if np.min(ix)<0 or np.max(ix)>=layers[i].shape[1] or np.min(iy)<0 or np.max(iy)>=layers[i].shape[0]:
                raise ValueError("insufficient guard band")
            picks.append(layers[i][iy,ix])
        out+=np.where(picks[0][...,3,None]>.5,picks[0][...,:3],np.where(picks[1][...,3,None]>.5,picks[1][...,:3],picks[2][...,:3]))
    return out/len(table)
def tone(c):return np.maximum(c,0)/(1+np.maximum(c,0))
def image(c):
    c=tone(c);c=np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
    return Image.fromarray(np.rint(np.clip(c,0,1)*255).astype(np.uint8))
def err(a,b):
    d=np.mean((tone(a)-tone(b))**2,-1);n=int(np.ceil(d.size*.01))
    return [float(np.sqrt(d.mean())),float(np.sqrt(np.partition(d.ravel(),-n)[-n:].mean()))]
def self_test():
    for s in (2,4,8):
        k=disk(K[0],s)
        assert abs(k.sum()-1)<2e-6
        assert np.max(np.abs(k-k[::-1,::-1]))==0
    p=[np.zeros((1,1,4)) for _ in range(3)]
    p[0][...,3]=.25;p[0][...,:3]=.25*np.array([1,0,0]);p[1][...,3]=.5;p[1][...,:3]=.5*np.array([0,1,0]);p[2][...,:3]=[0,0,1]
    assert np.allclose(compose(p),[[[.25,.375,.375]]])
    # Exact transparent RGB discard and opaque retention.
    x=np.array([[[7,3,1,0],[2,4,6,1]]],np.float32)
    assert np.allclose(premult(x),[[[0,0,0,0],[2,4,6,1]]])
    # Native raw model calibration: source synthetic known shader values in F16, no graphics claim.
    for i in range(3):
        s=2;xx=(np.arange((W+2*PAD)*s,dtype=np.float32)+.5)/s-PAD;yy=(np.arange((H+2*PAD)*s,dtype=np.float32)+.5)/s-PAD;x,y=np.meshgrid(xx,yy)
        m,c=layer(i,x,y,0);a=np.concatenate((c*m[...,None],m[...,None]),-1).astype(np.float16).astype(np.float32)
        validate_layer(a,i,0,s)
        broken=a.copy();broken[...,3]=1-broken[...,3]
        try:validate_layer(broken,i,0,s)
        except ValueError:pass
        else:raise AssertionError("bad layer accepted")
    print("PASS disk symmetry/normalization, premult/compose, ideal half capture calibration controls")
def run():
    p=argparse.ArgumentParser();p.add_argument("--captures",type=pathlib.Path);p.add_argument("--self-test",action="store_true");p.add_argument("--rays",type=int,choices=[64,128,256,512],default=512);a=p.parse_args()
    if a.self_test:self_test();return
    if a.captures is None:p.error("--captures required")
    root=a.captures; modes=("pin","native","near","focus","far")
    receipts={m:json.loads((root/m/"receipt.json").read_text()) for m in modes}
    expected_mask={"pin":7,"native":7,"near":1,"focus":2,"far":4}
    s=receipts["near"]["scale"];n=len(receipts["pin"]["frames"])
    if not all(r["renderer"]=="forward_plus" and r["driver"]==receipts["pin"]["driver"] and r["scale"]==s and r["mask"]==expected_mask[m] and r["transparent"]==(m in ("near","focus","far")) and len(r["frames"])==n for m,r in receipts.items()):
        raise ValueError("receipt/ownership mismatch")
    if s not in (2,4,8):raise ValueError("invalid source scale")
    out=root/"analysis";out.mkdir(exist_ok=False)
    rows=[];prior=None
    for t in range(n):
        ls=[raw(root/m,t,[(W+2*PAD)*s,(H+2*PAD)*s]) for m in ("near","focus","far")]
        calibration=[validate_layer(v,i,t,s) for i,v in enumerate(ls)]
        pin=raw(root/"pin",t,[W,H]);nat=raw(root/"native",t,[W,H])
        if np.any(abs(pin[...,3]-1)>.002):raise ValueError("nonopaque pinhole render")
        # Existing DOF composite resets its working color alpha; native viewport is opaque,
        # its returned alpha is diagnostic only. It is never used for layer composition.
        native_alpha=[float(nat[...,3].min()),float(nat[...,3].max())]
        pin=pin[...,:3];nat=nat[...,:3]
        actual_pin,_=ray(X,Y,0.,0.,t)
        pin_delta=err(pin,actual_pin)
        if pin_delta[0]>.003:raise ValueError("native pinhole mismatch")
        if err(pin,nat)[0]<.002:raise ValueError("native DOF appears inactive")
        l=layered(ls,s)
        tab=np.concatenate((pts(a.rays,922),pts(a.rays,994)))
        rr0,_,_=integrate(t,tab[:a.rays]);rr1,_,_=integrate(t,tab[a.rays:])
        rr=.5*(rr0+rr1)
        raster=actual_layer_rays(ls,s,tab)
        outputs={"native pinhole":pin,"native DOF":nat,"complete layers":l,"captured-layer actual ray":raster,"analytic actual ray":rr}
        row={"frame":t,"calibration":calibration,"pin_delta":pin_delta,"native_alpha_range":native_alpha,"reference_split":err(rr0,rr1),"metrics":{k:err(v,rr) for k,v in outputs.items()}}
        if prior is not None:
            row["temporal"]={k:float(np.sqrt(np.mean(((tone(outputs[k])-tone(rr))-(tone(prior[k])-tone(prior["analytic actual ray"])))**2))) for k in outputs}
        prior=outputs
        rows.append(row)
        sh=Image.new("RGB",(W*3,(H+22)*2),(18,18,18));d=ImageDraw.Draw(sh)
        for j,(label,v) in enumerate(outputs.items()):
            x=j%3*W;y=j//3*(H+22);d.text((x+4,y+4),label,fill="white");sh.paste(image(v),(x,y+22))
        sh.save(out/("frame-%03d.png"%t))
        print(json.dumps(row))
    (out/"results.json").write_text(json.dumps({"reference_rays":2*a.rays,"source_scale":s,"rows":rows},indent=2))
if __name__=="__main__":run()

"""Score actual HDR native/custom captures; independent ownership and quality gates.
High-res reference is finite native supersampling, never exact ground truth.
"""
import argparse,pathlib,json,math
import numpy as np
from PIL import Image,ImageDraw
W,H=256,192
Y,X=np.mgrid[:H,:W];X=X+.5;Y=Y+.5
def load(root,name,t):
    r=json.loads((root/name/"receipt.json").read_text())
    s=r["scale"];f=next(v for v in r["frames"] if v["frame"]==t)
    dtype={"rgba16f":"<f2","rgba32f":"<f4"}.get(f["format"])
    if dtype is None:raise ValueError("unknown HDR format")
    image=np.memmap(root/name/("%03d.raw"%t),dtype=dtype,mode="r",shape=(H*s,W*s,4))
    # Check raw in stripes; do not allocate huge float64 whole image.
    for y in range(0,H*s,256):
        a=np.asarray(image[y:y+256])
        if not np.isfinite(a).all() or a[...,:3].min() < -.002:raise ValueError("nonfinite/negative HDR")
    return image,r
def box(image,s):
    # Deterministic linear HDR box before tone/transfer, lower memory at 16x/32x.
    a=np.empty((H,W,3),float)
    for y in range(H):
        a[y]=np.asarray(image[y*s:(y+1)*s,:,:3],dtype=np.float64).reshape(s,W,s,3).mean(axis=(0,2))
    return a
def tone(c):return np.maximum(c,0)/(1+np.maximum(c,0))
def img(c):
    a=tone(c);a=np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)
    return Image.fromarray(np.rint(np.clip(a,0,1)*255).astype(np.uint8))
def e(a,b,mask=None):
    d=np.mean((tone(a)-tone(b))**2,-1);d=d.ravel() if mask is None else d[mask]
    if not len(d):raise ValueError("empty evaluated mask")
    n=max(1,int(np.ceil(len(d)*.01)))
    return [float(np.sqrt(d.mean())),float(np.sqrt(np.partition(d,-n)[-n:].mean()))]
def expected_mask(manifest,t):
    guaranteed=np.zeros((H,W),bool);center_mask=guaranteed.copy()
    ux=X-W/2-.32*t;uy=-(Y-H/2)-.19*t
    for p in manifest:
        dx=ux-p["center"][0];dy=uy-p["center"][1]
        a,b=p["axis"];rx,ry=p["radii"]
        def radius(x,y):return ((a*x+b*y)/rx)**2+((-b*x+a*y)/ry)**2
        center_mask|=radius(dx,dy)<1
        q=np.maximum.reduce([radius(dx+xx,dy+yy) for xx in (-.5,.5) for yy in (-.5,.5)])
        guaranteed|=q<(p["inscribed"]**2+2e-5)
    return guaranteed,center_mask&~guaranteed
def mask_gate(mask,manifest,t):
    expected,sil=expected_mask(manifest,t)
    if np.any(np.minimum(abs(mask),abs(mask-1))>.004):raise ValueError("diagnostic mask not binary")
    m=mask>.5
    if np.any(m&~expected):raise ValueError("shader accepted outside conservative authored full-pixel support")
    if np.any(m&sil):raise ValueError("silhouette unexpectedly accepted")
    if not m.any() or not sil.any():raise ValueError("no positive or silhouette control")
    return m,int(sil.sum()),int(expected.sum())
def selftest():
    a=np.zeros((2,2,4),np.float32);a[:,1,:3]=1
    assert np.allclose(a[...,:3].mean(axis=(0,1)),.5)
    m=[{"center":[0,0],"radii":[5,5],"axis":[1,0],"inscribed":.998}]
    expected,sil=expected_mask(m,0)
    ok,s,c=mask_gate(expected.astype(float),m,0)
    assert ok.any() and s>0
    bad=expected.astype(float);bad[0,0]=1
    try:mask_gate(bad,m,0)
    except ValueError:pass
    else:raise AssertionError("silhouette guard failed")
    assert e(np.ones((2,2,3)),np.ones((2,2,3)))==[0.,0.]
    print("PASS CPU image metric/linear box/ownership and corruption controls")
def main():
    p=argparse.ArgumentParser();p.add_argument("--captures",type=pathlib.Path);p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:selftest();return
    if a.captures is None:p.error("--captures required")
    root=a.captures
    names=sorted(x.name for x in root.iterdir() if (x/"receipt.json").exists())
    required={"native_limiter-1x","native_off-1x","native_off-8x","native_off-16x","custom_point-1x","custom_point-4x","custom_point-8x","custom_point-16x","specialist-1x","mask-1x","bound-1x"}
    if not required<=set(names):raise ValueError("missing required native/custom captures")
    records={m:json.loads((root/m/"receipt.json").read_text()) for m in names}
    n=len(records["native_off-1x"]["frames"])
    if not all(v["driver"]==records["native_off-1x"]["driver"] and v["renderer"]=="forward_plus" and v["patch_manifest"]==records["native_off-1x"]["patch_manifest"] and len(v["frames"])==n for v in records.values()):
        raise ValueError("receipt mismatch")
    nr="native_off-32x" if "native_off-32x" in names else "native_off-16x"
    cr="custom_point-32x" if "custom_point-32x" in names else "custom_point-16x"
    nrlo="native_off-16x" if nr.endswith("32x") else "native_off-8x"
    crlo="custom_point-16x" if cr.endswith("32x") else "custom_point-8x"
    sr="standard_off-32x" if "standard_off-32x" in names else ("standard_off-16x" if "standard_off-16x" in names else None)
    srlo="standard_off-16x" if sr and sr.endswith("32x") else "standard_off-8x"
    out=root/"analysis";out.mkdir(exist_ok=False)
    rows=[];prior=None
    for t in range(n):
        resolved={}
        for m in names:
            im,r=load(root,m,t);resolved[m]=box(im,r["scale"])
        diag=resolved["mask-1x"]
        if np.max(np.abs(diag-diag[...,:1]))>.004:raise ValueError("mask RGB mismatch")
        mask,sil,elig=mask_gate(diag[...,0],records["mask-1x"]["patch_manifest"],t)
        native=resolved[nr];custom=resolved[cr]
        point=resolved["custom_point-1x"];special=resolved["specialist-1x"]
        fallback=np.abs(point-special)[~mask]
        fallback_max=float(np.max(fallback/(1+abs(point[~mask]))))
        if fallback_max>.002:raise ValueError("specialist refusal changed fallback")
        hybrid=resolved["custom_point-4x"].copy();hybrid[mask]=special[mask]
        # Native-vs-custom calibration separate; no unsupported cross-reference if mismatch.
        limiter_delta=e(resolved["native_off-1x"],resolved["native_limiter-1x"])
        if limiter_delta[0]<1e-5:raise ValueError("native limiter appears inactive on authored glint scene")
        calibration=e(resolved["native_off-1x"],point)
        cross_ok=calibration[0]<=.003 and calibration[1]<=.025
        nconv=e(native,resolved[nrlo],mask);cconv=e(custom,resolved[crlo],mask)
        ref_ok=nconv[0]<.02 and cconv[0]<.02
        b=resolved["bound-1x"]
        if np.max(np.abs(b[~mask]))>.004:raise ValueError("bound not zero in refusal")
        # Diagnostic tolerance includes finite reference difference and declared half/FP allowance.
        # Not a formal GPU proof; always report any observations, never silently widen.
        error=np.abs(special-custom)
        slack=np.abs(custom-resolved[crlo])+.005
        viol=int(np.sum((error>b+slack)[mask]))
        metric_names=[m for m in names if m not in ("mask-1x","bound-1x")]
        outputs={m:resolved[m] for m in metric_names};outputs["hybrid external 16+specialist"]=hybrid
        standard_split=e(resolved[sr],resolved[srlo],mask) if sr and srlo in resolved else None
        if sr is None:
            outputs={m:v for m,v in outputs.items() if not m.startswith("standard")}
        refs={m:(resolved[sr] if m.startswith("standard") else (native if m.startswith("native") else custom)) for m in outputs}
        row={"frame":t,"accepted":int(mask.sum()),"silhouette_refused":sil,"possible_full_patch":elig,"fallback_relative_max":fallback_max,"native_custom_calibration":calibration,"native_limiter_delta":limiter_delta,"standard_reference_split_eligible":standard_split,"cross_renderer_comparison_ok":cross_ok,"reference_converged_gate":ref_ok,"native_ref_split_eligible":nconv,"custom_ref_split_eligible":cconv,"bound_observed_channel_excess":viol,
             "metrics":{m:{"full":e(v,refs[m]),"eligible":e(v,refs[m],mask)} for m,v in outputs.items()}}
        if prior is not None:
            row["temporal_residual_rms"]={m:float(np.sqrt(np.mean(((tone(v)-tone(refs[m]))-(tone(prior[0][m])-tone(prior[1][m])))**2))) for m,v in outputs.items()}
        prior=(outputs,refs)
        # User-readable picture ledger; render actual native/custom separately.
        panels=[("native roughness limiter",resolved["native_limiter-1x"]),("native high-res reference",native),("custom point",point),("custom specialist",special),("external hybrid",hybrid),("custom high-res reference",custom)]
        sh=Image.new("RGB",(3*W,2*(H+22)),(12,12,12));d=ImageDraw.Draw(sh)
        for j,(label,pic) in enumerate(panels):
            x=j%3*W;y=j//3*(H+22);d.text((x+4,y+4),label,fill="white");sh.paste(img(pic),(x,y+22))
        sh.save(out/("frame-%03d.png"%t))
        rows.append(row);print(json.dumps(row))
    (out/"results.json").write_text(json.dumps({"native_reference":nr,"custom_reference":cr,"standard_reference":sr,"rows":rows,"disposition":"HOLD if any reference/calibration/guard failure; review visuals and hardware cost"},indent=2))
if __name__=="__main__":main()

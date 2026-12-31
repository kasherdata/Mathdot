"""Godot 4.8 Forward+ DoF source-shaped CPU comparison; no native GPU execution.
Native source pinned bf6c9467. No hidden geometry invented.
"""
import numpy as np, math, json, argparse, pathlib, io, hashlib, base64
from scipy.ndimage import binary_erosion,binary_dilation,distance_transform_edt,sobel
from PIL import Image
GOLDEN=2.39996323
DEPTH_GAP=0.
def half(x):return np.asarray(x,np.float16).astype(np.float32)
def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def tex(a,H,W,dx=0.,dy=0.,phase=.5):
    # input pixel coordinates with exact normalized shader-space shift in input pixels.
    h,w=a.shape[:2];x=(np.arange(W,dtype=np.float64)+phase)*w/W-.5+dx
    y=(np.arange(H,dtype=np.float64)+phase)*h/H-.5+dy
    i=np.floor(x).astype(np.int64);j=np.floor(y).astype(np.int64)
    fx=(x-i).astype(np.float32)[None,:,None];fy=(y-j).astype(np.float32)[:,None,None]
    i0=np.clip(i,0,w-1);i1=np.clip(i+1,0,w-1);j0=np.clip(j,0,h-1);j1=np.clip(j+1,0,h-1)
    q0=a[j0[:,None],i0[None,:]]*(1-fx)+a[j0[:,None],i1[None,:]]*fx
    q1=a[j1[:,None],i0[None,:]]*(1-fx)+a[j1[:,None],i1[None,:]]*fx
    return (q0*(1-fy)+q1*fy).astype(np.float32)
def host_physical(depth,focus,focal_mm,fstop,near=.05,far=4000.):
    # Exact source CameraAttributesPhysical::_update_frustum scale, not exact thin lens diameter.
    u=max(focus*1000.,focal_mm+1.);C=math.hypot(36.,24.)/1500.
    hf=focal_mm+focal_mm*focal_mm/(fstop*C)
    nf=hf*u/(hf+(u-focal_mm))/1000.
    den=hf-(u-focal_mm);ff=hf*u/den/1000. if den else float("inf")
    use_far=ff<far and ff>0;use_near=nf>near
    scale=(focal_mm/(u-focal_mm))*(focal_mm/fstop)/5.*64.
    z=np.maximum(depth,near);d=(z-u/1000.)/z
    out=np.where((d>=0)&use_far,d*scale,np.where((d<0)&use_near,d*scale,0))
    return out.astype(np.float32),32.,{"native_focus_m":u/1000.,"native_blur_amount":scale/64.,"native_near_on":bool(use_near),"native_far_on":bool(use_far),"native_dof_near_m":nf,"native_dof_far_m":ff,"native_coefficient_px":scale}
def aperture_coc(depth,focus,fov_y,height,aperture_radius_m,near=.05):
    # Signed lens-plane radius for actual perspective projection, not native host scale.
    fpx=.5*height/math.tan(math.radians(fov_y)/2)
    z=np.maximum(depth,near)
    # positive far, negative near. Geometry convention screen displacement sign can reverse,
    # disk symmetric. actual radius coefficient independent of depth.
    coefficient=fpx*aperture_radius_m/focus
    return (coefficient*(depth-focus)/z).astype(np.float32),coefficient
def physical_matched(depth,focus,coefficient):
    # CameraAttributesPractical with both transitions=-1, both active, amount coefficient/64.
    # Actual Practical amount property 0..1; refuse >64 rather than silently violate.
    if coefficient<=0 or coefficient>64:raise ValueError("Matched native practical physical scale outside 0..1")
    z=np.maximum(depth,1e-6)
    return (coefficient*(z-focus)/z).astype(np.float32),32.
def practical_hold(depth,subject_alpha,depth_ref,focus,coefficient,bg_depth=None):
    # Strong authored ordinary focus-safe far-only control. Subject depth quantile from actual
    # pinhole known coverage, not from reference target colors; max blurred background radius
    # matched to actual lens median depth. No new engine behavior.
    z=depth[(subject_alpha>.5)&np.isfinite(depth)&(depth>0)]
    end=max(focus,float(np.quantile(z,.99))) if z.size else focus
    bg=depth[(subject_alpha<.01)&np.isfinite(depth)&(depth>end)] if bg_depth is None else bg_depth[np.isfinite(bg_depth)&(bg_depth>end)]
    far=float(np.median(bg)) if bg.size else end+1.
    blur=min(64.,max(0.,coefficient*(far-focus)/far))
    transition=max(.001,far-end)
    x=smooth(end,end+transition,depth)*blur
    return x.astype(np.float32),blur,{"far_begin":end,"far_transition":transition,"amount":blur/64.,"near_enabled":False,"matched_reference_background_median":far}
def practical_far_physical_hold(depth,subject_alpha,focus,coefficient,bg_depth=None):
    # Existing CameraAttributesPractical: far negative transition, near disabled with
    # positive transition, far_begin protected subject depth, amount independently matched
    # to lens radius at real background median. No renderer change.
    z=depth[(subject_alpha>.5)&np.isfinite(depth)&(depth>0)]
    begin=max(focus,float(np.quantile(z,.99))) if len(z) else focus
    bg=depth[(subject_alpha<.01)&np.isfinite(depth)&(depth>begin)] if bg_depth is None else bg_depth[np.isfinite(bg_depth)&(bg_depth>begin)]
    med=float(np.median(bg)) if len(bg) else begin+1
    target=max(0.,coefficient*(med-focus)/med)
    scale=target/max(1e-6,(med-begin)/med)
    if scale>64:raise ValueError("Far-only matching amount > native practical maximum")
    radius=np.where(depth>begin,scale*(depth-begin)/np.maximum(depth,1e-6),0.)
    return radius.astype(np.float32),scale,{"far_begin":begin,"far_transition":-1,"amount":scale/64.,"near_enabled":False,"near_transition":1.0,"matched_reference_background_median":med}
def pack(rgb,coc):
    return half(np.concatenate((rgb,coc[...,None]),axis=-1))
def weighted_dir(a,H,W,dx,dy,max_radius,steps,phase=.5):
    center=tex(a,H,W,phase=phase);acc=center.copy()
    # Radius units are output pixel grid; shader alpha is unscaled raw circle radius even on half pass.
    sx=a.shape[1]/W;sy=a.shape[0]/H
    for i in range(-steps,steps+1):
        if i==0:continue
        r=i*max_radius/steps;sample=tex(a,H,W,dx*r*sx,dy*r*sy,phase)
        limit=np.where(sample[...,3]<center[...,3],np.abs(sample[...,3]),np.abs(center[...,3]))-DEPTH_GAP
        m=smooth(abs(r)-.5,abs(r)+.5,limit)[...,None]
        acc+=center*(1-m)+sample*m
    return acc/(2*steps+1)
def compose(base,low):
    b=tex(low,*base.shape[:2])
    m=np.clip(np.where(b[...,3]<base[...,3],np.maximum(np.abs(base[...,3]),np.abs(b[...,3])),np.abs(base[...,3]))-DEPTH_GAP,0,1)
    return half(base[...,:3]*(1-m[...,None])+b[...,:3]*m[...,None])
def native_separable(rgb,coc,max_radius,shape="hex",quality=3):
    a=pack(rgb,coc);H,W=a.shape[:2]
    if max_radius<=0:return a[...,:3],{"samples_per_output_grid":1,"shader_shape":shape,"half_size":False,"steps":0}
    steps=[6,12,12,24][quality];h,w=(H//2,W//2) if quality<=1 else (H,W)
    ishalf=quality<=1
    radius=max_radius*.5 if ishalf else max_radius
    phase=.25 if ishalf else .5
    if shape=="box":
        first=half(weighted_dir(a,h,w,1.,0.,radius,steps,phase))
        second=half(weighted_dir(first,h,w,0.,1.,radius,steps))
    else:
        first=half(weighted_dir(a,h,w,0.,1.,radius,steps,phase))
        d=1/math.sqrt(1+1/3);v=d/math.sqrt(3)
        l=weighted_dir(first,h,w,d,v,radius,steps)
        r=weighted_dir(first,h,w,-d,v,radius,steps)
        second=half(np.concatenate((np.minimum(l[...,:3],r[...,:3]),(.5*(l[...,3]+r[...,3]))[...,None]),axis=-1))
    out=compose(a,second) if ishalf else second[...,:3]
    sample_count=(2*steps+1)*(2 if shape=="box" else 3)
    return out,{"samples_per_output_grid":sample_count,"half_size":ishalf,"steps":steps,"shader_shape":shape}
def native_circle(rgb,coc,max_radius,quality=3):
    a=pack(rgb,coc);H,W=a.shape[:2];h,w=H//2,W//2
    if max_radius<=0:return a[...,:3],{"samples_per_half_pixel":0,"shader_shape":"circle","half_size":False}
    center=tex(a,h,w);initial=center[...,3].copy();acc=center.copy();count=1.
    scale=[8.,4.,1.,.5][quality];radius=scale;angle=0.;samples=0;actual=0
    # Source unconditional spiral extends to host cap, irrespective of local blur.
    # In ideal recurrence all-zero tail leaves average unchanged, so avoid reading
    # those samples in this CPU model but still count full source steps.
    tail=float(np.max(np.abs(a[...,3])))+.5
    while radius<max_radius:
        samples+=1
        if radius<tail:
            s=tex(a,h,w,radius*math.cos(angle),radius*math.sin(angle))
            size=np.abs(s[...,3])
            size=np.where(s[...,3]>initial,np.minimum(size,np.abs(initial)*2),size)
            m=smooth(radius-.5,radius+.5,size)[...,None]
            acc+=acc/count*(1-m)+s*m
            count+=1.;actual+=1
        radius+=scale/radius;angle+=GOLDEN
    return compose(a,half(acc/count)),{"samples_per_half_pixel":samples+1,"cpu_nontrivial_sample_reads":actual+1,"tail_skipped_ideal_zero_weight":samples-actual,"shader_shape":"circle","half_size":True}
def tone(a):
    a=np.maximum(np.asarray(a,np.float32),0);return a/(1+a)
def display(a):
    a=np.clip(tone(a),0,1);return np.rint(np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)*255).astype(np.uint8)
def crop_metric(a,b,m):
    d=np.mean((tone(a)-tone(b))**2,axis=-1)[m]
    if not len(d):return None
    n=max(1,int(np.ceil(len(d)*.01)));code=np.max(np.abs(display(a).astype(np.int16)-display(b).astype(np.int16)),axis=-1)[m]
    return {"pixels":len(d),"tone_rms":float(np.sqrt(d.mean())),"worst1pct_rms":float(np.sqrt(np.partition(d,-n)[-n:].mean())),"mean_code":float(code.mean()),"ge8_code":int(np.sum(code>=8)),"ge16_code":int(np.sum(code>=16))}
def regions(alpha,hair=None,face=None,face_rect=None,hair_rect=None):
    core=alpha>.9;outer=alpha>.01
    edge=binary_dilation(outer,iterations=3)&~binary_erosion(core,iterations=3)
    face_mask=binary_erosion(core,iterations=6) if face is None else (face>.85)&binary_erosion(core,iterations=2)
    near_bg=(~outer)&(distance_transform_edt(~outer)<=16)
    far_bg=(~outer)&(distance_transform_edt(~outer)>24)
    d={"all":np.ones(alpha.shape,bool),"subject_interior":face_mask,"silhouette_6px":edge,"bg_near_edge":near_bg,"bg_far":far_bg}
    if hair is not None:d["hair"]=hair>.03
    H,W=alpha.shape;Y,X=np.mgrid[:H,:W]
    if face_rect is not None:
        x0,y0,x1,y1=face_rect;d["authored_face_roi"]=(X>=x0)&(X<x1)&(Y>=y0)&(Y<y1)&binary_erosion(core,iterations=2)
    if hair_rect is not None:
        x0,y0,x1,y1=hair_rect;d["authored_hair_edge_roi"]=(X>=x0)&(X<x1)&(Y>=y0)&(Y<y1)&edge
    return d
def metrics(outputs,reference,masks):
    return {k:{m:crop_metric(v,reference,q) for m,q in masks.items()} for k,v in outputs.items()}
def detail(outputs,reference,pinhole,mask):
    def grad(a):
        l=tone(a)@np.array([.2126,.7152,.0722],np.float32)
        return np.stack((sobel(l,axis=0)/8,sobel(l,axis=1)/8),-1)[mask]
    r=grad(reference);p=grad(pinhole);ref_energy=float(np.sqrt(np.mean(r*r)));pin_energy=float(np.sqrt(np.mean(p*p)))
    return {k:{"gradient_energy_vs_pinhole":float(np.sqrt(np.mean(grad(v)**2))/max(pin_energy,1e-10)),"gradient_energy_vs_reference":float(np.sqrt(np.mean(grad(v)**2))/max(ref_energy,1e-10)),"gradient_rms_error":float(np.sqrt(np.mean((grad(v)-r)**2)))} for k,v in outputs.items()}
def output_jpeg(arr,name):
    im=Image.fromarray(display(arr));f=io.BytesIO();im.save(f,format="JPEG",quality=92,subsampling=0)
    raw=f.getvalue();print(json.dumps({"image":name,"base64":base64.b64encode(raw).decode(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"size":im.size}),flush=True)
def layer_comp(subject_rgb,alpha,bg):
    # input explicit premultiplied radiance, true hidden background.
    return subject_rgb+(1-alpha[...,None])*bg
def evaluate(data,meta,emit=False):
    rgb=np.asarray(data["pinhole"],np.float32);depth=np.asarray(data["depth"],np.float32);ref=np.asarray(data["reference"],np.float32)
    assert rgb.shape==ref.shape and depth.shape==rgb.shape[:2] and rgb.shape[2]==3
    # Rig must declare linear radiance, depth convention, subject alpha convention.
    if meta.get("depth_convention")!="camera_axis_positive" or meta.get("color_convention")!="scene_linear_rgb":raise ValueError("Need declared axial positive depth and scene-linear RGB")
    focus=float(meta["focus_m"]);focal=float(meta["focal_mm"]);stop=float(meta["fstop"]);fov=float(meta["vertical_fov_deg"])
    near=float(meta.get("near",.05));far=float(meta.get("far",4000.));depth=np.where(np.isfinite(depth)&(depth>0),np.clip(depth,near,far),far).astype(np.float32)
    radius=float(meta.get("aperture_radius_m",focal*.001/(2*stop)))
    alpha=np.asarray(data["subject_alpha"],np.float32)
    coc,coef=aperture_coc(depth,focus,fov,rgb.shape[0],radius)
    raw_lit,raw_cap,raw_host=host_physical(depth,focus,focal,stop,near,far)
    # Godot Physical always overrides vertical FOV to 24mm sensor height.
    # Match same composition AND aperture radius with focal/stop adjusted accordingly.
    godot_focal=12./math.tan(math.radians(fov)/2);godot_stop=godot_focal*.001/(2*radius)
    lit,cap,host=host_physical(depth,focus,godot_focal,godot_stop,near,far)
    host.update({"godot_matched_fov_focal_mm":godot_focal,"godot_matched_lens_radius_fstop":godot_stop,"literal_as_if_blender_lens_host":raw_host})
    mat,matcap=physical_matched(depth,focus,coef)
    hold,holdcap,holdparams=practical_hold(depth,alpha,ref,focus,coef,data.get("background_depth"))
    phyhold,phyholdcap,phyholdparams=practical_far_physical_hold(depth,alpha,focus,coef,data.get("background_depth"))
    out={"pinhole":rgb};cost={}
    for label,b,r in [("physical camera matched FOV+lens",lit,cap),("physical matched",mat,matcap),("practical far hold",hold,holdcap),("practical far physical hold",phyhold,phyholdcap)]:
        q,c=native_separable(rgb,b,r,"hex",1);out[label+" low hex"]=q;cost[label+" low hex"]=c
        q,c=native_separable(rgb,b,r,"hex",3);out[label+" high hex"]=q;cost[label+" high hex"]=c
        q,c=native_circle(rgb,b,r,3);out[label+" high circle"]=q;cost[label+" high circle"]=c
    q,c=native_separable(rgb,mat,matcap,"box",3);out["physical matched high box"]=q;cost["physical matched high box"]=c
    # Actual known separate subject/background, only if provided. No invented hidden pixels.
    if "subject_premult" in data and "background" in data:
        subj=data["subject_premult"]
        bg=data["background"]
        out["known independent layers pinhole"]=layer_comp(subj,alpha,bg)
        # Actual observed full composite + separately rendered known background. Preserve
        # opaque subject pixels from the full scene; mixed edge correction only where
        # known-layer pinhole composition agrees sufficiently and subtraction nonnegative.
        candidate_p=rgb-(1-alpha[...,None])*bg
        residual=np.max(np.abs(tone(out["known independent layers pinhole"])-tone(rgb)),axis=-1)
        use=(alpha>.995)|((alpha>.01)&(residual<.015)&(np.min(candidate_p,axis=-1)>=0))
        use=use&(np.min(candidate_p,axis=-1)>=-1e-6)
        preserved=np.where(use[...,None],np.maximum(candidate_p,0),subj)
        out["known layer preserved pinhole"]=layer_comp(preserved,alpha,bg)
        if "background_depth" in data:
            bd=np.asarray(data["background_depth"],np.float32);bd=np.where(np.isfinite(bd)&(bd>0),np.clip(bd,near,far),far);bc,_=aperture_coc(bd,focus,fov,rgb.shape[0],radius)
            for label,fun in [("known bg high circle",lambda:native_circle(bg,bc,matcap,3)),("known bg high hex",lambda:native_separable(bg,bc,matcap,"hex",3))]:
                q,c=fun();out[label+" + sharp subject"]=layer_comp(subj,alpha,q);out[label+" + preserved subject"]=layer_comp(preserved,alpha,q);cost[label+" + sharp subject"]=c;cost[label+" + preserved subject"]=c
        if "background_dof" in data:
            out["actual aperture bg + sharp subject"]=layer_comp(subj,alpha,data["background_dof"])
            out["actual aperture bg + preserved subject"]=layer_comp(preserved,alpha,data["background_dof"])
        if "background_dof" in data and "subject_dof_premult" in data and "subject_dof_alpha" in data:
            out["actual aperture independent layers"]=layer_comp(data["subject_dof_premult"],data["subject_dof_alpha"],data["background_dof"])
    masks=regions(alpha,data.get("hair_mask"),data.get("face_mask"),meta.get("face_rect"),meta.get("hair_rect"))
    source_layer_checks={k:metrics({k:v},rgb,masks)[k] for k,v in out.items() if k in ("known independent layers pinhole","known layer preserved pinhole")}
    row={"source_layer_composite_vs_actual_pinhole":source_layer_checks,"name":meta.get("name","portrait"),"size":list(rgb.shape[:2][::-1]),"host_physical":host,"matched_coefficient_px":coef,"matched_native_amount":coef/64,"practical_far_hold":holdparams,"practical_far_physical_hold":phyholdparams,"reference_aperture_radius_m":radius,"actual_depth_coc_range":[float(np.nanmin(coc)),float(np.nanmax(coc))],"subject_coc_p95":float(np.quantile(np.abs(coc[alpha>.5]),.95)),"metrics":metrics(out,ref,masks),"face_detail":detail(out,ref,rgb,masks.get("authored_face_roi",masks["subject_interior"])),"cost":cost}
    if emit:
        for key,v in out.items():output_jpeg(v,key.replace(" ","-")+".jpg")
        output_jpeg(ref,"reference.jpg")
    return row,out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("input");p.add_argument("metadata");p.add_argument("--images",action="store_true");a=p.parse_args()
    data=dict(np.load(a.input,allow_pickle=False));meta=json.loads(pathlib.Path(a.metadata).read_text());row,out=evaluate(data,meta,a.images);print(json.dumps(row),flush=True)

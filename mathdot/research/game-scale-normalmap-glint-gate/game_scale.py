"""Gameplay-scale ordinary-first normal-map material witness; pure CPU proxy, no Godot frame.
Actual source normal samples and BRDF, fixed planar orthographic chart only.
"""
from study import *
from dynamic import shade,pose,direct,refine,query
from sparse_rebuild import packed
from coarse_guard import upper
from adaptive_cache import cache_val
from scipy.ndimage import map_coordinates
import argparse
WIDTH,HEIGHT=768,432
gy,gx=np.mgrid[:HEIGHT,:WIDTH];gx=gx+.5;gy=gy+.5
def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def rect(x,y,w,h,r=0):
    qx=np.abs(gx-x)-w/2+r;qy=np.abs(gy-y)-h/2+r
    sd=np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-r
    return 1-smooth(-.5,.5,sd)
def blend(frame,color,coverage):
    c=np.asarray(color,float)
    if c.ndim==1:c=c[None,None,:]
    if c.ndim==2:c=c[...,None]
    return frame*(1-coverage[...,None])+c*coverage[...,None]
def scene(t):
    # CPU-authored full frame game-like armory/chest scene; actual frame is never zoomed.
    # Shared surroundings across all renderers. Orthographic frontal plaque charts only.
    wall=(.55+.25*np.sin(gx*.019+gy*.011)+.12*np.sin(gx*.17)*np.sin(gy*.14))
    base=np.stack((.09*wall,.105*wall,.12*wall),-1)
    seams=(np.minimum(np.mod(gx+np.floor(gy/60)*26,96),96-np.mod(gx+np.floor(gy/60)*26,96))<1.0)|(np.mod(gy,60)<1.4)
    base=np.where(seams[...,None],base*.35,base)
    floor=smooth(320,410,gy);base=blend(base,np.stack((.06+.03*np.sin(gx*.011),.05+.02*np.sin(gx*.011),.045+.01*np.sin(gx*.011)),-1),floor)
    # pillars and room props using authored geometry masks and shared illumination.
    for xx in [62,700]:
        base=blend(base,[.065,.077,.08],rect(xx,202,36,400,5))
        rib=.045+.04*np.maximum(0,np.sin((gx-xx+18)*.28))
        base=blend(base,np.stack((rib*.9,rib,rib*1.08),-1),rect(xx,202,28,380,3))
    for xx,yy,W,H in [(216,279,252,152),(511,259,268,184)]:
        base=blend(base,[.014,.011,.010],rect(xx+8,yy+13,W+15,H+10,15))
        grain=.45+.16*np.sin(gx*.052+2*np.sin(gy*.039))+.10*np.sin(gx*.17+gy*.007)+.05*np.sin(gy*.7)
        shadev=.73+.34*smooth(yy+H*.35,yy-H*.35,gy)
        wood=np.stack((.28*grain*shadev,.117*grain*shadev,.045*grain*shadev),-1)
        base=blend(base,wood,rect(xx,yy,W,H,11))
        # horizontal planks and dark hammered iron bands
        for off in [-H*.25,H*.18]:
            base=blend(base,[.025,.014,.007],rect(xx,yy+off,W-14,2,0))
        for off in [-W*.37,W*.37]:
            m=rect(xx+off,yy,13,H-5,2)
            z=.11+.08*np.maximum(0,np.cos((gx-xx-off)*.27))
            base=blend(base,np.stack((z*.74,z*.80,z*.89),-1),m)
            for dy in [-H*.35,-H*.15,H*.10,H*.30]:
                r=np.hypot(gx-(xx+off),gy-(yy+dy))
                base=blend(base,np.stack((z*1.3,z*1.25,z*1.2),-1),1-smooth(2.7,3.4,r))
        # edge trim and visible reflected glint shared with every version
        base=blend(base,[.18,.116,.045],rect(xx,yy-H/2+5,W-6,5,2))
        base=blend(base,[.036,.032,.024],rect(xx,yy+H/2-5,W-7,5,2))
    # foreground stone edge / floor
    base=blend(base,[.034,.038,.039],rect(383,417,768,30,0))
    return base
def plaque(px,py,D,t):
    # fractional projected movement, all methods same actual circle silhouette and rim.
    cx=px+.27*t;cy=py-.17*t;R=D/2
    x0=int(np.floor(cx-R-2));x1=int(np.ceil(cx+R+2));y0=int(np.floor(cy-R-2));y1=int(np.ceil(cy+R+2))
    yy,xx=np.mgrid[y0:y1,x0:x1];xx=xx+.5;yy=yy+.5
    rr=np.hypot(xx-cx,yy-cy)
    core=R*.80
    core_mask=1-smooth(core-.5,core+.5,rr)
    rim=1-smooth(R-.5,R+.5,rr)
    # Rim shared simple rounded metal lighting. Core planar normal field eligible only
    # in interior, explicit guard falls back to same strong ordinary exact-area normal.
    theta=np.arctan2(yy-cy,xx-cx)
    z=.12+.15*np.maximum(0,np.cos(theta+1.9))+.23*np.exp(-((rr-R*.91)/.8)**2)
    rim_color=np.stack((z*1.05,z*.65,z*.19),-1)
    # One 512² authored texture across core's diameter; apparent source footprint is size dependent.
    w=512/(2*core)
    u=(xx-cx)*w+256;v=(yy-cy)*w+256
    eligible=rr<=core-1.0
    return (slice(y0,y1),slice(x0,x1)),u,v,w,core_mask,rim,rim_color,eligible
def ordinary(m,L,V,alpha,F0):
    n=norm_xy(np.clip(m[...,:2],-.9,.9))
    direct=shade(n,L,V,alpha,F0)
    dx=np.roll(n,-1,1)-n;dy=np.roll(n,-1,0)-n
    af=np.minimum(1,alpha+np.minimum(.5*(np.sum(dx*dx,-1)+np.sum(dy*dy,-1)),.18))
    rough=shade(n,L,V,af,F0)
    var=np.maximum(0,1-np.linalg.norm(m[...,:3],axis=-1))
    tok=shade(n,L,V,np.minimum(1,np.sqrt(alpha*alpha+2*var)),F0)
    return direct,rough,tok
def moment_sat(src,S=4):
    q=(np.arange(N*S,dtype=np.float32)+.5)/S
    p=np.zeros((N*S+1,N*S+1,3),np.float64)
    for j in range(0,len(q),64):
        xx,yy=np.meshgrid(q,q[j:j+64]);n=norm_xy(sample_xy(src,xx,yy))
        rr=np.cumsum(np.cumsum(n,axis=1,dtype=np.float64),axis=0,dtype=np.float64)+p[j,1:]
        p[j+1:j+1+len(rr),1:]=rr
    return p
def cache(src,n,packed_cone,L,V,a,F0):
    c,rad,_=packed_cone
    ok=upper(c,rad,L,V,a)<=.003
    update=np.repeat(np.repeat(~ok,2,0),2,1)
    ids=np.flatnonzero(update.ravel());arr=np.zeros(n.shape,np.float32)
    arr.reshape(-1,3)[ids]=refine(src,n,ids,L,V,a,F0)
    return arr.astype(np.float16).astype(np.float32),int(4*len(ids)),float(ok.mean())
def render(kind,frames=3):
    src=maps(kind);n,r=support(src,2);cone=packed(n,r,2)
    a=.012 if kind==1 else .018;F0=np.array([.86,.48,.15] if kind==1 else [.72,.78,.87],np.float32)
    # Shared plausible metallic diffuse/ambient/IBL proxy, no native rendering claim.
    ambient=np.array([.095,.052,.017] if kind==1 else [.08,.09,.11])
    moment=moment_sat(src);prev={}
    for t in range(frames):
        L,V=pose(t,"fast");field,work,keep=cache(src,n,cone,L,V,a,F0)
        # Actual dense finite source field is computed once for both plaques, not duplicated.
        n8=grid_norm(src,8);p8=sat(shade(n8,L,V,a,F0));del n8
        out={key:scene(t) for key in ["native limiter","Toksvig","ordinary normal","ordinary16","ordinary64","ordinary64 reactive","candidate","reference"]}
        rows={}
        for px,py,D in [(216,275,32),(511,254,64)]:
            span,x,y,w,core_mask,rim,rim_color,eligible=plaque(px,py,D,t)
            m=box(moment,(x-w/2)*4,(y-w/2)*4,(x+w/2)*4,(y+w/2)*4)/(4*w)**2
            base,rough,tok=ordinary(m,L,V,a,F0)
            ref=box(p8,(x-w/2)*8,(y-w/2)*8,(x+w/2)*8,(y+w/2)*8)/(8*w)**2
            cand=cache_val(field,x,y,w,2)
            s16=direct(src,L,V,a,F0,x,y,w,16);s64=direct(src,L,V,a,F0,x,y,w,64)
            # Strong ordinary after-shading supersampling + exact known shift and reactive history.
            # Blend only where history color is close and same planar chart. Unknown light changes
            # reject; this is a simple strong control, not a native TAA implementation.
            react=s64.copy()
            if D in prev:
                old=prev[D]
                # Same subpixel source chart shift from current world-coordinate grid.
                yy,xx=np.mgrid[:x.shape[0],:x.shape[1]]
                ox=(x-old["x"][0,0])/w;oy=(y-old["y"][0,0])/w
                vv=np.stack([map_coordinates(old["raw"][...,ch],[oy,ox],order=1,mode="nearest") for ch in range(3)],-1)
                valid=(ox>=0)&(oy>=0)&(ox<=old["raw"].shape[1]-1)&(oy<=old["raw"].shape[0]-1)&eligible
                d=np.max(np.abs(tone(vv)-tone(s64)),axis=-1)
                weight=np.where(valid,.35*(1-smooth(.005,.025,d)),0)
                react=(1-weight[...,None])*s64+weight[...,None]*vv
            prev[D]={"x":x.copy(),"y":y.copy(),"raw":react.copy()}
            vals={"native limiter":rough,"Toksvig":tok,"ordinary normal":base,"ordinary16":s16,"ordinary64":s64,"ordinary64 reactive":react,"candidate":cand,"reference":ref}
            # shared geometric edge fallback on all versions. No hidden material from mask edge.
            for key,v in vals.items():
                v=np.where(eligible[...,None],v,base)+ambient
                old=out[key][span];old=old*(1-rim[...,None])+rim_color*rim[...,None]
                out[key][span]=old*(1-core_mask[...,None])+v*core_mask[...,None]
            rows[str(D)]={"actual_screen_core_diameter":.8*D,"eligible_pixels":int(eligible.sum()),"normal_source_footprint":w,"metrics":{k:err(v[eligible],ref[eligible]) for k,v in vals.items()}}
        row={"kind":kind,"pose":t,"patches":rows,"sparse_source_shades":work,"sparse_omitted_fraction":keep}
        # Measurable full-image display-code differences, no zoom; only exact shared scene.
        ref=np.asarray(picture(out["reference"]),dtype=int)
        row["full_frame_srgb_code"]={}
        for key,v in out.items():
            im=np.asarray(picture(v),dtype=int);dd=np.max(np.abs(im-ref),axis=-1)
            row["full_frame_srgb_code"][key]={"changed_ge8":int(np.sum(dd>=8)),"changed_ge16":int(np.sum(dd>=16)),"max":int(dd.max()),"mean_abs":float(np.mean(np.abs(im-ref)))}
        # One actual full 768x432 frame per method, JPEG preview only (evaluation before encoding).
        if t in [0,1]:
            for key in ["Toksvig","native limiter","ordinary64 reactive","candidate","reference"]:
                jpg(picture(out[key]),f"kind{kind}-pose{t}-"+key.replace(" ","-")+".jpg")
        print(json.dumps(row),flush=True)
        del p8
if __name__=="__main__":render(int(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 3)

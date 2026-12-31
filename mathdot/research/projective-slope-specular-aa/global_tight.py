"""Whole-image RMS/temporal update from actual changed-pixel rerender.
Reuses unchanged-pixel measured baseline global sums; does NOT claim a new full
reference render or new worst1% tail.
"""
from tight_guard import *
import pathlib
def ref_roi(t):
    n,ax,ay,r,_,_,i,tag=shape(X,Y,t);hh=unit(light(t)+V)
    det=np.sum(n*np.cross(ax,ay),-1);target=hh[:2]/hh[2]-n[...,:2]
    dx=(ay[...,1]*target[...,0]-ay[...,0]*target[...,1])/np.maximum(det,1e-20)
    dy=(-ax[...,1]*target[...,0]+ax[...,0]*target[...,1])/np.maximum(det,1e-20)
    return maximum_filter(tag&(abs(dx)<3.5)&(abs(dy)<3.5),size=3)
def same_patch(t):
    _,_,_,_,_,_,ids,tag=shape(X,Y,t);valid=tag.copy()
    for dx,dy in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]:
        _,_,_,_,_,_,other,_=shape(X+dx,Y+dy,t);valid&=other==ids
    return valid
def partial_ref(t,mask):
    ref=np.zeros((H,W,3));risk=ref_roi(t);smooth=same_patch(t)
    # Exact same sample grids as earlier full reference. Direct affine-shape
    # sample evaluation only when every corner inside same convex patch;
    # real scene evaluator handles all other pixels.
    for n,group in [(128,mask&risk),(8,mask&~risk)]:
        a=group&smooth;b=group&~smooth
        if a.any():ref[a]=actual_smooth(t,a,n)
        if b.any():ref[b]=ss(t,n,b)
    return ref[mask]
def main(rows):
    frames=[]
    for t in (0,1):
        base=ss(t,4);old,om,_,_,_=candidate(t,base);new,nm,_=tight(t)
        mask=nm|om;assert not np.any(om&~nm)
        out=base.copy();out[nm]=new[nm]
        # Old accepted actual value is unchanged (independent implementation).
        assert np.max(np.abs(out[om]-old[om]))<1e-10
        changed=nm&~om
        frames.append((old,out,changed))
        jpg(image(out),f"tight-full-frame-{t:02d}.jpg")
    union=frames[0][2]|frames[1][2]
    residuals=[];results=[]
    for t,(old,out,changed) in enumerate(frames):
        ref=partial_ref(t,union)
        a=tone(old[union])-tone(ref);b=tone(out[union])-tone(ref)
        # Sum over RGB components divided by full screen number of components.
        change=float((np.sum(b*b)-np.sum(a*a))/(W*H*3))
        newmse=rows[t]["metrics"]["projective"][0]**2+change
        residuals.append((a,b))
        results.append({"frame":t,"union_pixels":int(union.sum()),"new_pixels":int(changed.sum()),"old_global_rms":rows[t]["metrics"]["projective"][0],"calculated_tight_global_rms":float(np.sqrt(max(0,newmse))),
            "actual_changed_mse_delta":change})
    a0,b0=residuals[0];a1,b1=residuals[1]
    delta=float((np.sum((b1-b0)**2)-np.sum((a1-a0)**2))/(W*H*3))
    results[1]["old_temporal_rms"]=rows[1]["temporal"]["projective"]
    results[1]["calculated_tight_temporal_rms"]=float(np.sqrt(max(0,results[1]["old_temporal_rms"]**2+delta)))
    results[1]["actual_changed_temporal_mse_delta"]=delta
    print(json.dumps(results),flush=True)
if __name__=="__main__":
    main(json.loads(pathlib.Path(__file__).with_name("render-results.json").read_text()))

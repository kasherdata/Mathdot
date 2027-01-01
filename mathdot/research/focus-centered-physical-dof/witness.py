"""FP32 shader-shaped arithmetic, represented inputs, no GPU."""
import numpy as np
from pathlib import Path
import json
F=np.float32
rng=np.random.default_rng(20261229)
def fp(v):return np.asarray(v,dtype=F)
def fma(a,b,c):return fp(np.asarray(a,np.float64)*np.asarray(b,np.float64)+np.asarray(c,np.float64))
def finite(v):return np.isfinite(v)
def source(r,n,f,focus,scale,near,far,contract=False):
    q=fp(fp(r*F(2))-F(1)); A=fp(f+n);B=fp(f-n)
    den=fma(q,B,A) if contract else fp(A+fp(q*B))
    z=fp(fp(fp(F(2)*n)*f)/den)
    d=fp(np.abs(fp(focus-z)))
    return np.where(near&(z<focus),fp(-fp(d/fp(focus-d))*scale),np.where(far&(z>focus),fp(fp(d/fp(focus+d))*scale),F(0)))
def strong_depth(r,n,f,focus,scale,near,far):
    inv=fma(r,fp(F(1)/n-F(1)/f),fp(F(1)/f))
    z=fp(F(1)/inv)
    c=fp(fp(fp(z-focus)/z)*scale)
    return np.where((near&(z<focus))|(far&(z>focus)),c,F(0))
def no_metadata(r,n,f,focus,scale,near,far):
    inv=fma(r,fp(F(1)/n-F(1)/f),fp(F(1)/f))
    c=fp(fma(-focus,inv,F(1))*scale)
    return np.where((near&(c<0))|(far&(c>0)),c,F(0))
def precomputed(r,n,f,focus,scale,near,far):
    n,f,focus,scale=[v.astype(np.float64) for v in [n,f,focus,scale]]
    a=fp((1-focus/f)*scale);b=fp(-focus*(1/n-1/f)*scale)
    c=fma(r,b,a)
    return np.where((near&(c<0))|(far&(c>0)),c,F(0))
def centered_split(r,n,f,focus,scale,near,far):
    n,f,focus,scale=[v.astype(np.float64) for v in [n,f,focus,scale]]
    root=(1/focus-1/f)/(1/n-1/f)
    hi=fp(root);lo=fp(root-hi.astype(float))
    slope=fp(focus*(1/n-1/f)*scale)
    c=fp(fp(fp(hi-r)+lo)*slope)
    return np.where((near&(c<0))|(far&(c>0)),c,F(0))
def oracle(r,n,f,focus,scale,near,far):
    r,n,f,focus,scale=[v.astype(np.float64) for v in [r,n,f,focus,scale]]
    c=(1-focus*((1-r)/f+r/n))*scale
    return np.where((near&(c<0))|(far&(c>0)),c,0)
def summarize(ref,x):
    eligible=np.isfinite(ref)&(np.abs(ref)<=65504)
    err=np.abs(ref[eligible]-x[eligible])
    good=np.isfinite(err)
    ref16=ref[eligible].astype(np.float16); x16=x[eligible].astype(np.float16)
    
    visible=np.isfinite(ref)&(np.abs(ref)<=32)
    ve=np.abs(ref[visible]-x[visible]); vgood=np.isfinite(ve)
    visible_ref=ref[visible].astype(np.float16).astype(float);visible_x=x[visible].astype(np.float16).astype(float)
    err_store=np.abs(visible_ref-visible_x)
    # Local smoothstep radius boundary only, not full gather/coherence.
    radius=np.clip(np.abs(visible_ref),.5,32)
    def smooth(v):
        t=np.clip(np.abs(v)-radius+.5,0,1);return t*t*(3-2*t)
    weight_err=np.abs(smooth(visible_ref)-smooth(visible_x))
    return {'visible_count':int(visible.sum()),'visible_raw_nonfinite':int((~vgood).sum()),'visible_max_raw_finite_px':float(np.max(ve[vgood])) if vgood.any() else None,'visible_over_0.25_px':int((ve>.25).sum()),'visible_half_max_finite_px':float(np.max(err_store[np.isfinite(err_store)])),'visible_weight_max':float(np.nanmax(weight_err)),'visible_weight_over_0.01':int((weight_err>.01).sum()),'representable':int(eligible.sum()),'raw_nonfinite':int((~good).sum()),'stored_nonfinite':int((~np.isfinite(x16)).sum()),'rmse_px_finite':float(np.sqrt(np.mean(err[good]**2))) if good.any() else None,'max_px_finite':float(np.max(err[good])) if good.any() else None,'over_0.25_px':int(np.sum(err>.25)),'half_code_mismatch':int(np.sum(ref16!=x16)),'ref_above_half':int((~eligible).sum())}
def logu(lo,hi,count):return np.exp(rng.uniform(np.log(lo),np.log(hi),count)).astype(F)
def cases(family,count=160000):
    if family=='ordinary_physical':
        near=logu(.03,.3,count);far=logu(50,2000,count);focus=logu(.25,30,count);lens=logu(20,160,count);aper=logu(1.4,16,count)
    elif family=='long_range_physical':
        near=logu(.001,.1,count);far=logu(1000,1000000,count);focus=logu(1,4000,count);lens=logu(16,800,count);aper=logu(1,16,count)
    elif family=='macro_physical':
        near=logu(.001,.05,count);far=logu(5,1000,count);lens=logu(30,300,count);focus=fp((lens+logu(1,100,count))/1000);aper=logu(1,16,count)
    elif family=='public_practical':
        near=logu(.001,.2,count);far=logu(50,100000,count);focus=logu(.1,8192,count);lens=np.ones(count,F);aper=np.ones(count,F)
    else:raise ValueError(family)
    focus=fp(np.maximum(focus,(lens+1)/1000))
    u=fp(focus*1000);h=fp(lens+fp(lens*lens/(aper*F(np.hypot(36,24)/1500))))
    fnear=fp(fp(h*u)/fp(h+fp(u-lens))/1000);ffar=fp(fp(h*u)/fp(h-fp(u-lens))/1000)
    use_near=fnear>near;use_far=(ffar<far)&(ffar>0)
    scale=fp(fp(fp(lens/fp(u-lens))*fp(lens/aper))/5*64)
    if family=='public_practical':
        scale=logu(.01,64,count);use_near=rng.random(count)>.2;use_far=rng.random(count)>.2
    # sample depth by near/far log ratio, plus near-plane, clear depth and focus-nearby families
    depth=np.exp(rng.uniform(np.log(near.astype(float)),np.log(far.astype(float))))
    sel=rng.integers(0,5,count);depth=np.where(sel==1,near,depth);depth=np.where(sel==2,far,depth)
    depth=np.where(sel==3,np.clip(focus.astype(float)*(1+rng.uniform(-1e-3,1e-3,count)),near,far),depth)
    depth=np.where(sel==4,np.sqrt(near.astype(float)*focus.astype(float)),depth)
    r=fp(np.clip((1/depth-1/far.astype(float))/(1/near.astype(float)-1/far.astype(float)),0,1))
    return r,near,far,focus,scale,use_near,use_far
results={}
with np.errstate(all='ignore'):
    for family in ['ordinary_physical','long_range_physical','macro_physical','public_practical']:
        args=cases(family);ref=oracle(*args)
        results[family]={k:summarize(ref,m(*args)) for k,m in [('source',source),('source_fma',lambda *a:source(*a,contract=True)),('stable_depth',strong_depth),('inverse_no_metadata',no_metadata),('affine_precomputed',precomputed),('centered_split',centered_split)]}
        print(family,results[family])
    # Explicit represented edge controls, same public practical depth formula.
    args=tuple(np.array([x],dtype=F if i<5 else bool) for i,x in enumerate([1,.001,100000,4000,.01,True,True]))
    print('planted', {k:float(m(*args)[0]) for k,m in [('ref',oracle),('old',source),('old_fma',lambda *a:source(*a,contract=True)),('stable',strong_depth),('affine',precomputed)]})
Path('results.json').write_text(json.dumps(results,indent=2))

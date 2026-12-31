#!/usr/bin/env python3
"""Cross correction: fewer taps than separable 9, exact additive quadratics."""
import numpy as np
from polyphase import weights,corrected,apply
from experiment import H,W,sample,prepare,sharpen,metric
import json,sys
def cross(e,ax,ay):
    p=np.pad(e,((1,1),(1,1),(0,0)),mode='edge')
    return (sum(p[1:-1,j:j+e.shape[1]]*ax[None,:,j,None] for j in range(3))
            +sum(p[j:j+e.shape[0],1:-1]*ay[:,None,j,None] for j in range(3))-e)
def exactness(mode,r):
    h,w=round(H/r),round(W/r);wx=weights(w,W,mode);wy=weights(h,H,mode)
    ax,gx,_=corrected(w,W,mode,2);ay,gy,_=corrected(h,H,mode,2)
    x=(np.arange(w)+.5)*W/w;y=(np.arange(h)+.5)*H/h
    X,Y=np.meshgrid(np.arange(W)+.5,np.arange(H)+.5)
    x2=x*x+(W/w)**2/12;y2=y*y+(H/h)**2/12
    shape=(H,W);sel=gy[:,None]&gx[None,:]
    errs={}
    for k,p,q,t in [('const',np.ones(w),np.ones(h),np.ones(shape)),('x',x,np.ones(h),X),('y',np.ones(w),y,Y),('xx',x2,np.ones(h),X*X+1/12),('yy',np.ones(w),y2,Y*Y+1/12),('xy',x,y,X*Y)]:
        raw=((wy@q)[:,None]*(wx@p)[None,:])[...,None]
        v=apply(raw,ax,ay)[...,0];c=cross(raw,ax,ay)[...,0]
        errs[k]=[float(np.max(abs((v-t)[sel]),initial=0)),float(np.max(abs((c-t)[sel]),initial=0))]
    # For xy, difference in cross from exact = minus product of original first-moment offsets.
    m1x=wx@x-(np.arange(W)+.5);m1y=wy@y-(np.arange(H)+.5)
    return {'certified_pixels':int(sel.sum()),'errors_sep_cross':errs,'cross_xy_bound':float(np.max(abs((m1y[:,None]*m1x[None,:])[sel]),initial=0))}
def run(name,r,mode):
    h,w=round(H/r),round(W/r);wx=weights(w,W,mode);wy=weights(h,H,mode)
    ax,gx,_=corrected(w,W,mode,2);ay,gy,_=corrected(h,H,mode,2)
    outs={};refs=[];rng=np.random.default_rng(12)
    for phase in np.linspace(0,3.75,16):
        ref=sample(name,H,W,1,phase);small=sample(name,h,w,r,phase)
        if name=='dark_noise':small=np.clip(small+rng.normal(0,.007,small.shape),0,1)
        raw=np.einsum('ij,jkc,lk->ilc',wy,small,wx,optimize=True);e=np.clip(raw,0,1);refs.append(ref);p=prepare(e)
        vals={'off':e,'rcas50':sharpen(e,p,.5,'rcas'),'unsharp50':sharpen(e,p,.5,'unsharp'),'localclip50':sharpen(e,p,.5,'localclip'),'cross5':np.clip(cross(e,ax,ay),0,1),'separable9':np.clip(apply(e,ax,ay),0,1)}
        for k,v in vals.items():outs.setdefault(k,[]).append(v)
    return {k:metric(v,refs) for k,v in outs.items()}
if __name__=='__main__':
    for mode in ['lanczos','cubic']:
        for r in [2,1.5]:
            print(json.dumps({'mode':mode,'ratio':r,'exactness':exactness(mode,r)}),flush=True)
            for n in sys.argv[1:] or ['face','lines','foliage','bricks','dark_noise','step','sine','checker']:
                print(json.dumps({'scene':n,'mode':mode,'ratio':r,'scores':run(n,r,mode)}),flush=True)

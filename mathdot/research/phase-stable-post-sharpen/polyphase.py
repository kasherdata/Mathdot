#!/usr/bin/env python3
"""Polyphase moment correction for known linear upsamplers, not EASU/FSR4."""
import numpy as np
from scipy.ndimage import map_coordinates
from experiment import H,W,sample,upscale,lanczos_weights,prepare,sharpen,metric
import json,sys
def weights(n,m,mode):
    if mode=='lanczos':return lanczos_weights(n,m)
    p=(np.arange(m)+.5)*n/m-.5
    eye=np.eye(n)
    return np.stack([map_coordinates(eye[:,j],[p],order=3,mode='nearest') for j in range(n)],-1)
def corrected(n,m,mode,cap):
    w=weights(n,m,mode);r=m/n;c=(np.arange(n)+.5)*r
    # exact moments of each upsampled signal row for a box-integrated low-res input.
    cs=np.arange(m)+.5
    a=np.zeros((m,3));a[:,1]=1
    accepted=np.zeros(m,dtype=bool);errs=[]
    for i in range(1,m-1):
        d=c-cs[i];rows=w[i-1:i+2]
        M=np.stack([rows.sum(-1),rows@d,rows@(d*d+r*r/12)])
        tgt=np.array([1.,0.,1/12])
        if np.linalg.cond(M)>20:continue
        v=np.linalg.solve(M,tgt)
        if np.sum(abs(v))>cap or v[1]<.5:continue
        a[i]=v;accepted[i]=True;errs.append(abs(M@v-tgt).max())
    return a,accepted,max(errs,default=0.)
def apply(e,ax,ay):
    # Separable 2 passes or 9 logical taps; the intermediate is not free.
    p=np.pad(e,((0,0),(1,1),(0,0)),mode='edge')
    q=sum(p[:,j:j+e.shape[1]]*ax[None,:,j,None] for j in range(3))
    p=np.pad(q,((1,1),(0,0),(0,0)),mode='edge')
    return sum(p[j:j+e.shape[0]]*ay[:,None,j,None] for j in range(3))
def run(name,ratio,mode):
    h,w=round(H/ratio),round(W/ratio)
    aa={}
    for cap in [1.15,1.3,1.5,2.]:
        ax,gx,ex=corrected(w,W,mode,cap);ay,gy,ey=corrected(h,H,mode,cap)
        aa[cap]=(ax,ay,float(gx.mean()*gy.mean()),max(ex,ey),ax.min(),ay.min())
    outs={};refs=[];rng=np.random.default_rng(12)
    for phase in np.linspace(0,3.75,16):
        ref=sample(name,H,W,1,phase);small=sample(name,h,w,ratio,phase)
        if name=='dark_noise':small=np.clip(small+rng.normal(0,.007,small.shape),0,1)
        # No clipping before moment math: actual already-clamped base is also tested.
        ax0=weights(w,W,mode);ay0=weights(h,H,mode)
        raw=np.einsum('ij,jkc,lk->ilc',ay0,small,ax0,optimize=True)
        e=np.clip(raw,0,1);refs.append(ref)
        p=prepare(e)
        vals={'off':e,'rcas25':sharpen(e,p,.25,'rcas'),'rcas50':sharpen(e,p,.5,'rcas'),'rcas100':sharpen(e,p,1.,'rcas'),'localclip50':sharpen(e,p,.5,'localclip'),'localclip100':sharpen(e,p,1.,'localclip')}
        for cap,(ax,ay,*_) in aa.items():
            vals['moment_raw_'+str(cap)]=np.clip(apply(raw,ax,ay),0,1)
            vals['moment_clamped_'+str(cap)]=np.clip(apply(e,ax,ay),0,1)
        for k,v in vals.items():outs.setdefault(k,[]).append(v)
    return {'scores':{k:metric(v,refs) for k,v in outs.items()},'coverage_note':{str(c):list(v[2:]) for c,v in aa.items()}}
if __name__=='__main__':
    for n in sys.argv[1:] or ['face','lines','foliage','bricks','dark_noise','step','sine','checker']:
        for ratio in [2,1.5]:
            for mode in ['lanczos','cubic']:
                print(json.dumps({'scene':n,'ratio':ratio,'upscale':mode,**run(n,ratio,mode)}),flush=True)

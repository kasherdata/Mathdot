#!/usr/bin/env python3
"""Separate-round binary32-ish arithmetic stress. Not GPU FMA or shader device evidence."""
from prepare import *
def staged(rec,mode):
    C=rec[:,:9,:3].astype(np.float32).transpose(1,0,2);H=rec[:,9,:3].astype(np.float32);g=rec[:,10,0].astype(np.float32)
    m=np.zeros_like(H);ss=np.zeros_like(H)
    for c in C:m+=c;ss+=c*c
    m/=np.float32(9)
    if mode==0:
        rad=np.sqrt(abs(ss/np.float32(9)-m*m))*g[:,None];r=H-m
        for i in range(3):
            q=r[:,i]>rad[:,i]+1e-8
            r[q]*=(rad[q,i]/r[q,i])[:,None]
        for i in range(3):
            q=r[:,i]<-rad[:,i]-1e-8
            r[q]*=(-rad[q,i]/r[q,i])[:,None]
        return np.maximum(m+r,np.float32(1e-8)),0
    axes=(YCC if mode==1 else DOP22 if mode in [2,3,11] else RGB if mode in [7,10] else DOP32).astype(np.float32)
    anchor=C[4] if mode in [3,5,6,7,8,13] else m;ray=H-anchor;frac=np.ones(len(H),np.float32);invalid=np.zeros(len(H),bool)
    for ax in axes:
        dot=lambda x: (x[...,0]*ax[0]+x[...,1]*ax[1])+x[...,2]*ax[2]
        o=dot(anchor-m) if mode>=10 else dot(anchor);den=dot(ray);P=dot(C-m) if mode>=10 else dot(C)
        if mode in [6,9]:lo=P.min(0)-np.float32(1e-5);hi=P.max(0)+np.float32(1e-5)
        else:
            a=np.zeros_like(o);q=np.zeros_like(o)
            for v in P:a+=v;q+=v*v
            a/=np.float32(9);var=q/np.float32(9) if mode>=10 else q/np.float32(9)-a*a
            invalid|=var<0
            d=np.sqrt(np.maximum(0,var))*g
            lo=np.minimum(a-d,o);hi=np.maximum(a+d,o)
        z=np.where(den>=0,hi-o,lo-o)
        f=np.divide(z,den,out=np.ones_like(den),where=abs(den)>1e-12)
        frac=np.minimum(frac,f)
    out=np.maximum(anchor+np.clip(frac,0,1)[:,None]*ray,np.float32(1e-8))
    return out,int(invalid.sum())
def run(x):
    out={}
    for m in MODES:
        v,n=staged(x,m);ref=cpu_clip(x,m);e=abs(v-ref)
        out[str(m)]={'max_abs':float(e.max()),'p99_abs':float(np.quantile(e,.99)),'gt_1e-3':int(np.sum(e>1e-3)),'gt_1e-2':int(np.sum(e>1e-2)),'negative_variance_rows':n}
    return out
if __name__=='__main__':
    import json
    x=make_witness();p=[make_scene(n,0)[-1] for n in ['palette','multi','thin','hidden_third']]
    print(json.dumps({'witness':run(x),'selected_scene_neighborhoods':run(np.concatenate(p))},indent=2))

#!/usr/bin/env python3
"""Synthetic TAA reactive experiment; NumPy only; no source/GPU modifications."""
import numpy as np
rng=np.random.default_rng(41)
H,W,T=48,96,64
X,Y=np.meshgrid(np.arange(W)+.5,np.arange(H)+.5)
L=np.array([.299,.587,.114])
def lum(c):return c@L
def tm(c):return c/(1+c)
def inv(c):return c/np.maximum(1-c,1e-9)
def nb(c):
    p=np.pad(c,((1,1),(1,1),(0,0)),mode='edge')
    return np.stack([p[i:i+H,j:j+W] for i in range(3) for j in range(3)])
def clip(h,c,moving):
    n=nb(c);a=n.mean(0);d=n.std(0)*(0.0 if moving else 1.)
    r=h-a;rat=np.divide(d,np.abs(r),out=np.ones_like(r),where=np.abs(r)>1e-12)
    return np.maximum(a+r*np.minimum(1,rat.min(-1))[...,None],1e-8)
def scene(name,t,x,y):
    base=(.25+.10*np.sin(x*2.25)*np.cos(y*1.7))[...,None]*np.array([1.,.9,.8])
    # Native motion vectors are the background's, VFX cards have no velocity/depth.
    box=np.exp(-((x-(25+0.7*t))**2+(y-23)**2)/28)
    a=np.zeros_like(x);d=np.zeros_like(base)
    if name=='moving_add': d=box[...,None]*np.array([3.,.6,.12])
    if name=='moving_alpha': a=.75*box;d=a[...,None]*(np.array([.05,.6,1.5])-base)
    if name=='static_alpha': a=.50*((x>12)&(x<83));d=a[...,None]*(np.array([.4,.6,.9])-base)
    if name=='static_emissive': d=(.7+.65*np.sin(x*2.8)*np.sin(y*2.6))[...,None]*np.array([1.,.4,.2])
    if name=='extinction': d=(t<26)*np.exp(-((x-40)**2+(y-24)**2)/80)[...,None]*np.array([6.,1.,.25])
    if name=='isoluma': d=(.8*np.exp(-((x-40)**2+(y-24)**2)/100))[...,None]*(np.array([2.,.1,.1]) if t<26 else np.array([.1,.1+1.9*.299/.587,.1]))
    if name=='light_change': base=base*(1 if t<26 else 3.2)
    if name=='noisy_emissive': d=(.6+.5*np.sin(x*2.4)*np.sin(y*2.9))[...,None]*np.array([1.5,.3,.1])
    if name=='thin_animated': d=(abs(y-23-.17*t)<.5)[...,None]*np.array([3.,1.,.5])*(.6+.4*np.sin(x*2.65))[...,None]
    return base+d,base,a
def frame(name,t):
    j=rng.uniform(-.5,.5,2); c,b,a=scene(name,t,X+j[0],Y+j[1])
    if name=='noisy_emissive':c=c+rng.normal(0,.09,c.shape)
    c=np.maximum(c,1e-8)
    ref=np.mean([scene(name,t,X+dx,Y+dy)[0] for dx in np.linspace(-.46875,.46875,16) for dy in np.linspace(-.46875,.46875,16)],0)
    return c,b,a,ref
def run(name):
    global rng
    rng=np.random.default_rng(41)
    methods=['native','current','delta_luma','delta_rgb','alpha_pair','residual_pair','innovation','innovation_guard','oracle_revision','tagged_pair','tagged_delta','separate'] 
    hist={};basehist=None;acc={m:[] for m in methods};refs=[];old=None
    for t in range(T):
        c,b,a,ref=frame(name,t);refs.append(tm(ref))
        # pre/post residual in tone-mapped compositing domain; not alpha alone.
        D=tm(c)-tm(b)
        if old is None:old=(c,b,a,D)
        oc,ob,oa,oD=old
        nd=nb(D);spread=nd.max(0)-nd.min(0)
        # Signed RGB difference; compare with local uncertainty envelope.
        innovation=np.max(np.maximum(np.abs(D-oD)-.5*spread,0),-1)
        raw=np.max(np.abs(D-oD),-1)
        # Safe specialist only if VFX is explicitly marked time-varying; no author revision for static.
        tagged=name in ['moving_add','moving_alpha','extinction','isoluma','thin_animated']
        # Departure guard requires no current residual in neighborhood, not just a single zero sample.
        departure=(np.max(np.abs(nd),axis=(0,3))<.01)&(np.max(abs(oD),-1)>.05)
        if basehist is None:basehist=b
        baseh=tm(clip(basehist,b,False));baseq=tm(b)
        bf=(1/16)*(1-np.abs(lum(baseq)-lum(baseh))/1.001)**2
        basehist=inv(baseh+(baseq-baseh)*bf[...,None])
        for m in methods:
            if m=='separate':
                # Exact compositing algebra for these fixtures; no recovered hidden layer.
                acc[m].append(tm(np.maximum(c+(1-a[...,None])*(basehist-b),0)))
                continue
            if m not in hist:hist[m]=c
            h=tm(clip(hist[m],c,False));q=tm(c)
            f=(1/16)*(1-np.abs(lum(q)-lum(h))/1.001)**2
            r=0.
            if m=='current':r=1.
            if m=='delta_luma':r=np.minimum(1,4*abs(lum(q)-lum(h)))
            if m=='delta_rgb':r=np.minimum(1,4*np.max(abs(q-h),-1))
            if m=='alpha_pair':r=np.minimum(.9,np.maximum(a,oa))
            if m=='residual_pair':r=np.minimum(.9,4*np.maximum(np.max(abs(D),-1),np.max(abs(oD),-1)))
            if m=='innovation':r=np.minimum(.9,4*raw)
            if m=='innovation_guard':r=np.maximum(np.where(tagged,np.minimum(.9,8*innovation),0),departure*.9)
            if m=='tagged_pair' and tagged:r=np.minimum(.9,4*np.maximum(np.max(abs(D),-1),np.max(abs(oD),-1)))
            if m=='tagged_delta' and tagged:r=np.minimum(.9,4*np.max(abs(q-h),-1))
            if m=='oracle_revision':
                # Revision is *authored event*, not truth-derived pixel values. Only abrupt global light or VFX switch.
                r=1. if t==26 and name in ['light_change','isoluma','extinction'] else 0.
            f=np.maximum(f,r)
            out=h+(q-h)*f[...,None]
            hist[m]=inv(out);acc[m].append(out)
        old=(c,b,a,D)
    ref=np.array(refs);res={}
    for m,out in acc.items():
        out=np.array(out);e=out-ref;start=8
        regional= np.mean(e[start:]**2,axis=-1)
        res[m]=[float(np.sqrt(np.mean(regional))),float(np.sqrt(np.mean(np.diff(e[start:],axis=0)**2))),float(np.sqrt(np.mean(np.sort(regional.ravel())[-max(1,regional.size//100):]))),float(np.sqrt(np.mean(e[26:30]**2)))]
    return res
if __name__=='__main__':
    import json,sys
    for name in (sys.argv[1:] or ['moving_add','moving_alpha','static_alpha','static_emissive','extinction','isoluma','light_change','noisy_emissive','thin_animated']):
        print(json.dumps({'case':name,'results':run(name)}),flush=True)

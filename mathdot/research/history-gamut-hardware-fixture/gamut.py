#!/usr/bin/env python3
"""History-color gamut projection math. CPU independent models of published bounds."""
import numpy as np
# Exact numeric axes from Ikkala et al. 2024 supplementary material, CC0 1.0.
# https://webpages.tuni.fi/vga/publications/k_DOP_clipping__supplementary_material.pdf
DOP32=np.array([[1,0,0],[0,1,0],[0,0,1],[.820081,.456727,-.344773],[.540295,.829202,.143195],[.255800,.841084,-.476597],[-.406935,-.389062,.826459],[-.826708,-.382923,-.412219],[.260942,-.577482,.773578],[.254398,.637821,.726957],[.310900,-.728083,-.610930],[.798513,-.556827,-.228738],[.673383,-.163602,-.720964],[-.813922,.369658,-.448201],[.477650,-.853722,.207384],[-.554854,-.041550,-.830910]])
DOP22=np.array([[1,0,0],[0,1,0],[0,0,1],[0,.664104,-.747640],[-.656496,-.656139,.372149],[-.664251,0,-.747509],[-.664672,0,.747135],[0,.664287,.747478],[.657415,-.657637,-.367857],[-.656571,-.657954,-.368796],[.656800,-.655635,.372501]])
RGB=np.eye(3)
YCC=np.array([[.25,.5,.25],[.5,0,-.5],[-.25,.5,-.25]])
def norm2(x):return np.sum(x*x,axis=-1)
def rayclip(C,h,anchor,axes,var=False,gamma=1.,paper=True):
    P=C@axes.T;O=anchor@axes.T;R=(h-anchor)@axes.T
    if var:
        a=P.mean(0);d=P.std(0)*np.asarray(gamma)[...,None]
        lo=np.minimum(a-d,O);hi=np.maximum(a+d,O)
    else:
        lo=P.min(0)-1e-5;hi=P.max(0)+1e-5
    room=np.where(R>=0,hi-O,O-lo)
    t=np.minimum(1,np.min(np.divide(room,abs(R),out=np.ones_like(R),where=abs(R)>1e-12),-1))
    return np.maximum(anchor+(h-anchor)*t[...,None],1e-8)
def native(C,h,gamma=1.):
    return rayclip(C,h,C.mean(0),RGB,True,gamma)
def segment(C,h,native_out,gamma=1.,var=True):
    # C [9,...,3]. Two farthest sweeps recover extremal endpoint pair for exactly collinear samples.
    mu=C.mean(0);i=np.argmax(norm2(C-mu),axis=0)
    a=np.take_along_axis(C,i[None,...,None],axis=0)[0]
    j=np.argmax(norm2(C-a),axis=0);b=np.take_along_axis(C,j[None,...,None],axis=0)[0]
    span=np.sqrt(norm2(b-a));d=(b-a)/np.maximum(span,1e-12)[...,None]
    u=np.sum((C-a)*d,axis=-1)
    residual=C-a-u[...,None]*d
    rad=np.sqrt(np.max(norm2(residual),axis=0))
    lo=u.min(0);hi=u.max(0)
    if var:
        mean=u.mean(0);dev=u.std(0)*gamma
        lo=np.maximum(lo,mean-dev);hi=np.minimum(hi,mean+dev)
    # Fixed rank/contrast guard, no scene labels. Tube only if all observed samples are near one line.
    admitted=(span>=.03)&(rad<=.02*span)&(rad<=.01)
    t=np.sum((h-a)*d,axis=-1)
    perp=h-a-t[...,None]*d;pr=np.sqrt(norm2(perp))
    # Same axial variance semantics on exact collinear case; keep bounded observed orthogonal variation.
    cap=rad+1e-5
    out=a+np.clip(t,lo,hi)[...,None]*d+perp*np.minimum(1,cap/np.maximum(pr,1e-12))[...,None]
    out=np.maximum(out,1e-8)
    return np.where(admitted[...,None],out,native_out),admitted,rad
def adaptive_axis(C,h,native_out):
    # Simpler extra support axis, no closest-point projection; native ray anchor is mean.
    mu=C.mean(0);r=h-mu;v0=np.argmax(norm2(C-mu),axis=0)
    u=np.take_along_axis(C-mu,v0[None,...,None],axis=0)[0]
    n=r-u*(np.sum(r*u,axis=-1)/np.maximum(norm2(u),1e-12))[...,None]
    n/=np.maximum(np.sqrt(norm2(n)),1e-12)[...,None]
    s=np.sum((C-mu)*n,axis=-1);den=np.sum(r*n,axis=-1);mx=np.max(s,axis=0)+1e-5
    t=np.minimum(1,np.divide(mx,den,out=np.ones_like(den),where=den>1e-12))
    # Apply along native ray only if more restrictive.
    nnorm=norm2(r)
    native_t=np.divide(np.sum((native_out-mu)*r,axis=-1),nnorm,out=np.ones_like(nnorm),where=nnorm>1e-12)
    return np.maximum(mu+np.minimum(t,native_t)[...,None]*r,1e-8)
def witness():
    rng=np.random.default_rng(13);out={}
    for name in ['orthogonal','axial','arbitrary','noisy','three_color','hidden_third']:
        n=4096
        a=rng.uniform(.05,.95,(n,3));b=rng.uniform(.05,.95,(n,3));d=b-a
        v=rng.uniform(0,1,(9,n));v[0]=0;v[1]=1
        C=a+v[...,None]*d
        t=rng.uniform(.1,.9,n);truth=a+t[...,None]*d
        noise=rng.normal(0,.28,(n,3))
        orth=noise-d*(np.sum(noise*d,axis=-1)/np.maximum(norm2(d),1e-12))[...,None]
        if name=='orthogonal':h=truth+orth
        if name=='axial':h=truth+d*rng.normal(0,.5,n)[...,None]
        if name=='arbitrary':h=truth+noise
        if name=='noisy':C=C+rng.normal(0,.022,C.shape);h=truth+orth
        if name=='three_color':
            C[2:4]=rng.uniform(.05,.95,(2,n,3));truth=C.mean(0);h=truth+noise
        if name=='hidden_third':truth=rng.uniform(.05,.95,(n,3));h=truth
        h=np.clip(h,0,1);C=np.clip(C,0,1)
        N=native(C,h);sv,gate,rad=segment(C,h,N);sf,_,_=segment(C,h,N,var=False)
        methods={'native':N,'YCoCg_var':rayclip(C,h,C.mean(0),YCC,True),'DOP22':rayclip(C,h,C[4],DOP22),'DOP32':rayclip(C,h,C[4],DOP32),'DOP32var':rayclip(C,h,C[4],DOP32,True),'adaptive_axis':adaptive_axis(C,h,N),'segment_var':sv,'segment_full':sf,'raw':h}
        out[name]={'gate':float(gate.mean()),'scores':{k:[float(np.sqrt(np.mean((u-truth)**2))),float(np.quantile(np.sqrt(norm2(u-truth)),.99))] for k,u in methods.items()}}
    return out
if __name__=='__main__':
    import json
    print(json.dumps(witness(),indent=2))

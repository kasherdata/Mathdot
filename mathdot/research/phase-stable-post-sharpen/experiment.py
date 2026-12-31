#!/usr/bin/env python3
"""Synthetic after-upsample sharpening; NumPy/SciPy, no renderer changes."""
import numpy as np
from scipy.ndimage import map_coordinates
import json,sys
H,W=96,128
L=np.array([.2126,.7152,.0722])
def analytic(name,x,y,phase):
    x=x-phase; y=y-.61*phase
    if name=='face':
        oval=np.clip((1-((x-64)/34)**2-((y-48)/40)**2)*20+.5,0,1)
        skin=(.50+.12*np.cos((x-55)/30)+.06*np.sin(y/13)+.025*np.sin(2.6*x)*np.cos(2.1*y))[...,None]*np.array([1,.76,.66])
        eye=np.exp(-((abs(x-64)-13)/5)**2-((y-44)/2.5)**2)
        brow=np.exp(-((abs(x-64)-13)/6)**2-((y-39)/1.1)**2)
        lip=np.exp(-((x-64)/9)**2-((y-66)/2)**2)
        skin=skin*(1-.78*eye[...,None]-.45*brow[...,None])-.16*lip[...,None]*np.array([.3,1,1.])
        return .13*(1-oval[...,None])+skin*oval[...,None]
    if name=='lines':
        d=np.minimum(abs((x+.39*y)%15-7.5),abs((x-.75*y)%19-9.5))
        a=np.clip((.65-d)*9+.5,0,1);return .15+a[...,None]*np.array([.7,.55,.3])
    if name=='foliage':
        a=(np.sin(x*.39+y*.12)*np.sin(y*.34-x*.08)+.35*np.sin(1.55*x+1.28*y))>.18
        g=.40+.12*np.sin(.6*x)*np.cos(.77*y)
        return .12+(a*g)[...,None]*np.array([.45,1,.32])
    if name=='bricks':
        yy=y%15;xx=(x+17*(np.floor(y/15)%2))%34
        mortar=(np.minimum(np.minimum(yy,15-yy),np.minimum(xx,34-xx))<.8)
        val=.51+.035*np.sin(1.4*x)*np.sin(1.8*y)+.04*np.cos(.3*x+.1*y)
        return np.where(mortar[...,None],.18,val[...,None]*np.array([1.,.72,.56]))
    if name=='dark_noise':
        return .08+(.012*np.sin(x*1.8+y*1.7)+.008*np.cos(x*.6-y*1.4))[...,None]*np.array([1.,.8,.5])
    if name=='step':
        a=np.clip((x+.36*y-72)*20+.5,0,1)
        return .20+a[...,None]*np.array([.61,.43,.29])
    if name=='sine':
        return .48+(.19*np.sin(x*1.2+y*.35)+.10*np.cos(.72*x-.6*y))[...,None]*np.array([1.,.7,.4])
    if name=='checker':
        a=((np.floor(x/2.1)+np.floor(y/2.1))%2)
        return .14+a[...,None]*np.array([.70,.51,.36])
    raise ValueError(name)
def sample(name,h,w,ratio,phase,n=8):
    yy,xx=np.meshgrid(np.arange(h)+.5,np.arange(w)+.5,indexing='ij');rx=W/w;ry=H/h;x=xx*rx;y=yy*ry
    z=np.zeros((h,w,3))
    for t in (np.arange(n)+.5)/n-.5:
        for s in (np.arange(n)+.5)/n-.5:
            z+=np.broadcast_to(analytic(name,x+s*rx,y+t*ry,phase),(h,w,3))
    return np.clip(z/(n*n),0,1)
def lanczos_weights(n,m):
    r=m/n;p=(np.arange(m)+.5)/r-.5;q=p[:,None]-np.arange(n)[None,:]
    w=np.sinc(q)*np.sinc(q/3)*(abs(q)<3)
    return w/np.sum(w,axis=1,keepdims=True)
def upscale(im,mode):
    h,w,_=im.shape
    if mode=='lanczos':
        ay=lanczos_weights(h,H);ax=lanczos_weights(w,W)
        return np.clip(np.einsum('ij,jkc,lk->ilc',ay,im,ax,optimize=True),0,1)
    yy,xx=np.meshgrid((np.arange(H)+.5)*h/H-.5,(np.arange(W)+.5)*w/W-.5,indexing='ij')
    return np.clip(np.stack([map_coordinates(im[...,c],[yy,xx],order=3 if mode=='cubic' else 1,mode='nearest') for c in range(3)],-1),0,1)
def taps(e):
    p=np.pad(e,((1,1),(1,1),(0,0)),mode='edge')
    return p[:-2,1:-1],p[1:-1,:-2],p[1:-1,2:],p[2:,1:-1]
def div(a,b):return np.divide(a,b,out=np.zeros_like(a),where=abs(b)>1e-12)
def prepare(e):
    u,l,r,d=taps(e);q=np.stack([u,l,r,d]);mn=q.min(0);mx=q.max(0)
    # mathematical real-arithmetic transcription of vendored RCAS five-tap limiter, not vendor source code.
    m=np.minimum(mn,e);M=np.maximum(mx,e)
    hit1=div(m,4*mx);hit2=div(1-M,4*mn-4)
    lobe=np.clip(np.max(np.maximum(-hit1,hit2),-1),-.1875,0)
    y=np.stack([u,l,e,r,d])@np.array([.5,1,.5]);noise=1-.5*np.clip(div(abs(y[[0,1,3,4]].mean(0)-y[2]),y.max(0)-y.min(0)),0,1)
    el=e@L;ul=u@L;ll=l@L;rl=r@L;dl=d@L
    den=abs(ul-el)+abs(ll-el)+abs(rl-el)+abs(dl-el)
    coh=np.clip(div(abs(rl-ll)+abs(dl-ul),den),0,1)
    cx=2*el-ll-rl;cy=2*el-ul-dl
    anis=div(abs(cx-cy),abs(cx)+abs(cy))
    # continuous, no hard phase classification; retain a fraction for ridge-like local curvature
    conf=np.maximum(coh,.6*anis)
    return q.sum(0),m,M,lobe,noise,coh,anis,conf
def sharpen(e,prep,strength,method):
    S,m,M,lb,nz,coh,anis,conf=prep
    if method=='off':return e
    lobe=lb*strength
    if method=='rcas_denoise':lobe*=nz
    if method=='unsharp':out=e+.6*strength*(e-S/4)
    else:
        if method=='candidate':lobe*=.35+.65*conf
        out=(e+lobe[...,None]*S)/(1+4*lobe[...,None])
    if method in ['localclip','candidate']:
        # one common RGB scaling keeps direction of proposed RGB displacement.
        allowance=.03 if method=='localclip' else .03+.12*(1-coh)*anis
        slack=(M-m)*np.asarray(allowance)[...,None]
        D=out-e; head=np.where(D>0,M+slack-e,e-(m-slack))
        a=np.minimum(1,np.min(np.divide(head,abs(D),out=np.ones_like(D),where=abs(D)>1e-12),-1))
        out=e+a[...,None]*D
    return np.clip(out,0,1)
def metric(seq,refs):
    e=np.array(seq)-np.array(refs);s=np.mean(e**2,axis=-1);k=max(1,s.size//100)
    # Interior excludes boundary behavior, temporal residual includes motion not native camera vectors.
    return [float(np.sqrt(s.mean())),float(np.sqrt(np.mean(np.diff(e,axis=0)**2))),float(np.sqrt(np.mean(np.partition(s.ravel(),-k)[-k:])))]
def run(name,ratio,mode):
    rng=np.random.default_rng(12)
    methods=['off','rcas','rcas_denoise','unsharp','localclip','candidate']
    keys=[(m,s) for m in methods for s in ([0.] if m=='off' else [.125,.25,.5,.75,1.])]
    outs={k:[] for k in keys};refs=[];base=[]
    for phase in np.linspace(0,3.75,16):
        ref=sample(name,H,W,1,phase);small=sample(name,round(H/ratio),round(W/ratio),ratio,phase)
        if name=='dark_noise':small=np.clip(small+rng.normal(0,.007,small.shape),0,1)
        e=upscale(small,mode);refs.append(ref);p=prepare(e)
        for k in keys:outs[k].append(sharpen(e,p,k[1],k[0]))
    return {m+':'+str(s):metric(o,refs) for (m,s),o in outs.items()}
if __name__=='__main__':
    for n in sys.argv[1:] or ['face','lines','foliage','bricks','dark_noise','step','sine','checker']:
        for ratio in [2,1.5]:
            for mode in ['lanczos','cubic']:
                print(json.dumps({'scene':n,'ratio':ratio,'upscale':mode,'results':run(n,ratio,mode)}),flush=True)

#!/usr/bin/env python3
"""Exploratory physical-linear coverage mixture on guarded rank-one color segments."""
import scene_test as S
from scene_test import *
def local_scene(name,t,x,y):
    if name=='hdr_glint':
        # stationary sparse bright thin feature; can disappear from all current samples.
        mask=(abs((x+.18*y)%9-4.5)<.10)&(abs((y-.1*x)%7-3.5)<1.2)
        v=.08+mask[...,None]*np.array([20.,14.,5.])
        return v,np.zeros_like(x,int),np.zeros_like(x),np.zeros_like(x)
    if name=='hdr_tint':
        v=(.04+2.5*(.5+.5*np.sin(1.2*x+.3*y))**4)[...,None]*np.array([1.,.63,.28])
        return v,np.zeros_like(x,int),np.zeros_like(x),np.zeros_like(x)
    return scene(name,t,x,y)
def ref(name,t,n=16):
    out=np.zeros((H,W,3))
    for dy in (np.arange(n)+.5)/n-.5:
        for dx in (np.arange(n)+.5)/n-.5:out+=local_scene(name,t,X+dx,Y+dy)[0]
    return out/n**2
def run_linear(name,phase=0):
    methods=['native','linear_native','linear_segment_var','hybrid_segment_var','hybrid_segment_full','hybrid_native']
    hist={};scores={k:[] for k in methods};gate=[];refs=[];idsold=None;vxold=None;vyold=None;local=[]
    for t in range(T):
        j=J[(t+phase)%16];c,ids,vx,vy=local_scene(name,t,X+j[0],Y+j[1]);refs.append(tm(ref(name,t)))
        xx=X-.5-vx;yy=Y-.5-vy;ix=np.clip(np.floor(xx+.5).astype(int),0,W-1);iy=np.clip(np.floor(yy+.5).astype(int),0,H-1)
        if idsold is None:idsold=ids;vxold=vx;vyold=vy
        bad=(idsold[iy,ix]!=ids);local.append(bad)
        speed=np.clip(np.sqrt(vx*vx+vy*vy)/1080/.02,0,1);gamma=1-speed*speed*(3-2*speed)
        df=np.sqrt((vx-vxold[iy,ix])**2+(vy-vyold[iy,ix])**2)
        a=np.minimum(1,1/16+np.maximum(0,df-2.5)*.01);C=hood(c);q=tm(c)
        for m in methods:
            h=reproj(hist.get(m,c),xx,yy);N=native(C,h,gamma)
            Sg,g,_=segment(C,h,N,gamma,m!='hybrid_segment_full')
            if m=='hybrid_segment_var':gate.append(g)
            base=N if m in ['native','linear_native','hybrid_native'] else Sg
            out=tm(base)
            f=a*(1-np.abs(q@L-out@L)/1.001)**2
            f=np.where((xx<0)|(xx>W-1)|(yy<0)|(yy>H-1),1,f)
            nonlinear=inv(out+(q-out)*f[...,None])
            linear=base+(c-base)*f[...,None]
            if m=='native':stored=nonlinear
            elif m.startswith('linear'):stored=linear
            else:stored=np.where(g[...,None],linear,nonlinear)
            hist[m]=stored;scores[m].append(tm(stored))
        idsold=ids;vxold=vx;vyold=vy
    refs=np.array(refs);gate=np.array(gate)[8:,2:-2,2:-2];loc=np.array(local)[8:,2:-2,2:-2];res={}
    for m,out in scores.items():
        e=(np.array(out)-refs)[8:,2:-2,2:-2];sq=np.mean(e*e,axis=-1);k=max(1,sq.size//100)
        res[m]=[float(np.sqrt(sq.mean())),float(np.sqrt(np.mean(np.diff(e,axis=0)**2))),float(np.sqrt(np.mean(np.partition(sq.ravel(),-k)[-k:]))),float(np.sqrt(sq[loc].mean())) if loc.any() else None,float(np.sqrt(sq[gate].mean())) if gate.any() else None]
    return {'scores':res,'gate':float(gate.mean())}
if __name__=='__main__':
    for name in sys.argv[1:] or ['palette','tint','multi','noise','static','tint_static','thin','hidden_third','palette_shift','hdr_glint','hdr_tint']:
        for phase in [0,7]:print(json.dumps({'scene':name,'phase':phase,**run_linear(name,phase)}),flush=True)

#!/usr/bin/env python3
"""Scene-shaped TAA color gamut witnesses; source-shaped resolve, not native timing."""
import numpy as np
from gamut import *
import json,sys
H,W,T=36,56,48
X,Y=np.meshgrid(np.arange(W)+.5,np.arange(H)+.5)
L=np.array([.299,.587,.114])
def halton(i,b):
    f=1.;r=0.
    while i:
        f/=b;r+=f*(i%b);i//=b
    return r-.5
J=np.array([[halton(i,2),halton(i,3)] for i in range(16)])
def scene(name,t,x,y):
    # Background palette is two authored colors or a single tinted scalar material.
    d=(np.sin(x*1.9+y*.62)>.1).astype(float)
    A=np.array([.64,.12,.15]);B=np.array([.08,.58,.19])
    if name in ['tint','tint_static']:
        d=.5+.4*np.sin(x*1.62+y*.13)*np.cos(y*.91);A=np.array([.09,.04,.02]);B=np.array([.9,.62,.42])
    if name=='thin':
        d=(abs((x+.34*y)%8-4)<.35).astype(float);A=np.array([.08,.2,.65]);B=np.array([.85,.74,.12])
    if name=='palette_shift':
        d=(np.sin((x-.28*t)*1.9+y*.62)>.1).astype(float)
    bg=A+d[...,None]*(B-A)
    if name=='multi':
        d2=.5+.48*np.sin(1.8*y-.48*x)
        bg=bg*(.5+.5*d2[...,None])+d2[...,None]*np.array([.04,.13,.4])
    if name=='noise':
        bg+=.025*np.stack([np.sin(11.7*x+7.8*y),np.sin(13.6*x-9.5*y),np.sin(8.4*x-12.7*y)],-1)
    if name=='hidden_third':
        # a narrow blue subpixel band periodically absent from current 3x3 sample rows.
        hidden=abs((x*.13+y)%5-2.5)<.12
        bg=np.where(hidden[...,None],np.array([.05,.16,.9]),bg)
    if name in ['static','tint_static','thin','hidden_third','palette_shift']:
        return np.clip(bg,0,1),np.zeros_like(x,int),np.zeros_like(x),np.zeros_like(x)
    # Moving broad blue mask over background, true geometry vector on mask, none on background.
    v=(1.13,.07);u=x-(5+v[0]*t);z=y-(17+v[1]*t);k=(abs(u)<6)&(abs(z)<13)
    c=np.where(k[...,None],np.array([.05,.10,.86]),bg)
    return np.clip(c,0,1),k.astype(int),k*v[0],k*v[1]
def reference(name,t,n=16):
    r=np.zeros((H,W,3))
    for dy in (np.arange(n)+.5)/n-.5:
        for dx in (np.arange(n)+.5)/n-.5:r+=scene(name,t,X+dx,Y+dy)[0]
    return r/n**2
def catw(f):return [-.5*f+f*f-.5*f**3,1-2.5*f*f+1.5*f**3,.5*f+2*f*f-1.5*f**3,-.5*f*f+.5*f**3]
def reproj(hist,x,y):
    if np.all(x==X-.5) and np.all(y==Y-.5):return hist
    bx=np.floor(x).astype(int);by=np.floor(y).astype(int);wx=catw(x-bx);wy=catw(y-by);out=np.zeros_like(hist)
    for i in range(4):
        for j in range(4):out+=hist[np.clip(by+i-1,0,H-1),np.clip(bx+j-1,0,W-1)]*(wy[i]*wx[j])[...,None]
    return np.maximum(out,0)
def hood(c):
    p=np.pad(c,((1,1),(1,1),(0,0)),mode='edge')
    return np.stack([p[i:i+H,j:j+W] for i in range(3) for j in range(3)])
def tm(c):return c/(1+c)
def inv(c):return c/np.maximum(1-c,1e-8)
def run(name,phase=0):
    methods=['native','YCC_var','DOP22','DOP32','DOP32var','DOP32_mean','adaptive_axis','segment_var','segment_full']
    hist={};scores={k:[] for k in methods};gate=[];refs=[];idsold=None;vxold=None;vyold=None;local=[]
    for t in range(T):
        j=J[(t+phase)%16];c,ids,vx,vy=scene(name,t,X+j[0],Y+j[1])
        ref=reference(name,t);refs.append(tm(ref))
        xx=X-.5-vx;yy=Y-.5-vy;ix=np.clip(np.floor(xx+.5).astype(int),0,W-1);iy=np.clip(np.floor(yy+.5).astype(int),0,H-1)
        if idsold is None:idsold=ids;vxold=vx;vyold=vy
        bad=(idsold[iy,ix]!=ids);local.append(bad)
        speed=np.sqrt(vx*vx+vy*vy)/1080/.02;speed=np.clip(speed,0,1)
        gamma=1-speed*speed*(3-2*speed)
        df=np.sqrt((vx-vxold[iy,ix])**2+(vy-vyold[iy,ix])**2)
        a=np.minimum(1,1/16+np.maximum(0,df-2.5)*.01)
        C=hood(c)
        for m in methods:
            h=reproj(hist.get(m,c),xx,yy)
            N=native(C,h,gamma)
            if m=='native':out=N
            elif m=='YCC_var':out=rayclip(C,h,C.mean(0),YCC,True,gamma)
            elif m=='DOP22':out=rayclip(C,h,c,DOP22)
            elif m=='DOP32':out=rayclip(C,h,c,DOP32)
            elif m=='DOP32var':out=rayclip(C,h,c,DOP32,True,gamma)
            elif m=='DOP32_mean':out=rayclip(C,h,C.mean(0),DOP32)
            elif m=='adaptive_axis':out=adaptive_axis(C,h,N)
            else:
                out,g,_=segment(C,h,N,gamma,m=='segment_var')
                if m=='segment_var':gate.append(g)
            q=tm(c);out=tm(out)
            f=a*(1-np.abs(q@L-out@L)/1.001)**2
            f=np.where((xx<0)|(xx>W-1)|(yy<0)|(yy>H-1),1,f)
            out+=(q-out)*f[...,None]
            hist[m]=inv(out);scores[m].append(out)
        idsold=ids;vxold=vx;vyold=vy
    ref=np.array(refs);gate=np.array(gate)[8:,2:-2,2:-2];loc=np.array(local)[8:,2:-2,2:-2];res={}
    for m,out in scores.items():
        e=(np.array(out)-ref)[8:,2:-2,2:-2];sq=np.mean(e*e,axis=-1);k=max(1,sq.size//100)
        res[m]=[float(np.sqrt(sq.mean())),float(np.sqrt(np.mean(np.diff(e,axis=0)**2))),float(np.sqrt(np.mean(np.partition(sq.ravel(),-k)[-k:]))),float(np.sqrt(sq[loc].mean())) if loc.any() else None,float(np.sqrt(sq[gate].mean())) if gate.any() else None]
    return {'scores':res,'gate':float(gate.mean()),'mismatch':float(loc.mean()),'gate_on_mismatch':float(gate[loc].mean()) if loc.any() else None}
if __name__=='__main__':
    for name in sys.argv[1:] or ['palette','tint','multi','noise','static','tint_static','thin','hidden_third','palette_shift']:
        for phase in [0,7]:
            print(json.dumps({'scene':name,'phase':phase,**run(name,phase)}),flush=True)

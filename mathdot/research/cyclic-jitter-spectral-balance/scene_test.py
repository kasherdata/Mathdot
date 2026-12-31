#!/usr/bin/env python3
"""Source-shaped TAA comparison: one jittered sample per pixel per frame; same history/filter."""
import numpy as np
import json,sys
from optimize import sets,N
H,W,T=48,64,64
X,Y=np.meshgrid(np.arange(W)+.5,np.arange(H)+.5)
L=np.array([.299,.587,.114])
def scene(name,t,x,y):
    # Coordinates and source motion in pixels. Some scene shading moves without geometry vectors.
    v={'wire_move':(.29,-.16),'face_move':(.37,.09),'leaf':(.41,-.12),'panel':(1.26,.13),'checker_move':(.72,.31),'untracked':(.33,.17)}.get(name,(0.,0.))
    u=x-v[0]*t;vcoord=y-v[1]*t
    bg=(.22+.05*np.sin(x*2.3)*np.cos(y*1.9))[...,None]*np.array([1.,.88,.72])
    if name=='linear':
        c=np.broadcast_to((.15+.004*x+.002*y)[...,None],x.shape+(3,))
    elif name.startswith('wire'):
        d=np.minimum(abs((u+.67*vcoord)%9-4.5),abs((u-.31*vcoord)%13-6.5))
        a=d<.43;c=.12+a[...,None]*np.array([.7,.6,.4])
    elif name.startswith('face'):
        o=((u-32)/21)**2+((vcoord-24)/22)**2<1
        skin=(.52+.08*np.cos((u-29)*.12)+.025*np.sin(2.71*u)*np.cos(2.31*vcoord))[...,None]*np.array([1,.77,.64])
        eyes=np.exp(-((abs(u-32)-8)/3.2)**2-((vcoord-20)/1.4)**2)
        brow=np.exp(-((abs(u-32)-8)/4)**2-((vcoord-17)/.5)**2)
        lip=np.exp(-((u-32)/5)**2-((vcoord-33)/1.1)**2)
        skin=skin*(1-.65*eyes[...,None]-.5*brow[...,None])-.13*lip[...,None]*np.array([.3,1,1])
        c=np.where(o[...,None],skin,.12)
    elif name.startswith('checker'):
        a=(np.floor(u/1.8)+np.floor(vcoord/1.8))%2
        c=.16+a[...,None]*np.array([.6,.4,.25])
    elif name=='untracked':
        c=.3+(.18*np.sin(3.8*u+.9*vcoord)+.08*np.sin(2.2*vcoord-u))[...,None]*np.array([1,.8,.5])
        v=(0.,0.)
    elif name=='leaf':
        a=(np.sin(.55*u+.08*vcoord)*np.sin(.39*vcoord-.14*u)+.27*np.sin(2.4*u+1.7*vcoord))>.18
        c=np.where(a[...,None],np.array([.16,.55,.12]),bg)
        return c,a.astype(int),a*v[0],a*v[1]
    elif name=='panel':
        a=(abs(u-10)<8)&(abs(vcoord-23)<18)
        c=np.where(a[...,None],(.5+.15*np.sin(u*1.1))[...,None]*np.array([1.,.65,.3]),bg)
        return c,a.astype(int),a*v[0],a*v[1]
    else:raise ValueError(name)
    return np.clip(c,0,1),np.ones(x.shape,int),np.full(x.shape,v[0]),np.full(x.shape,v[1])
def sample_ref(name,t,n=12):
    c=np.zeros((H,W,3))
    for y in (np.arange(n)+.5)/n-.5:
        for x in (np.arange(n)+.5)/n-.5:c+=scene(name,t,X+x,Y+y)[0]
    return c/(n*n)
def catw(f):
    return [-.5*f+f*f-.5*f**3,1-2.5*f*f+1.5*f**3,.5*f+2*f*f-1.5*f**3,-.5*f*f+.5*f**3]
def reproj(hist,x,y):
    bx=np.floor(x).astype(int);by=np.floor(y).astype(int);wx=catw(x-bx);wy=catw(y-by)
    out=np.zeros_like(hist)
    for i in range(4):
        for j in range(4):out+=hist[np.clip(by+i-1,0,H-1),np.clip(bx+j-1,0,W-1)]*(wy[i]*wx[j])[...,None]
    return np.maximum(out,0)
def hood(c):
    p=np.pad(c,((1,1),(1,1),(0,0)),mode='edge')
    return np.stack([p[i:i+H,j:j+W] for i in range(3) for j in range(3)])
def tm(c):return c/(1+c)
def inv(c):return c/np.maximum(1-c,1e-8)
def make_ref(name):
    return np.array([sample_ref(name,t) for t in range(T)])
def run(name,p,ref,origin,reset):
    hist=None;last_ids=None;last_v=None;outputs=[];uncovered=[]
    for t in range(T):
        j=p[(t+origin)%N]
        c,_,_,_=scene(name,t,X+j[0],Y+j[1])
        # Actual source motion excludes jitter; sample depth/coverage at the jittered point.
        _,ids,vx,vy=scene(name,t,X+j[0],Y+j[1])
        xx=X-.5-vx;yy=Y-.5-vy
        xidx=np.clip(np.floor(xx+.5).astype(int),0,W-1);yidx=np.clip(np.floor(yy+.5).astype(int),0,H-1)
        valid=(xx>=0)&(xx<W-1)&(yy>=0)&(yy<H-1)
        if hist is None:
            hist=c;outputs.append(tm(c));last_ids=ids;last_v=(vx,vy);uncovered.append(np.zeros_like(ids,bool));continue
        invalid=~valid | (last_ids[yidx,xidx]!=ids)
        d=np.sqrt((vx-last_v[0][yidx,xidx])**2+(vy-last_v[1][yidx,xidx])**2)
        a=np.minimum(1,1/16+np.maximum(0,d-2.5)*.01)
        h=reproj(hist,xx,yy)
        ns=hood(c);mu=ns.mean(0);dev=ns.std(0)
        # Source variable variance roughly 1 at 1080p; smoothstep of normalized velocity.
        f=np.clip(np.sqrt(vx*vx+vy*vy)/1080/.02,0,1);box=1-f*f*(3-2*f)
        dev*=box[...,None]
        r=h-mu;u=np.divide(dev,abs(r),out=np.ones_like(r),where=abs(r)>1e-8)
        h=np.maximum(mu+r*np.minimum(1,u.min(-1))[...,None],1e-8)
        h=tm(h);q=tm(c)
        a*= (1-abs(q@L-h@L)/1.001)**2
        a=np.where(~valid | (invalid&reset),1,a)
        out=h+(q-h)*a[...,None];hist=inv(out);outputs.append(out);uncovered.append(invalid)
        last_ids=ids;last_v=(vx,vy)
    e=np.array(outputs)-tm(ref);s=e[8:,3:-3,3:-3];sq=np.mean(s*s,axis=-1);k=max(1,sq.size//100);mask=np.array(uncovered)[8:,3:-3,3:-3]
    return [float(np.sqrt(np.mean(sq))),float(np.sqrt(np.mean(np.diff(s,axis=0)**2))),float(np.sqrt(np.mean(np.partition(sq.ravel(),-k)[-k:]))),float(np.sqrt(np.mean(sq[mask]))) if mask.any() else None]
def main(points,names):
    for name in names:
        ref=make_ref(name);res={}
        for label,p in points.items():
            # Alternate phase origins, and optional full known disocclusion reset on layered cases.
            res[label]={}
            for origin in [0,7]:
                for reset in ([False,True] if name in ['leaf','panel'] else [False]):
                    res[label][str(origin)+':'+str(int(reset))]=run(name,p,ref,origin,reset)
        print(json.dumps({'scene':name,'results':res}),flush=True)
if __name__=='__main__':
    with open('sequences.json') as f:pts={k:np.array(v['points']) for k,v in json.load(f).items()}
    main(pts,sys.argv[1:] or ['linear','wire_static','wire_move','face_static','face_move','checker_move','leaf','panel','untracked'])

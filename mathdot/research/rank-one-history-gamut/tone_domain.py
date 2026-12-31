#!/usr/bin/env python3
"""Exploratory matched domain: native blends per-channel Reinhard, but clips linear RGB."""
from scene_test import *
def run_tone(name,phase=0):
    methods=['native','RGB_tm','YCC_tm','DOP32_tm','DOP32var_tm','segment_var_tm','segment_full_tm']
    hist={};scores={k:[] for k in methods};gate=[];refs=[];idsold=None;vxold=None;vyold=None;local=[]
    for t in range(T):
        j=J[(t+phase)%16];c,ids,vx,vy=scene(name,t,X+j[0],Y+j[1]);refs.append(tm(reference(name,t)))
        xx=X-.5-vx;yy=Y-.5-vy;ix=np.clip(np.floor(xx+.5).astype(int),0,W-1);iy=np.clip(np.floor(yy+.5).astype(int),0,H-1)
        if idsold is None:idsold=ids;vxold=vx;vyold=vy
        bad=(idsold[iy,ix]!=ids);local.append(bad)
        speed=np.clip(np.sqrt(vx*vx+vy*vy)/1080/.02,0,1);gamma=1-speed*speed*(3-2*speed)
        df=np.sqrt((vx-vxold[iy,ix])**2+(vy-vyold[iy,ix])**2)
        a=np.minimum(1,1/16+np.maximum(0,df-2.5)*.01)
        C=hood(c);Q=tm(C);q=tm(c)
        for m in methods:
            h=reproj(hist.get(m,c),xx,yy);qh=tm(h)
            if m=='native':out=tm(native(C,h,gamma))
            elif m=='RGB_tm':out=native(Q,qh,gamma)
            elif m=='YCC_tm':out=rayclip(Q,qh,Q.mean(0),YCC,True,gamma)
            elif m=='DOP32_tm':out=rayclip(Q,qh,q,DOP32)
            elif m=='DOP32var_tm':out=rayclip(Q,qh,q,DOP32,True,gamma)
            else:
                out,g,_=segment(Q,qh,native(Q,qh,gamma),gamma,m=='segment_var_tm')
                if m=='segment_var_tm':gate.append(g)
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
            print(json.dumps({'scene':name,'phase':phase,**run_tone(name,phase)}),flush=True)

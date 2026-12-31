#!/usr/bin/env python3
"""Create exact archived witness records and source-shaped frame sequence data on authorized PC."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from gamut import *
import scene_test as S
MODES={0:'native',1:'YCC_mean',2:'DOP22_mean_var',3:'DOP22_current_var',4:'DOP32_mean_var',5:'DOP32_current_var',6:'DOP32_current_minmax',7:'RGB_current_var',8:'DOP32_author_raw',9:'DOP32_mean_minmax',10:'RGB_centered',11:'DOP22_centered_mean',12:'DOP32_centered_mean',13:'DOP32_centered_current'}
CASES=['orthogonal','axial','arbitrary','noisy','three_color','hidden_third']
SCENES=['palette','tint','multi','noise','static','tint_static','thin','hidden_third','palette_shift']
def make_witness():
    rng=np.random.default_rng(13);allrows=[]
    for k,name in enumerate(CASES):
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
        rec=np.zeros((n,12,4),np.float32);rec[:,:9,:3]=C.transpose(1,0,2);rec[:,9,:3]=h
        rec[:,10]=[1.,1/16,k,0.];rec[:,11,:3]=truth;allrows.append(rec)
    return np.concatenate(allrows)
def make_scene(name,phase=0):
    cur=[];vel=[];refs=[];ids_all=[];packet=[];hist=None;vxold=None;vyold=None
    for t in range(S.T):
        j=S.J[(t+phase)%16];c,ids,vx,vy=S.scene(name,t,S.X+j[0],S.Y+j[1]);ref=S.reference(name,t)
        cur.append(np.concatenate([c,np.ones(c.shape[:-1]+(1,))],-1).astype('<f2'))
        vel.append(np.stack([-vx,-vy],-1).astype('<f2'))
        refs.append(np.concatenate([ref,np.ones(ref.shape[:-1]+(1,))],-1).astype('<f2'));ids_all.append(ids.astype('u1'))
        xx=S.X-.5-vx;yy=S.Y-.5-vy
        ix=np.clip(np.floor(xx+.5).astype(int),0,S.W-1);iy=np.clip(np.floor(yy+.5).astype(int),0,S.H-1)
        if hist is None:hist=c.copy();vxold=vx;vyold=vy
        speed=np.clip(np.sqrt(vx*vx+vy*vy)/1080/.02,0,1);gamma=1-speed*speed*(3-2*speed)
        df=np.sqrt((vx-vxold[iy,ix])**2+(vy-vyold[iy,ix])**2)
        alpha=np.minimum(1,1/16+np.maximum(0,df-2.5)*.01)
        h=S.reproj(hist,xx,yy);C=S.hood(c)
        if t in [8,16,24,32,40,47]:
            # All every-fourth pixel centers plus actual moving-object boundary neighbors.
            mask=(np.indices((S.H,S.W))[0]%4==0)&(np.indices((S.H,S.W))[1]%4==0)
            mask|=(ids!=np.roll(ids,1,0))|(ids!=np.roll(ids,1,1))
            mask&=(xx>=0)&(xx<=S.W-1)&(yy>=0)&(yy<=S.H-1)
            n=int(mask.sum());rec=np.zeros((n,12,4),np.float32);rec[:,:9,:3]=C[:,mask,:].transpose(1,0,2);rec[:,9,:3]=h[mask]
            rec[:,10,0]=gamma[mask];rec[:,10,1]=alpha[mask];rec[:,10,2]=6+SCENES.index(name);rec[:,10,3]=t;rec[:,11,:3]=ref[mask];packet.append(rec)
        G=native(C,h,gamma);q=S.tm(c);G=S.tm(G)
        f=alpha*(1-np.abs(q@S.L-G@S.L)/1.001)**2
        f=np.where((xx<0)|(xx>S.W-1)|(yy<0)|(yy>S.H-1),1,f)
        hist=S.inv(G+(q-G)*f[...,None]);vxold=vx;vyold=vy
    return np.array(cur),np.array(vel),np.array(refs),np.array(ids_all),np.concatenate(packet)
def cpu_clip(rec,mode):
    C=rec[:,:9,:3].astype(np.float64).transpose(1,0,2);H=rec[:,9,:3].astype(np.float64);g=rec[:,10,0].astype(np.float64)
    if mode in [0,10]:return native(C,H,g)
    A=YCC if mode==1 else DOP22 if mode in [2,3,11] else RGB if mode==7 else DOP32
    center=C[4] if mode in [3,5,6,7,8,13] else C.mean(0)
    return rayclip(C,H,center,A,mode not in [6,9],g)
def cpu_resolve(rec,mode):
    v=cpu_clip(rec,mode);h=S.tm(v);q=S.tm(rec[:,4,:3].astype(np.float64))
    l=np.array([.299,.587,.114]);lh=np.maximum(h@l,.0001);lc=np.maximum(q@l,.0001)
    a=rec[:,10,1]*(1-np.abs(lc-lh)/np.maximum(1.001,np.maximum(lc,lh)))**2
    out=S.inv(h+(q-h)*a[:,None])
    return v,out,a
def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()
def write(out,name,a):
    a=np.ascontiguousarray(a);(out/name).write_bytes(a.tobytes())
    return {'file':name,'bytes':a.nbytes,'sha256':digest(a),'shape':list(a.shape),'dtype':str(a.dtype)}
def prepare(out,scenes):
    out.mkdir(parents=True,exist_ok=True);pack=[make_witness()];entries={}
    for name in scenes:
        for phase in [0,7]:
            cur,vel,ref,ids,p=make_scene(name,phase);stem=f'{name}-p{phase}'
            entries[stem]={key:write(out,stem+'-'+key+'.bin',a) for key,a in [('current',cur),('velocity',vel),('reference',ref),('ids',ids)]}
            pack.append(p)
    packet=np.concatenate(pack).astype('<f4')
    m={'witness_count':24576,'packet':write(out,'packets.bin',packet),'modes':MODES,'case_names':CASES+SCENES,'width':S.W,'height':S.H,'frames':S.T,'scene_files':entries,'packet_layout':'12 vec4 f32: 9 neighborhoods, history, gamma/baseAlpha/caseID/frame, reference','frame_layout':'current RGBA16F, velocities RG16F (pixel units previous-current), reference RGBA16F, IDs u8'}
    (out/'manifest.json').write_text(json.dumps(m,indent=2))
    print(json.dumps(m,indent=2))
def check_witness():
    x=make_witness()
    scores={}
    for k,name in enumerate(CASES):
        p=x[k*4096:(k+1)*4096];truth=p[:,11,:3];scores[name]={str(mode):float(np.sqrt(np.mean((cpu_clip(p,mode)-truth)**2))) for mode in MODES if mode!=8}
    return {'shape':list(x.shape),'sha256':digest(x),'scores':scores}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path);ap.add_argument('--scenes',nargs='*',default=SCENES);ap.add_argument('--check',action='store_true');a=ap.parse_args()
    if a.check:print(json.dumps(check_witness(),indent=2))
    else:
        if a.out is None:ap.error('--out required')
        prepare(a.out,a.scenes)

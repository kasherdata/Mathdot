#!/usr/bin/env python3
"""Quality-first ATAA principle: actual primary rays on selected pixels, no synthesized detail."""
import numpy as np
from ray_scene import *
import time,sys,json,io,base64,hashlib
from PIL import Image,ImageDraw
L=np.array([.299,.587,.114],np.float32)
def tm(c):return c/(1+c)
def inv(c):return c/np.maximum(1-c,1e-6)
def display(c):
    c=np.clip(tm(c),0,1)
    return np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)
def halton(i,b):
    r=0.;f=1.
    while i:
        f/=b;r+=f*(i%b);i//=b
    return r-.5
def hood(a):
    p=np.pad(a,((1,1),(1,1))+((0,0),)*(a.ndim-2),mode='edge')
    return np.stack([p[y:y+H,x:x+W] for y in range(3) for x in range(3)])
def catw(f):
    return [-.5*f+f*f-.5*f**3,1-2.5*f*f+1.5*f**3,.5*f+2*f*f-1.5*f**3,-.5*f*f+.5*f**3]
def lookup(hist,xx,yy):
    bx=np.floor(xx).astype(int);by=np.floor(yy).astype(int);wx=catw(xx-bx);wy=catw(yy-by)
    out=np.zeros_like(hist)
    for i in range(4):
        for j in range(4):
            out+=hist[np.clip(by+i-1,0,H-1),np.clip(bx+j-1,0,W-1)]*(wy[i]*wx[j])[...,None]
    return np.maximum(out,0)
def resolve(c,h,vx,vy,pvx,pvy,bad,reactive=False):
    xx=X-.5-vx;yy=Y-.5-vy;ix=np.clip(np.floor(xx+.5).astype(int),0,W-1);iy=np.clip(np.floor(yy+.5).astype(int),0,H-1)
    raw=lookup(h,xx,yy);r=hood(c);m=r.mean(0);dev=r.std(0)
    # Native source variance factor at virtual 1080p, center velocity model.
    speed=np.clip(np.sqrt(vx*vx+vy*vy)/1080/.02,0,1);dev*=((1-speed*speed*(3-2*speed))[...,None])
    diff=raw-m;t=np.minimum(1,np.min(np.divide(dev,abs(diff),out=np.ones_like(diff),where=abs(diff)>1e-8),axis=-1))
    hist=np.maximum(m+diff*t[...,None],1e-8)
    q=tm(c);h=tm(hist);lc=np.maximum(q@L,.0001);lh=np.maximum(h@L,.0001)
    dv=np.sqrt((vx-pvx[iy,ix])**2+(vy-pvy[iy,ix])**2)
    f=np.minimum(1,1/16+np.maximum(0,dv-2.5)*.01)*(1-abs(lc-lh)/np.maximum(1.001,np.maximum(lc,lh)))**2
    if reactive:
        # Strong independent explicit exposed-material/appearance guard; no fabricated IDs.
        f=np.maximum(f,np.minimum(.80,4*np.max(abs(q-tm(raw)),axis=-1)))
        f=np.where(bad,1,f)
    off=(xx<0)|(xx>W-1)|(yy<0)|(yy>H-1);f=np.where(off,1,f)
    return inv(h+(q-h)*f[...,None]),raw
def full8(t):
    out=np.zeros((H,W,3),np.float32)
    ys=[0,4,2,6,1,5,3,7]
    for i,y in enumerate(ys):out+=ray_cast(X+(i+.5)/8-.5,Y+(y+.5)/8-.5,t)
    return out/8
def risk_mask(c,z,n,ids,raw,bad):
    q=tm(c);l=q@L
    ids9=hood(ids);z9=hood(z);n9=hood(n);l9=hood(l)
    edge=(ids9.max(0)!=ids9.min(0)) | ((z9.max(0)-z9.min(0))>.35)
    norm=np.max(np.sum((n9-n)**2,axis=-1),axis=0)>.18
    shade=l9.max(0)-l9.min(0)
    change=np.max(abs(q-tm(raw)),axis=-1)
    high=edge|bad|((change>.10)&(shade>.06))|((shade>.20)&norm)
    medium=(shade>.045)|norm|(change>.045)
    return np.any(hood(high),axis=0),medium
def actual_adaptive(t,base,h,m):
    high=h;mid=m&~high;out=base.copy();count=1+16*high.astype(int)+4*mid.astype(int)
    if np.any(mid):out[mid]=sample_grid(t,2,2,mid)
    if np.any(high):out[high]=sample_grid(t,4,4,high)
    return out,count
def montage(images,labels,scale=1,crop=None):
    if crop is None:crop=(0,0,W,H)
    l,t,r,b=crop;w=(r-l)*scale;h=(b-t)*scale
    img=Image.new('RGB',(w*len(images),h+24),'#151515');d=ImageDraw.Draw(img)
    for i,(a,label) in enumerate(zip(images,labels)):
        rgb=np.clip(display(a[t:b,l:r]),0,1)
        tile=Image.fromarray((rgb*255+.5).astype(np.uint8)).resize((w,h),Image.Resampling.NEAREST)
        img.paste(tile,(i*w,24));d.text((i*w+4,6),label,fill='white')
    return img
def encode(img,quality=90):
    f=io.BytesIO();img.save(f,format='JPEG',quality=quality,subsampling=0,optimize=True)
    b=f.getvalue();return {'base64':base64.b64encode(b).decode(),'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'size':img.size}
def metrics(out,ref,last_error=None,region=None):
    e=tm(out)-tm(ref);sq=np.mean(e**2,axis=-1);k=max(1,sq.size//100)
    r={'rms':float(np.sqrt(sq.mean())),'tail':float(np.sqrt(np.mean(np.partition(sq.ravel(),-k)[-k:])))}
    if last_error is not None:r['temporal']=float(np.sqrt(np.mean((e-last_error)**2)))
    if region is not None and region.any():r['detail_rms']=float(np.sqrt(sq[region].mean()))
    return r,e
def experiment(frames=16,image_frames=(7,11,12,13),ref_grid=8):
    histories={};last_ids=None;pvx=None;pvy=None;prev_s=np.zeros((H,W),bool);prev_a=prev_s.copy();last_error={};temporal_images={}
    keys=['taa1','reactive1','full4','full8','full16','taa16','screen_adaptive','authored_adaptive','reference']
    for t in range(frames):
        start=time.perf_counter();j=(halton(t%16,2),halton(t%16,3))
        c,z,n,ids,vx,vy=ray_cast(X+j[0],Y+j[1],t,True)
        xx=X-.5-vx;yy=Y-.5-vy;ix=np.clip(np.floor(xx+.5).astype(int),0,W-1);iy=np.clip(np.floor(yy+.5).astype(int),0,H-1)
        if pvx is None:pvx=vx;pvy=vy;last_ids=ids
        bad=ids!=last_ids[iy,ix]
        taa1,raw=resolve(c,histories.get('taa1',c),vx,vy,pvx,pvy,bad,False)
        reactive,_=resolve(c,histories.get('reactive1',c),vx,vy,pvx,pvy,bad,True)
        histories.update(taa1=taa1,reactive1=reactive)
        h,m=risk_mask(c,z,n,ids,raw,bad);h|=prev_s[iy,ix];prev_s=h.copy()
        ah,am=authored_guide(t);hh=h|ah|prev_a[iy,ix];prev_a=hh.copy()
        # The hold bit is *one* previous-frame fresh risk, not an unbounded OR chain:
        prev_s=risk_mask(c,z,n,ids,raw,bad)[0];prev_a=prev_s|ah
        screen,sc=actual_adaptive(t,reactive,h,m)
        authored,ac=actual_adaptive(t,reactive,hh,m|am)
        f4=sample_grid(t,2,2);f8=full8(t);f16=sample_grid(t,4,4)
        taa16,_=resolve(f16,histories.get('taa16',f16),vx,vy,pvx,pvy,bad,True);histories['taa16']=taa16
        ref=sample_grid(t,ref_grid,ref_grid)
        outs=dict(zip(keys,[taa1,reactive,f4,f8,f16,taa16,screen,authored,ref]))
        # Actual sparse rays must agree with dense same-grid samples on selected pixels.
        eq=float(max(np.max(abs(screen[h]-f16[h]),initial=0),np.max(abs(authored[hh]-f16[hh]),initial=0),np.max(abs(screen[m&~h]-f4[m&~h]),initial=0),np.max(abs(authored[(m|am)&~hh]-f4[(m|am)&~hh]),initial=0)))
        scores={}
        for k,a in outs.items():
            scores[k],last_error[k]=metrics(a,ref,last_error.get(k),ah|am)
        rec={'frame':t,'scores':scores,'screen_mean_rays':float(sc.mean()),'authored_mean_rays':float(ac.mean()),
             'screen_high_fraction':float(h.mean()),'authored_high_fraction':float(hh.mean()),'authored_medium_fraction':float(((m|am)&~hh).mean()),'sparse_dense_max':eq,'cpu_model_seconds':time.perf_counter()-start}
        print(json.dumps({'record':rec}),flush=True)
        if t in image_frames:
            temporal_images[t]=[a.copy() for a in [taa1,reactive,f4,authored,f16,ref]]
            # Actual rendered close-up and zoom; no source image synthesis.
            img=montage([taa1,reactive,f4,screen,authored,f16,ref],['Native TAA 1','Reactive 1','Full 4 rays','Screen adaptive','Authored adaptive','Full 16 rays','Reference 64'])
            print(json.dumps({'image':f'frame-{t:02}-comparison.jpg',**encode(img)}),flush=True)
            crop=montage([taa1,reactive,f4,authored,f16,ref],['TAA1','Reactive1','4 rays','Adaptive','16 rays','Ref64'],3,(62,38,122,91))
            print(json.dumps({'image':f'frame-{t:02}-detail.jpg',**encode(crop)}),flush=True)
        last_ids=ids;pvx=vx;pvy=vy
    if temporal_images:
        # Temporal strip of same ROI from selected consecutive frames, with method rows.
        labels=['TAA1','Reactive1','4 rays','Adaptive','16 rays','Ref64'];times=sorted(temporal_images)
        crop=(62,38,122,91);l,t0,r,b=crop;w=(r-l)*2;h=(b-t0)*2
        sheet=Image.new('RGB',(w*len(times)+80,h*len(labels)+24),'#151515');d=ImageDraw.Draw(sheet)
        for j,i in enumerate(times):d.text((80+j*w+4,5),f'frame {i}',fill='white')
        for i,k in enumerate(labels):
            d.text((4,24+i*h+5),k,fill='white')
            for j,t in enumerate(times):
                a=temporal_images[t][i][t0:b,l:r];tile=Image.fromarray((np.clip(display(a),0,1)*255+.5).astype('u1')).resize((w,h),Image.Resampling.NEAREST)
                sheet.paste(tile,(80+j*w,24+i*h))
        print(json.dumps({'image':'temporal-strip.jpg',**encode(sheet)}),flush=True)
if __name__=='__main__':
    experiment(int(sys.argv[1]) if len(sys.argv)>1 else 16)

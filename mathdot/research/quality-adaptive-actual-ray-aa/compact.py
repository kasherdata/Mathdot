#!/usr/bin/env python3
"""Compact user-facing 2x2 actual render comparison, same scene/resolver as experiment.py."""
from experiment import *
def render_compact(tfinal=11):
    ht=None;hr=None;prev_ids=None;pvx=None;pvy=None;prev_h=np.zeros((H,W),bool);prev_a=prev_h.copy()
    for t in range(tfinal+1):
        j=(halton(t%16,2),halton(t%16,3));c,z,n,ids,vx,vy=ray_cast(X+j[0],Y+j[1],t,True)
        xx=X-.5-vx;yy=Y-.5-vy;ix=np.clip(np.floor(xx+.5).astype(int),0,W-1);iy=np.clip(np.floor(yy+.5).astype(int),0,H-1)
        if pvx is None:pvx=vx;pvy=vy;prev_ids=ids;ht=c;hr=c
        bad=ids!=prev_ids[iy,ix];ht,raw=resolve(c,ht,vx,vy,pvx,pvy,bad,False);hr,_=resolve(c,hr,vx,vy,pvx,pvy,bad,True)
        h,m=risk_mask(c,z,n,ids,raw,bad);ah,am=authored_guide(t)
        high=h|prev_h[iy,ix]|ah|prev_a[iy,ix];prev_h=h;prev_a=h|ah
        prev_ids=ids;pvx=vx;pvy=vy
    f4=sample_grid(tfinal,2,2);ad,count=actual_adaptive(tfinal,hr,high,m|am);ref=sample_grid(tfinal,8,8)
    # Full medallion crop, 3x nearest pixel enlargement (no sharpening or AI re-generation).
    l,top,r,b=32,10,159,123;scale=3;w=(r-l)*scale;h=(b-top)*scale
    sheet=Image.new('RGB',(2*w+24,2*(h+36)+24),'#14171c');d=ImageDraw.Draw(sheet)
    labels=['Native-shaped TAA: 1 ray / pixel','Uniform: 4 rays / pixel',f'Adaptive: {count.mean():.2f} rays / pixel (scene average)','Reference: 64 rays / pixel']
    for i,(label,a) in enumerate(zip(labels,[ht,f4,ad,ref])):
        x=8+(i%2)*(w+8);y=8+(i//2)*(h+36)
        d.text((x+5,y+5),label,fill='#f5f5f5')
        tile=Image.fromarray((np.clip(display(a[top:b,l:r]),0,1)*255+.5).astype('u1')).resize((w,h),Image.Resampling.NEAREST)
        sheet.paste(tile,(x,y+27))
    print(json.dumps({'image':f'compact-frame-{tfinal:02}.jpg','frame':tfinal,'rays':float(count.mean()),**encode(sheet,93)}),flush=True)
if __name__=='__main__':render_compact()

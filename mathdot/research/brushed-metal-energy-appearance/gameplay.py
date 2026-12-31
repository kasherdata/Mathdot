# Actual CPU virtual sphere rendered data viewed at ordinary gameplay scale.
from pathlib import Path
import numpy as np,json
from PIL import Image,ImageDraw,ImageFont
import sys
p=Path(sys.argv[1]);W,H=256,192
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
title=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
def raw(k,l,j):return np.fromfile(p/f'metal-{k}-{l}-{j}.bin').reshape(H,W,3)
def resize(a,w,h):
    return np.stack([np.asarray(Image.fromarray(a[:,:,k].astype(np.float32),mode='F').resize((w,h),Image.Resampling.BOX),dtype=float) for k in range(3)],axis=-1)
def img(a):
    z=1-np.exp(-1.05*np.maximum(a,0));z=np.where(z<=.0031308,12.92*z,1.055*z**(1/2.4)-.055)
    return np.uint8(np.clip(z,0,1)*255+.5)
rows=[];sheet=Image.new('RGB',(740,448),(22,25,31));dr=ImageDraw.Draw(sheet)
dr.text((10,8),'Gameplay-scale brushed metal — matched lighting/exposure',font=title,fill='white')
dr.text((10,32),'Live-size CPU model swatches: about 45 px diameter; no enlargement.',font=font,fill=(195,204,214))
for j,l in enumerate(['Native-style','Full anis gain','Two-axis gain','Kulla-Conty','Path reference']):
    dr.text((208+j*100,55),l,font=font,fill='white')
for k in range(3):
    for l in range(2):
        r=2*k+l;y=80+r*60
        dr.text((9,y+6),f'rough {(.8 if k==2 else .72):.2f} / anis {(0 if k==0 else .8):.1f}',font=font,fill='white')
        dr.text((9,y+23),f'Environment {l+1}',font=font,fill=(190,199,209))
        for j,m in enumerate([1,2,5,3,4]):sheet.paste(Image.fromarray(img(resize(raw(k,l,m),64,48))),(220+j*100,y))
        for w,h in [(32,24),(64,48),(128,96),(256,192)]:
            ref=img(resize(raw(k,l,4),w,h)).astype(int);base=np.mean(ref,axis=-1)
            mask=np.any(ref!=img(np.full((h,w,3),.025)),axis=-1)
            a=[]
            for m in [1,2,3,5]:
                q=img(resize(raw(k,l,m),w,h)).astype(int);e=abs(q-ref);v=e[mask];a.append(dict(mean_abs=float(v.mean()),RMS=float(np.sqrt((v.astype(float)**2).mean())),p95=float(np.quantile(v,.95)),max=int(v.max()),pixel_gt5_fraction=float(np.any(v>5,axis=1).mean())))
            rows.append(dict(mat=k,light=l,width=w,object_pixels=int(mask.sum()),native=a[0],anis_gain=a[1],Kulla=a[2],two_axis=a[3]))
sheet.save(p/'gameplay-metal.png')
print(json.dumps(rows,indent=2))

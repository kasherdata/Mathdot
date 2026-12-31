"""Reweight prior identical directional single-scatter CPU scene by reconstructed stock DFG.
No native GPU images: before native A/B, check whether source-shaped change still helps.
"""
import numpy as np,json,sys
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
p=Path(sys.argv[1]);t=np.array(json.load(open('table.json'))['rows']);W,H=256,192
X,Y=np.meshgrid((2*(np.arange(W)+.5)/W-1)*1.32,1-2*(np.arange(H)+.5)/H)
mask=X*X+Y*Y<.94*.94;X=X/.94;Y=Y/.94;Z=np.sqrt(np.maximum(0,1-X*X-Y*Y))
N=np.stack([X,Y,Z],-1);T=np.cross(np.array([0,1.,0]),N);T/=np.maximum(np.linalg.norm(T,axis=-1,keepdims=True),1e-15);B=np.cross(N,T)
q=T[:,:,2]**2;b=B[:,:,2]**2;ax=np.divide(q,q+b,out=np.full_like(q,.5),where=q+b>1e-6)
f=np.clip((Z-.2)/.1,0,1);f=f*f*(3-2*f)
F0=np.array([.94,.66,.27])
def lookup(r,n):
    x=np.clip(n*128-.5,0,127);i=np.floor(x).astype(int);a=x-i
    return r[i]*(1-a[...,None])+r[np.minimum(i+1,127)]*a[...,None]
def resize(a):
    return np.stack([np.asarray(Image.fromarray(a[:,:,k].astype(np.float32),mode='F').resize((64,48),Image.Resampling.BOX),dtype=float) for k in range(3)],-1)
def display(a):
    z=1-np.exp(-1.05*np.maximum(a,0));z=np.where(z<=.0031308,12.92*z,1.055*z**(1/2.4)-.055)
    return np.uint8(np.clip(z,0,1)*255+.5)
def rms(a,b,m):
    return float(np.sqrt(np.sum((a[m]-b[m])**2)/np.sum(b[m]**2)))
rows=[];sheet=Image.new('RGB',(720,448),(22,25,31));dr=ImageDraw.Draw(sheet)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13);title=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
dr.text((10,8),'Gameplay size: reconstructed stock DFG versus two-axis gain',font=title,fill='white')
dr.text((10,32),'CPU model, same directional single-order reference; ~45px sphere, no zoom',font=font,fill=(191,200,209))
for j,l in enumerate(['Stock B','Relative axis','Absolute axis','Full path ref']):
    dr.text((220+j*110,55),l,font=font,fill='white')
for k in range(3):
    e=lookup(t[k],Z);native=e[:,:,0];axis=e[:,:,3]*(1-ax)+e[:,:,2]*ax
    relative=native*(1-f+f*axis/np.maximum(e[:,:,1],.0001)) if k else native
    absolute=native*(1-f)+axis*f if k else native
    for l in range(2):
        S=np.fromfile(p/f'metal-{k}-{l}-0.bin').reshape(H,W,3)
        truth=np.fromfile(p/f'metal-{k}-{l}-4.bin').reshape(H,W,3)
        img=[np.where(mask[...,None],S*(1+F0*(1/np.maximum(a[...,None],.0001)-1)),S) for a in [native,relative,absolute]]
        disp=display(resize(truth)).astype(int);inter=np.any(disp!=display(np.full((48,64,3),.025)),axis=2)
        val=[]
        for a in img:
            delta=display(resize(a)).astype(int)-disp;val.append(dict(HDR_RMS=rms(a,truth,mask),display_RMS=float(np.sqrt(np.mean(delta[inter]**2))),display_max=int(np.max(abs(delta[inter])))))
        rows.append(dict(mat=k,light=l,stock=val[0],relative=val[1],absolute=val[2]))
        y=80+(k*2+l)*60;dr.text((9,y+10),f'material {k}, source {l+1}',font=font,fill='white')
        for j,a in enumerate(img+[truth]):sheet.paste(Image.fromarray(display(resize(a))),(220+j*110,y))
sheet.save('stock-gameplay.png');print(json.dumps(rows,indent=2))

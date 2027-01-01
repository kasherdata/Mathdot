"""Actual captured Godot worker density, independent CPU Beer attenuation, no Godot renderer.
Box props from demo and cylinder proxy for actor; flat colors, no shadows or scatter lighting.
"""
import json,sys,math
import numpy as np
from PIL import Image,ImageDraw
from pathlib import Path
with open(sys.argv[1]) as f:
 info=json.loads(next(f));frames=[json.loads(s) for s in f]
n=info['n'];span=info['span'];mask=np.asarray(info['mask']).reshape(n,n)>0;floor=np.asarray(info['floor']).reshape(n,n);target=np.asarray(info['target']).reshape(n,n)
outdir=Path(__file__).parent

def norm(v):return v/np.linalg.norm(v)
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def sample(a,u,v):
 x=np.clip(u*n-.5,0,n-1);z=np.clip(v*n-.5,0,n-1);i=np.floor(x).astype(int);j=np.floor(z).astype(int);i1=np.minimum(i+1,n-1);j1=np.minimum(j+1,n-1);x-=i;z-=j
 return (a[j,i]*(1-x)+a[j,i1]*x)*(1-z)+(a[j1,i]*(1-x)+a[j1,i1]*x)*z

def scene(close,frame,ordinary=False):
 W,H=512,288;focus=np.array([0.,1.,0.]);cam=focus+np.array([0.,2.8,4.5] if close else [0.,8.4,11.2]);f=norm(focus-cam);r=norm(np.cross(f,[0.,1.,0.]));up=np.cross(r,f);yy,xx=np.mgrid[:H,:W];foc=H/2/math.tan(math.radians(20));dr=f[None,None,:]+(xx-W/2)[...,None]/foc*r-(yy-H/2)[...,None]/foc*up;dr/=np.linalg.norm(dr,axis=2)[...,None]
 q=np.asarray(frame['density']).reshape(n,n);t=frame['step']*.1;dist=np.full((H,W),30.);surface=np.full((H,W,3),(.39,.47,.49));boxes=[]
 def box(p,s,c):boxes.append((np.asarray(p)-np.asarray(s)/2,np.asarray(p)+np.asarray(s)/2,np.asarray(c)))
 box((-4.825,.65,0),(.35,1.3,6),(.36,.34,.29));box((5,.75,-5),(4,1.5,.25),(.48,.42,.32));box((5,.75,-1),(4,1.5,.25),(.48,.42,.32));box((3,.75,-3),(.25,1.5,4),(.48,.42,.32));box((7,.75,-3),(.25,1.5,4),(.48,.42,.32));box((5,1.65,-3),(4.4,.3,4.4),(.30,.20,.15));
 for z in [-7,4,8]:
  for x in [-9,-3,2,9]:box((x,1.8,z),(.35,3.6,.35),(.22,.19,.12))
 ax,ay,az=frame['actor'];box((ax,ay,az),(.46,1.7,.46),(.38,.21,.14)) # diagnostic actor proxy
 for lo,hi,c in boxes:
  inv=1/np.where(abs(dr)<1e-9,1e-9,dr);aa=(lo-cam)*inv;bb=(hi-cam)*inv;tn=np.minimum(aa,bb).max(2);tf=np.maximum(aa,bb).min(2);hit=(tf>=tn)&(tn>=0)&(tn<dist);dist[hit]=tn[hit];surface[hit]=c
 # actual analytic demo terrain. Find first sample below matching ground.
 for d in np.arange(.18,30,.18):
  p=cam+dr*d;x,y,z=np.moveaxis(p,2,0);height=.1+.5*(1-np.exp(-z*z/18))+.05*np.sin(x*.45);hit=(d<dist)&(y<=height)&(abs(x)<=12)&(abs(z)<=12);
  if hit.any():
   rr=dr[hit];lo=np.full(len(rr),max(0.,d-.18));hi=np.full(len(rr),d)
   for _ in range(7):
    md=(lo+hi)/2;pt=cam+rr*md[:,None];gx,gy,gz=pt.T;gh=.1+.5*(1-np.exp(-gz*gz/18))+.05*np.sin(gx*.45);below=gy<=gh;hi=np.where(below,md,hi);lo=np.where(below,lo,md)
   dist[hit]=(lo+hi)/2;surface[hit]=(.17,.25,.16)
 remaining=np.ones((H,W));rgb=np.zeros((H,W,3));color=np.array([.78,.83,.82]);
 for d in np.arange(.09,30,.18):
  active=(d-.09<dist)&(remaining>.005)
  if not active.any():break
  p=cam+dr*d;x,y,z=np.moveaxis(p,2,0);u=x/span+.5;v=z/span+.5;inside=active&(u>=0)&(u<=1)&(v>=0)&(v<=1)&(y>=0)&(y<=2.2)
  if not inside.any():continue
  ix=np.minimum(n-1,np.maximum(0,(u*n).astype(int)));iz=np.minimum(n-1,np.maximum(0,(v*n).astype(int)));inside&=~mask[iz,ix]
  density=sample(target if ordinary else q,u,v);fy=sample(floor,u,v);dy=y-fy;vertical=smooth(-.03,.04,dy)*np.exp(-np.maximum(0,dy)/info["depth_scale"]);rim=smooth(0,.09,np.minimum(np.minimum(u,1-u),np.minimum(v,1-v)));top=1-smooth(.75,1,y/2.2);noise=.78+.13*np.sin(x*.87+z*.36+t*.31)+.09*np.sin(z*1.31-x*.29-t*.43);ext=np.where(inside,density*vertical*rim*top*noise*info["optical_scale"],0.);a=1-np.exp(-ext*np.clip(dist-d+.09,0,.18));rgb+=remaining[...,None]*a[...,None]*color;remaining*=1-a
 rgb+=remaining[...,None]*surface;im=Image.fromarray(np.uint8(np.clip(rgb*255,0,255)));draw=ImageDraw.Draw(im);draw.rectangle((0,0,W,25),fill=(15,22,26));draw.text((6,6),f'{"fixed density control" if ordinary else "actual worker density"} | {"5.3m" if close else "14m"} | step {frame["step"]} | CPU optical proxy',fill='white');return im
for close in (False,True):
 a=scene(close,frames[20],True);b=scene(close,frames[20]);c=scene(close,frames[64]);image=Image.new('RGB',(a.width,a.height*3));image.paste(a,(0,0));image.paste(b,(0,a.height));image.paste(c,(0,a.height*2));image.save(outdir/('close.jpg' if close else 'game.jpg'),quality=90)
# Exact density field visualization, same color scale.
view=Image.new('RGB',(3*384,410));d=ImageDraw.Draw(view)
for i,k in enumerate([0,20,64]):
 q=np.asarray(frames[k]['density']).reshape(n,n);gray=np.uint8(np.clip(q/1.4,0,1)*255);color=np.stack([gray,gray,gray],2);color[mask]=[65,35,30];im=Image.fromarray(color).resize((384,384),Image.Resampling.NEAREST);view.paste(im,(384*i,26));d.text((384*i+5,5),f'Step {k}: actual q; brown=blocked',fill='white');x,_,z=frames[k]['actor'];px=384*i+(x/span+.5)*384;py=26+(z/span+.5)*384;d.ellipse((px-5,py-5,px+5,py+5),outline='red',width=2)
view.save(outdir/'density.jpg',quality=92)
print('65 actual density snapshots; selected steps 0,20,64')

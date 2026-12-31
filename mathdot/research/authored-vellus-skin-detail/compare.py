"""Matched display-space comparisons of actual Blender Cycles renders.
PNG is AgX tone mapped, so these are display-linear error metrics, not scene radiance."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,sys,io,base64
def rgba(p):return np.asarray(Image.open(p).convert('RGBA'),float)/255
def linear(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
BG=np.array([.085,.095,.115])
def comp(a):
 # Blender PNG straight alpha, identical fixed background in display-linear; encode for visual.
 rgb=linear(a[...,:3]);return rgb*a[...,3:]+linear(BG)*(1-a[...,3:])
def encode(x):return np.uint8(np.clip(np.where(x<=.0031308,12.92*x,1.055*np.maximum(x,0)**(1/2.4)-.055),0,1)*255+.5)
def norm(A,B):return np.linalg.norm(A-B)/max(np.linalg.norm(B),1e-30)
def fit(p,lights):
 names=['sheen_0.15','sheen_0.3','sheen_0.6'];errs={}
 for n in names:
  err=den=0.
  for kind in lights:
   A=rgba(p/(kind+'_'+n+'.png'));R=rgba(p/(kind+'_curved.png'));base=rgba(p/(kind+'_skin.png'))
   m=base[...,3]>.98;y,x=np.mgrid[:m.shape[0],:m.shape[1]];m&=(x+y)%2==0
   q=comp(A)[m];r=comp(R)[m];err+=np.sum((q-r)**2);den+=np.sum(r*r)
  errs[n]=np.sqrt(err/max(den,1e-30))
 best=min(errs,key=errs.get);print('FIT sheen joint interior checker',errs,'pick',best)
 return best
def analyse(p):
 lights=[k for k in ['rim','front'] if (p/(k+'_curved.png')).exists()]
 if not lights:raise ValueError('missing complete image set')
 best=fit(p,lights);modes=['smooth','skin',best,'straight','curved']
 for kind in lights:
  R=rgba(p/(kind+'_curved.png'));base=rgba(p/(kind+'_skin.png'));rr=comp(R);y,x=np.mgrid[:R.shape[0],:R.shape[1]]
  interior=(base[...,3]>.98)&((x+y)%2==1)
  outside=base[...,3]<.001;halo=outside&(R[...,3]>.005)
  print('HALO',kind,'count',np.sum(halo),'sum_alpha',np.sum(R[...,3][outside]),'mean display-linear contribution',np.mean(abs(rr[outside]-linear(BG))))
  for mode in modes:
   A=rgba(p/(kind+'_'+mode+'.png'));q=comp(A)
   print('COMPARE',kind,mode,'all',norm(q,rr),'interior holdout',norm(q[interior],rr[interior]),'halo residual',norm(q[halo]-linear(BG),rr[halo]-linear(BG)) if np.any(halo) else None,
    'outside alpha sum',np.sum(A[...,3][outside]),'extra abs mean',np.mean(abs(q-rr)))
 if (p/'rim_curved_repeat.png').exists():
  R=comp(rgba(p/'rim_curved.png'));P=comp(rgba(p/'rim_curved_repeat.png'));print('REPEAT SEED noise floor display-linear relative',norm(P,R))
 # motion compare if actual 5 frames present
 for n in ['skin','sheen_0.3','straight']:
  names=[k for k in range(5) if (p/('motion_%d_curved.png'%k)).exists() and (p/('motion_%d_'%k+n+'.png')).exists()]
  if len(names)>1:
   R=np.array([comp(rgba(p/('motion_%d_curved.png'%k))) for k in names])
   A=np.array([comp(rgba(p/('motion_%d_'%k+n+'.png'))) for k in names])
   print('MOTION',n,'n',len(names),'sequence rms',norm(A,R),'adjacent difference rms',norm(np.diff(A,axis=0),np.diff(R,axis=0)))
 # Matched full panels and fixed right silhouette crop. No retouch, same background/exposure.
 ref=rgba(p/(lights[0]+'_curved.png'));H,W=ref.shape[:2]
 for kind in lights:
  out=Image.new('RGB',(5*W,H+25),(25,25,29));d=ImageDraw.Draw(out)
  for j,mode in enumerate(modes):
   d.text((j*W+8,5),mode,fill='white');A=comp(rgba(p/(kind+'_'+mode+'.png')))
   out.paste(Image.fromarray(encode(A)),(j*W,25))
  out.save(p/(kind+'_comparison.jpg'),quality=95,subsampling=0)
  # crop central region of actual right silhouette; determine base skin boundary once per row, shared all modes.
  base=rgba(p/(kind+'_skin.png'));row=H//2;xs=np.where(base[row,:,3]>.9)[0];edge=int(xs.max()) if len(xs) else int(W*.7)
  width=W//3;x0=max(0,min(W-width,edge-width//2));y0=H//3;height=H//3
  out=Image.new('RGB',(5*width*2,height*2+25),(25,25,29));d=ImageDraw.Draw(out)
  for j,mode in enumerate(modes):
   d.text((j*width*2+8,5),mode,fill='white');A=comp(rgba(p/(kind+'_'+mode+'.png')))[y0:y0+height,x0:x0+width]
   out.paste(Image.fromarray(encode(A)).resize((width*2,height*2),Image.Resampling.NEAREST),(j*width*2,25))
  out.save(p/(kind+'_edge.jpg'),quality=95,subsampling=0)
if __name__=='__main__':analyse(Path(sys.argv[1]))

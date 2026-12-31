"""Bake a strong conventional alpha/color/height card from the same authored fibers."""
from PIL import Image,ImageDraw
import numpy as np,math,sys
from pathlib import Path
from geometry import *
p=Path(sys.argv[1]);p.mkdir(exist_ok=True)
W,H=1536,3072
C=Image.new('RGB',(W,H),(0,0,0));A=Image.new('L',(W,H));B=Image.new('L',(W,H))
cd,ad,bd=ImageDraw.Draw(C),ImageDraw.Draw(A),ImageDraw.Draw(B)
def pix(q):
 return ((q[0]+XMAX)/(2*XMAX)*W,(Y1-q[1])/(Y1-Y0)*H)
def srgb(x):return round(255*(12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055))
q,b,u=make();items=u+b
for pts,rr,co,kind in items:
 color=tuple(srgb(x) for x in palette[co]) 
 for i in range(len(pts)-1):
  a,c=pix(pts[i]),pix(pts[i+1]);r=(rr[i]+rr[i+1])*.5;wid=max(1,int(round(2*r*W/(2*XMAX))))
  cd.line([a,c],fill=color,width=wid);ad.line([a,c],fill=255,width=wid)
  # positive bevel-height approximation to explicit projected strand, not an exact BTF.
  h=int(np.clip(r/.00012*220,1,255));bd.line([a,c],fill=max(1,int(h*.4)),width=wid)
  bd.line([a,c],fill=h,width=max(1,wid//2))
# Retain RGB around mask only; transparent RGB ignored in compositing.
C.save(p/'color.png');A.save(p/'alpha.png');B.save(p/'height.png')
print('BAKE',len(items),'fibers',W,H,'coverage',np.mean(np.asarray(A)>0))

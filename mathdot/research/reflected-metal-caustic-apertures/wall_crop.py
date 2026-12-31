# Lossless orthographic receiver crop, same wall material/illumination as perspective scene.
import numpy as np,sys
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
args=sys.argv[:];sys.argv[1]=str(Path(args[1]).parent)
from witness import configure,sample_map,F,AW,AH,STEP,XMIN,YMIN
import witness as w
sys.argv=args
frame=int(sys.argv[2]);configure(frame)
A=np.load(sys.argv[1])
X,Y=np.meshgrid(np.linspace(-2.30,-.08,256),np.linspace(2.15,.55,176))
base=np.broadcast_to([.48,.38,.28],X.shape+(3,)).copy()
joint=(np.minimum(np.mod((X+3.2)*1.4,1),1-np.mod((X+3.2)*1.4,1))<.016)|(np.mod(Y*2.2,1)<.018)
base[joint]*=.55
amb=(.23 if frame==0 else .12)+.10*np.maximum(0,1-((X+.5)**2+(Y-1.5)**2)/12)
keys=["direct","card","photon6","aperture64","reference","blocked"]
labels=["DIRECT ONLY","FITTED STATIC LIGHT CARD","COARSE PHOTON SPLAT","EXACT SOURCE APERTURES 64","DENSE PHOTON REFERENCE","ACTUAL SHADOW-BLOCKER CONTROL"]
im=Image.new("RGB",(768,400),(22,22,26));draw=ImageDraw.Draw(im)
for i,(k,label) in enumerate(zip(keys,labels)):
    q=np.zeros_like(X) if k=="direct" else sample_map(A[k],X.ravel(),Y.ravel()).reshape(X.shape)
    rgb=base*(amb[...,None]+w.LAMP/np.pi*q[...,None]*F)
    z=rgb/(1+rgb);z=np.where(z<=.0031308,12.92*z,1.055*z**(1/2.4)-.055)
    p=np.uint8(np.clip(np.rint(z*255),0,255))
    x,y=i%3*256,i//3*200;draw.text((x+4,y+6),label,fill=(240,240,240),font=ImageFont.load_default());im.paste(Image.fromarray(p),(x,y+24))
im.save(sys.argv[3],compress_level=9)

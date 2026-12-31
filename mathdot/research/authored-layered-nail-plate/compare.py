from PIL import Image,ImageDraw
import numpy as np,sys
from pathlib import Path
p=Path(sys.argv[1]);r=320
modes=['opaque','coat','thin_layer','layered'];views=['front','grazing','edge'];labels=['Opaque PBR','Paint + thin coat','Curved dielectric + absorption','Curved dielectric + volume scatter']
im=Image.new('RGB',(4*r,3*(r+25)),(25,24,26));d=ImageDraw.Draw(im)
for j,v in enumerate(views):
 arr=[]
 for i,n in enumerate(modes):
  q=Image.open(p/(v+'_'+n+'.png')).convert('RGBA');im.paste(q,(i*r,j*(r+25)+25),q);d.text((i*r+5,j*(r+25)+5),v+' | '+labels[i],fill='white');arr.append(np.asarray(q,dtype=float)/255)
 mask=np.minimum.reduce([q[:,:,3] for q in arr])>.99
 for k in [0,1,2]:
  e=(arr[k][:,:,:3]-arr[3][:,:,:3])[mask];print('DISPLAY',v,modes[k],'vs volume','RMS',np.sqrt(np.mean(e*e)),'MAE',np.mean(abs(e)))
im.save(p/'presentation.jpg',quality=85)
A=[np.asarray(Image.open(p/('front_'+n+'.png')).convert('RGBA'),float)/255 for n in modes+['thin_layer_repeat']]
roi=(115,80,205,208);x,y,x1,y1=roi
for i in [0,1,3,4]:
 e=A[i][y:y1,x:x1,:3]-A[2][y:y1,x:x1,:3];print('FRONT ROI vs thin',modes[i] if i<4 else 'repeat','RMS',np.sqrt(np.mean(e*e)),'MAE',np.mean(abs(e)))

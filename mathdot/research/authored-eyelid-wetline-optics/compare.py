from PIL import Image,ImageDraw
import numpy as np,sys
from pathlib import Path
p=Path(sys.argv[1]);r=320
modes=['dry','painted','meniscus'];views=['front','oblique','grazing'];labels=['Matte margin','Painted glossy wetline','Refractive wet bridge']
im=Image.new('RGB',(r*3,(r+24)*3),(26,23,23));d=ImageDraw.Draw(im)
for j,v in enumerate(views):
 a=[]
 for i,n in enumerate(modes):
  q=Image.open(p/(v+'_'+n+'.png')).convert('RGBA');im.paste(q,(r*i,(r+24)*j+24),q);d.text((r*i+6,(r+24)*j+6),v+' | '+labels[i],fill='white')
  a.append(np.asarray(q,dtype=float)/255)
 mask=np.minimum.reduce([q[:,:,3] for q in a])>.99
 for i in [0,1]:
  e=(a[i][:,:,:3]-a[2][:,:,:3])[mask];print('DISPLAY',v,modes[i],'vs geom','rms',np.sqrt(np.mean(e*e)),'MAE',np.mean(abs(e)))
im.save(p/'presentation.jpg',quality=85)
# Front lower-lid region; actual 320px source, crop magnification cosmetic not higher resolution.
crop=(36,173,284,224);im2=Image.new('RGB',(3*496,126),(26,23,23));d=ImageDraw.Draw(im2)
for i,n in enumerate(modes):
 q=Image.open(p/('front_'+n+'.png')).convert('RGBA');q=q.crop(crop).resize((496,102),Image.Resampling.NEAREST);im2.paste(q,(496*i,24),q);d.text((496*i+6,6),labels[i]+' | 2x source-pixel crop',fill='white')
im2.save(p/'crop.jpg',quality=87)
A=[np.asarray(Image.open(p/('front_'+n+'.png')).convert('RGBA'),float)/255 for n in modes+['meniscus_repeat']]
x,y,x1,y1=crop
for i in [0,1,3]:
 e=A[i][y:y1,x:x1,:3]-A[2][y:y1,x:x1,:3];print('LOWER ROI',i,'vs geom','RMS',np.sqrt(np.mean(e*e)),'MAE',np.mean(abs(e)))

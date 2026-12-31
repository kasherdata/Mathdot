from PIL import Image,ImageDraw
import numpy as np,sys
from pathlib import Path
p=Path(sys.argv[1]);r=384;views=['front','grazing','macro','macro_rim'];modes=['paint','hybrid','full'];names=['Baked seam color/height','Actual welt + baked thread','Actual welt + thread']
im=Image.new('RGB',(r*3,(r+26)*len(views)),(28,25,24));d=ImageDraw.Draw(im)
for j,v in enumerate(views):
 a=[]
 for i,n in enumerate(modes):
  q=Image.open(p/(v+'_'+n+'.png')).convert('RGBA');im.paste(q,(i*r,j*(r+26)+26),q);d.text((i*r+7,j*(r+26)+7),v+' | '+names[i],fill='white');a.append(np.asarray(q,dtype=float)/255)
 mask=np.minimum.reduce([q[:,:,3] for q in a])>.99
 for k in [0,1]:
  e=(a[k][:,:,:3]-a[2][:,:,:3])[mask];print('DISPLAY',v,modes[k],'vs actual','rms',np.sqrt(np.mean(e*e)),'MAE',np.mean(abs(e)),'fraction maxchannel>.1',np.mean(np.max(abs(e),axis=1)>.1))
im.save(p/'presentation.jpg',quality=84)
# Actual smaller camera-orbit sample strip (not continuous temporal metric).
if (p/'move0_paint.png').exists():
 r=256;im=Image.new('RGB',(5*r,2*(r+24)),(28,25,24));d=ImageDraw.Draw(im)
 for i in range(5):
  vals=[]
  for j,n in enumerate(['paint','full']):
   q=Image.open(p/(f'move{i}_{n}.png')).convert('RGBA');im.paste(q,(i*r,j*(r+24)+24),q);d.text((i*r+6,j*(r+24)+6),str(8+14*i)+' deg | '+n,fill='white');vals.append(np.asarray(q,dtype=float)/255)
  mask=np.minimum(vals[0][:,:,3],vals[1][:,:,3])>.99;e=(vals[0][:,:,:3]-vals[1][:,:,:3])[mask];print('ORBIT matched frame',i,'RMS',np.sqrt(np.mean(e*e)))
 im.save(p/'motion.jpg',quality=77)

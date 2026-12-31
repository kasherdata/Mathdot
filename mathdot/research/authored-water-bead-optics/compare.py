from PIL import Image,ImageDraw
import numpy as np
from pathlib import Path
import sys
p=Path(sys.argv[1]);modes=['dry','film','bump_beads','geometry','geometry_low'];views=['front','oblique','grazing'];res=384
im=Image.new('RGB',(4*res,3*(res+26)),(17,26,21));d=ImageDraw.Draw(im)
for j,v in enumerate(views):
 for i,m in enumerate(modes[:4]):
  q=Image.open(p/(v+'_'+m+'.png')).convert('RGBA');im.paste(q,(res*i,(res+26)*j+26),q);d.text((res*i+8,(res+26)*j+6),v+' | '+['Dry wax','Continuous water film','Cap height + coat','Actual water geometry'][i],fill='white')
im.save(p/'presentation.jpg',quality=84)
im2=Image.new('RGB',(res*2,3*(res+26)),(17,26,21));d=ImageDraw.Draw(im2)
for j,v in enumerate(views):
 A=None
 for i,m in enumerate(modes[3:]):
  q=Image.open(p/(v+'_'+m+'.png')).convert('RGBA');im2.paste(q,(res*i,(res+26)*j+26),q);d.text((res*i+8,(res+26)*j+6),v+' | '+['48x16 caps','24x8 caps'][i],fill='white')
  a=np.asarray(q,dtype=float)/255
  if A is None:A=a
  else:
   mask=(A[:,:,3]>.99)&(a[:,:,3]>.99);delta=(a[:,:,:3]-A[:,:,:3])[mask]
   print('LOD DISPLAY RGB',v,'rmse',np.sqrt(np.mean(delta**2)),'mae',np.mean(abs(delta)),'pixels delta>.1',np.mean(np.max(abs(delta),axis=1)>.1))
im2.save(p/'lod.jpg',quality=84)

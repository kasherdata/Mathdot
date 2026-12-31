from PIL import Image,ImageDraw
import numpy as np
from pathlib import Path
import sys
p=Path(sys.argv[1]);r=384;views=['front','oblique','rim']+(['macro','macro_rim'] if (p/'macro_card.png').exists() else []);modes=['card','barbs','hierarchical']
im=Image.new('RGB',(3*r,len(views)*(r+26)),(24,24,29));d=ImageDraw.Draw(im)
for j,v in enumerate(views):
 arr=[]
 for i,n in enumerate(modes):
  q=Image.open(p/(v+'_'+n+'.png')).convert('RGBA');im.paste(q,(r*i,(r+26)*j+26),q);d.text((r*i+8,(r+26)*j+6),v+' | '+['Baked color/alpha/bump card','Explicit barbs','Barbs + fine barbules'][i],fill='white')
  arr.append(np.asarray(q,dtype=float)/255)
 bg=np.array([24,24,29])/255
 for k in [0,1]:
  a,b=arr[k],arr[2];A=a[:,:,3];B=b[:,:,3]
  # Transparency and display-space differences; reference is authored explicit geometry, not measured real feather.
  aa=a[:,:,:3]*A[:,:,None]+bg*(1-A[:,:,None]);bb=b[:,:,:3]*B[:,:,None]+bg*(1-B[:,:,None]);mask=(np.maximum(A,B)>.05)
  print('DISPLAY',v,modes[k],'mask MAE',np.mean(abs(A[mask]-B[mask])),'coverage',np.sum(A)/np.sum(B),'comp RMS',np.sqrt(np.mean((aa[mask]-bb[mask])**2)))
im.save(p/'presentation.jpg',quality=85)
if len(views)==3:sys.exit(0)
# Separate actual macro sheet for user if detail comparison needs higher practical display magnification.
im2=Image.new('RGB',(3*r,2*(r+26)),(24,24,29));d=ImageDraw.Draw(im2)
for j,v in enumerate(['macro','macro_rim']):
 for i,n in enumerate(modes):
  q=Image.open(p/(v+'_'+n+'.png')).convert('RGBA');im2.paste(q,(r*i,(r+26)*j+26),q);d.text((r*i+8,(r+26)*j+6),v+' | '+['Color/alpha/bump card','Explicit barbs','Barbs+barbules'][i],fill='white')
im2.save(p/'macro.jpg',quality=88)

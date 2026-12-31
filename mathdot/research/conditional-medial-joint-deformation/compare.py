from PIL import Image,ImageDraw
from pathlib import Path
import sys
p=Path(sys.argv[1]);r=384
def sheet(kinds,modes,labels,name):
 im=Image.new('RGB',(r*len(modes),(r+28)*len(kinds)),(23,26,32));d=ImageDraw.Draw(im)
 for j,k in enumerate(kinds):
  for i,n in enumerate(modes):
   q=Image.open(p/(k+'_'+n+'.png')).convert('RGBA');im.paste(q,(i*r,j*(r+28)+28),q);d.text((i*r+8,j*(r+28)+8),k+' | '+labels[i],fill='white')
 im.save(p/name,quality=85)
sheet(['elbow','shoulder'],['lbs','dqs','average','hermite5','reference'],['LBS','DQS','DQ area correction','Quintic sweep correction','Authored reference'],'presentation.jpg')
sheet(['elbow','shoulder'],['offset_dqs','dqs','offset_hermite5','hermite5'],['Near-surface DQS','Core centered DQS','Near-surface sweep','Core centered sweep'],'offset.jpg')

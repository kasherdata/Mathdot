from PIL import Image, ImageDraw
from pathlib import Path
import sys
base=Path(sys.argv[1])
def sheet(prefix,rows,modes,labels,res,filename):
  im=Image.new('RGB',(len(modes)*res,len(rows)*(res+28)),(21,25,33));d=ImageDraw.Draw(im)
  for j,row in enumerate(rows):
   for i,mode in enumerate(modes):
    png=Image.open(base/(prefix+row+'_'+mode+'.png')).convert('RGBA')
    im.paste(png,(i*res,j*(res+28)+28),png)
    d.text((i*res+6,j*(res+28)+8),row+' | '+labels[i],fill=(235,235,235))
  im.save(base/filename,quality=86,subsampling=0)
if (base/'front_opaque.png').exists():
 sheet('', ['front','side','rim'],['opaque','sss_0.75','surface_volume','volume_veins'],['PBR surface','Principled SSS','Surface veins + volume','3D volume veins'],256,'presentation.jpg')
if (base/'motion_0_opaque.png').exists():
 sheet('motion_',list(map(str,range(5))),['opaque','sss_0.75','volume_veins'],['PBR','SSS','3D volume'],192,'motion.jpg')

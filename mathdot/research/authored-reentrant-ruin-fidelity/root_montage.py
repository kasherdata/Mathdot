from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys,base64,numpy as np
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
files=[('view1.macro_boolean.ppm','Macro Boolean'),('root1.linear_448328.ppm','448,328 triangles: linear roots'),('root1.root_448328.ppm','448,328 triangles: analytic roots'),('view1.mesh2.ppm','1,799,416 triangles'),('view1.ref.ppm','Analytic source reference'),('view1.ref.ppm','Reference: visible microcut mask')]
im=Image.new('RGB',(960,692),(17,22,32));d=ImageDraw.Draw(im);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
for i,(f,label)in enumerate(files):
 p=Image.open(root/f).convert('RGB')
 if i==5:
  v=np.array(p,float);m=np.array(Image.open(root/'micro1.pgm'))>0;v[m]=.45*v[m]+.55*np.array([255,210,20]);p=Image.fromarray(v.astype(np.uint8))
 x=(i%3)*320;y=(i//3)*346;im.paste(p,(x,y));d.text((x+8,y+325),label,fill=(235,239,247),font=font)
j=out/'ruin-root-micro.jpg';im.save(j,quality=90,subsampling=0);data=base64.b64encode(j.read_bytes()).decode();(out/'ruin-root-micro.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="960" height="692"><image width="960" height="692" xlink:href="data:image/jpeg;base64,{data}"/></svg>')

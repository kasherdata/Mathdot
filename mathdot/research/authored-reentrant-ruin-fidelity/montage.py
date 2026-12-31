from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys,base64
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
labels=[('normal','Smooth block + normal map'),('macro_boolean','Ordinary macro Boolean'),('pom64','Macro + 64-step front POM'),('mesh0','108,108 true triangles'),('mesh1','448,328 true triangles'),('mesh2','1,799,416 true triangles'),('ref','Full analytic CSG reference'),('macro_normal','Macro + normal map'),('clipped_oracle','Clipped reference oracle')]
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
for view,name in [(1,'ruin-close-up'),(2,'ruin-grazing-edge'),(0,'ruin-full')]:
 im=Image.new('RGB',(960,1038),(17,22,32));d=ImageDraw.Draw(im)
 for i,(lab,title)in enumerate(labels):
  p=Image.open(root/f'view{view}.{lab}.ppm');x=(i%3)*320;y=(i//3)*346;im.paste(p,(x,y));d.text((x+8,y+325),title,fill=(235,239,247),font=font)
 j=out/f'{name}.jpg';im.save(j,quality=89,subsampling=0);data=base64.b64encode(j.read_bytes()).decode()
 (out/f'{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="960" height="1038"><image width="960" height="1038" xlink:href="data:image/jpeg;base64,{data}"/></svg>')

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import sys,base64
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
labels=[('normal','Normal map only'),('pom128','128-step POM + oracle shadows'),('4096','4,096 real triangles'),('65536','65,536 real triangles'),('262144','262,144 real triangles'),('ref','1,048,576 reference triangles')]
def sheet(view,name):
 im=Image.new('RGB',(960,692),(17,22,32));d=ImageDraw.Draw(im)
 try:font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
 except:font=ImageFont.load_default()
 for i,(lab,title)in enumerate(labels):
  a=Image.open(root/f'view{view}.{lab}.ppm')
  x=(i%3)*320;y=(i//3)*346
  im.paste(a,(x,y));d.text((x+8,y+325),title,fill=(235,239,247),font=font)
 p=out/f'{name}.jpg';im.save(p,quality=92,subsampling=0)
 # Portable GitHub text artifact: SVG with actual JPEG bytes, not an illustrated recreation.
 data=base64.b64encode(p.read_bytes()).decode()
 (out/f'{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="960" height="692" viewBox="0 0 960 692"><image width="960" height="692" xlink:href="data:image/jpeg;base64,{data}"/></svg>')
for v,n in [(0,'carving-full-profile'),(1,'carving-close-up'),(2,'carving-grazing-profile')]:sheet(v,n)

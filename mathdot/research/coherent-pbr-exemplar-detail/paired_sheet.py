from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).parent
# Exact panels from already-rendered comparison JPEGs; no invented pixels or changed lighting.
rows=[('rock_04','Weathered stone'),('wood_floor','Wood grain')]
cols=[(0,'Actual high-res source'),(1,'Coarse bicubic'),(2,'Seamless detail tile'),(5,'Coherent PBR detail')]
side=256;left=168;header=64
im=Image.new('RGB',(left+4*side,header+2*side),(24,27,31));d=ImageDraw.Draw(im)
try:font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15);bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',16)
except OSError:font=bold=ImageFont.load_default()
d.text((8,8),'CPU PBR close-ups | matched light and camera',fill=(240,240,240),font=bold)
for j,(i,label) in enumerate(cols):
 d.text((left+j*side+7,37),label,fill=(240,240,240),font=font)
for k,(name,label) in enumerate(rows):
 src=Image.open(root/'results'/name/'look.jpg').convert('RGB')
 d.text((8,header+k*side+10),label,fill=(239,239,239),font=font)
 for j,(i,_) in enumerate(cols):im.paste(src.crop((i*side,40,(i+1)*side,40+side)),(left+j*side,header+k*side))
im.save(root/'results'/'paired-closeups.jpg',quality=92,subsampling=1)

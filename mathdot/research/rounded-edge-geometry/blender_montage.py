# Original CPU ray image panel composition (not Blender renderer).
import json, sys
from PIL import Image,ImageDraw,ImageFont
A=json.load(open(sys.argv[1]))["images"]
B=json.load(open(sys.argv[2]))["images"]
w,h=256,160
f=ImageFont.load_default()
im=Image.new("RGB",(2*w,2*(h+24)),(30,30,30))
d=ImageDraw.Draw(im)
panels=[("HARD EDGES",A["hard"]),("NORMAL-ONLY BEVEL",A["normal"]),("BLENDER BEVEL - 8 SEGMENTS",B["blender8"]),("ANALYTIC CURVED REFERENCE",B["ref"])]
for i,(label,pix) in enumerate(panels):
    x,y=(i%2)*w,(i//2)*(h+24)
    d.text((x+6,y+5),label,font=f,fill=(240,240,240))
    im.paste(Image.frombytes("RGB",(w,h),bytes(pix)),(x,y+24))
im.save(sys.argv[3],compress_level=9)

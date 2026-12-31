# Display actual numerical receiver images, no new art or invented texture.
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys
root=Path(sys.argv[1]); W,H=600,160
M=np.array([[3.2406,-1.5372,-.4986],[-.9689,1.8758,.0415],[.0557,-.2040,1.0570]])
y,x=np.mgrid[0:H,0:W];xx=-2.25+(x+.5)*4.8/W;zz=-.59+(y+.5)*1.18/H
stone=.67+.055*np.sin(7*xx+3*zz)+.023*np.sin(45*xx+19*zz)
stone=np.where((np.mod(xx+.25,.5)<.008)|(np.mod(zz+.25,.5)<.008),.39,stone)
def expose(a):
    c=1-np.exp(-1.35*(.032+np.maximum(a@M.T,0))*stone[...,None])
    c=np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)
    return Image.fromarray(np.uint8(np.clip(c,0,1)*255+.5))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
for f in [9,34]:
    sheet=Image.new('RGB',(W+24,810),(19,23,29));d=ImageDraw.Draw(sheet)
    d.text((12,8),'Actual moving sun: authored virtual crystal caustics',font=bold,fill='white')
    d.text((12,34),'Frame '+str(f)+(' - known blocker; cache refuses; live result' if f==34 else ' - intermediate direction, no baked fixed projection'),font=font,fill=(190,198,207))
    for j,(n,l) in enumerate([('bankref','Live 9 bands / 16 directions, exact footprint'),('banklive3','Live 3 bands / 16 directions'),('bank3','3-layer transported cache (or exact live fallback)'),('bank27','27-layer transported cache (or exact live fallback)')]):
        a=np.fromfile(root/f'{n}-{f}.bin').reshape(H,W,3)
        p=62+j*185
        d.text((12,p),l,font=font,fill='white')
        sheet.paste(expose(a),(12,p+22))
    sheet.save(root/f'cache-motion-{f}.png')

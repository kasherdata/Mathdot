# Render exact recorded XYZ irradiance on matched authored stone receiver.
# Not generated art, no fake projective light. Illustrative fixed display mapping.
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
root=Path(sys.argv[1]); W,H=600,160
M=np.array([[3.2406,-1.5372,-.4986],[-.9689,1.8758,.0415],[.0557,-.2040,1.0570]])
y,x=np.mgrid[0:H,0:W]
xx=-2.25+(x+.5)*4.8/W;zz=-.59+(y+.5)*1.18/H
# Same authored neutral stone surface and very weak ambient under opaque skylight.
mortar=((np.mod(xx+.25,.5)<.008)|(np.mod(zz+.25,.5)<.008))
stone=.67+.055*np.sin(7*xx+3*zz)+.023*np.sin(45*xx+19*zz)
stone=np.where(mortar,.39,stone)
def raw(name,frame):
    return np.fromfile(root/f'{name}-{frame}.bin').reshape(H,W,3)
def rgb(a):
    v=np.maximum(a@M.T,0)
    c=(.032+v)*stone[...,None]
    c=1-np.exp(-1.35*c)
    c=np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)
    return np.uint8(np.clip(c,0,1)*255+.5)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
title=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
for frame in [0,1,2]:
    names=['straight','rgb','nine','ref'];labels=['Straight transmission (same virtual source)','3 spectral bands, refracted','9 spectral bands, exact footprint coverage','Dense 101-band / 96-ray reference']
    sheet=Image.new('RGB',(W+24,4*(H+30)+65),(19,23,29));draw=ImageDraw.Draw(sheet)
    draw.text((12,8),['Virtual prism caustics - direction A','Virtual prism caustics - rotated source','Virtual prism caustics - physical blocker'][frame],font=title,fill='white')
    draw.text((12,33),'CPU ray transport; actual modeled irradiance and fixed floor material',font=font,fill=(190,198,207))
    for j,(n,l) in enumerate(zip(names,labels)):
        p=65+j*(H+30)
        draw.text((12,p),l,font=font,fill='white')
        sheet.paste(Image.fromarray(rgb(raw(n,frame))),(12,p+22))
    sheet.save(root/f'prism-sheet-{frame}.png')

# Actual recorded CPU virtual sphere irradiance, fixed matched exposure.
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw,ImageFont
import sys
p=Path(sys.argv[1]);W,H=256,192
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
title=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
def raw(k,l,j):return np.fromfile(p/f'metal-{k}-{l}-{j}.bin').reshape(H,W,3)
def img(a):
    z=1-np.exp(-1.05*np.maximum(a,0));z=np.where(z<=.0031308,12.92*z,1.055*z**(1/2.4)-.055)
    return np.uint8(np.clip(z,0,1)*255+.5)
for k in [0,1,2]:
    for l in [0,1]:
        sheet=Image.new('RGB',(3*W+32,2*(H+37)+66),(18,22,28));dr=ImageDraw.Draw(sheet)
        dr.text((8,8),['Isotropic rough metal, control','Brushed rough metal, anisotropy .8','Rougher brushed metal, anisotropy .8'][k],font=title,fill='white')
        dr.text((8,33),'Actual CPU Smith paths + virtual sphere geometry; authored F0 and contrasting source',font=font,fill=(192,201,210))
        for j,m,label in [(0,0,'Single-scatter only'),(1,1,'Native-style isotropic DFG gain'),(2,2,'Anisotropic directional gain'),(3,3,'Reciprocal Kulla-Conty lobe'),(4,4,'Independent full Smith paths'),(5,-1,'Native error, ×4 amplified RGB')]:
            x=8+(j%3)*(W+8);y=66+(j//3)*(H+37);dr.text((x,y),label,font=font,fill='white')
            a=img(raw(k,l,m)) if m>=0 else np.uint8(np.clip(abs(raw(k,l,1)-raw(k,l,4))*4,0,1)*255+.5)
            sheet.paste(Image.fromarray(a),(x,y+22))
        sheet.save(p/f'metal-sheet-{k}-{l}.png')

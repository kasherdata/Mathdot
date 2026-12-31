# Matched actual CPU finite source receiver images, fixed display.
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import sys
p=Path(sys.argv[1]);W,H=256,176
x,y=np.meshgrid(-2.5+5*(np.arange(W)+.5)/W,-2+4*(np.arange(H)+.5)/H)
stone=.67+.045*np.sin(12*x+4*y)+.025*np.sin(55*x-29*y)
stone=np.where((np.mod(x+.2,.5)<.009)|(np.mod(y+.2,.5)<.009),.45,stone)
def raw(name,f):return np.fromfile(p/f'{name}-{f}.bin').reshape(H,W,3)
def rgb(a):
    c=1-np.exp(-1.55*(.045+np.maximum(a,0))*stone[...,None])
    c=np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)
    return np.uint8(np.clip(c,0,1)*255+.5)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
title=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
for f in range(3):
    sheet=Image.new('RGB',(2*W+24,2*(H+37)+65),(19,23,29));dr=ImageDraw.Draw(sheet)
    dr.text((8,8),['Modeled .25° sun; opaque blockers','Optional 3° sun; opaque blockers','Moved sun + second pane and blockers'][f],font=title,fill='white')
    dr.text((8,33),'Actual CPU joint visibility; same ray budget for all sampling variants.',font=font,fill=(191,200,208))
    for j,(name,l) in enumerate([('truth','Dense joint reference: 4,096 rays'),('reusable','16 reused angular joint rays'),('grid','16 tint rays, 1,024 pane lookups'),('reusable-analytic','16 tint rays, analytic clipped cells')]):
        x0=8+(j%2)*(W+8);y0=65+(j//2)*(H+37)
        dr.text((x0,y0),l,font=font,fill='white');sheet.paste(Image.fromarray(rgb(raw(name,f))),(x0,y0+22))
    sheet.save(p/f'analytic-scene-{f}.png')

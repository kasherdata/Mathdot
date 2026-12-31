"""Matched actual CPU scene irradiance previews; no generated art."""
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
    sh=Image.new('RGB',(3*W+32,2*(H+35)+65),(19,23,29));d=ImageDraw.Draw(sh)
    d.text((10,8),['Modeled solar disk 0.25° and real opaque blockers','Wide optional disk 3° and real opaque blockers','Moved source/blockers + second authored pane'][f],font=title,fill='white')
    d.text((10,33),'Matched CPU ray receiver; ordinary scalar marginal is an optimistic oracle here.',font=font,fill=(191,200,208))
    for j,(name,l) in enumerate([('truth','Dense 1,024 joint rays'),('product','Exact marginal product (oracle)'),('angular','16 angular-stratified joint rays'),('color','16 tint-stratified visibility rays'),('crossfit','16 cross-fit signed samples'),('bound','Oracle uncertainty width (red ×4)')]):
        a=raw(name,f);im=Image.fromarray(np.uint8(np.clip(a*4,0,1)*255+.5)) if name=='bound' else Image.fromarray(rgb(a))
        xx=8+(j%3)*(W+8);yy=65+(j//3)*(H+35)
        d.text((xx,yy),l,font=font,fill='white');sh.paste(im,(xx,yy+21))
    sh.save(p/f'joint-scene-{f}.png')

"""Compute matched actual prior caustic image metrics; exact same modeled paths."""
import numpy as np,json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=Path(sys.argv[1]);W,H=600,160
M=np.array([[3.2406,-1.5372,-.4986],[-.9689,1.8758,.0415],[.0557,-.2040,1.0570]])
y,x=np.mgrid[0:H,0:W];xx=-2.25+(x+.5)*4.8/W;zz=-.59+(y+.5)*1.18/H
stone=.67+.055*np.sin(7*xx+3*zz)+.023*np.sin(45*xx+19*zz)
stone=np.where((np.mod(xx+.25,.5)<.008)|(np.mod(zz+.25,.5)<.008),.39,stone)
def img(a):
    z=1-np.exp(-1.35*(.032+np.maximum(a@M.T,0))*stone[...,None])
    z=np.where(z<=.0031308,12.92*z,1.055*z**(1/2.4)-.055)
    return np.uint8(np.clip(z,0,1)*255+.5)
rows=[]
for f in range(3):
    a=np.fromfile(p/'scalar'/f'facet-{f}.bin').reshape(H,W,3)
    b=np.fromfile(p/'pol'/f'facet-{f}.bin').reshape(H,W,3)
    z=img(a);q=img(b);e=np.abs(z.astype(int)-q.astype(int));rows.append(dict(frame=f,relative_XYZ=float(np.linalg.norm(a-b)/np.linalg.norm(b)),max_abs_Y=float(np.max(abs(a[:,:,1]-b[:,:,1]))),Y_flux_relative=float(np.sum(b[:,:,1]-a[:,:,1])/np.sum(b[:,:,1])),display_max=int(e.max()),display_pixels_changed=int(np.any(e>0,axis=2).sum()),pixels=W*H))
    if f==1:
        sheet=Image.new('RGB',(W+24,2*(H+30)+62),(22,25,30));dr=ImageDraw.Draw(sheet);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14);bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
        dr.text((12,8),'Virtual refracted caustics, two-interface correlation',font=bold,fill='white')
        dr.text((12,30),'Matched actual CPU ray footprints; no exaggerated colors',font=font,fill=(190,198,207))
        for j,(im,name) in enumerate([(z,'Independent Fresnel averages'),(q,'Correlated polarization first-order transport')]):
            v=62+j*(H+30);dr.text((12,v),name,font=font,fill='white');sheet.paste(Image.fromarray(im),(12,v+22))
        sheet.save(p/'facet-polarization.png')
print(json.dumps(rows,indent=2))

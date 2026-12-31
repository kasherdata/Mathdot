from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import numpy as np,sys,base64,json
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
def sheet(src,view,light,items,name,sub):
 im=Image.new('RGB',(768,824),(17,22,30));d=ImageDraw.Draw(im)
 for j,(k,title) in enumerate(items):
  a=Image.open(src/f'{k}.v{view}.l{light}.png').convert('RGB');x=j%2*384;y=j//2*412;im.paste(a,(x,y));d.text((x+8,y+389),title,fill=(240,242,246),font=F)
 p=out/f'{name}.jpg';im.save(p,quality=91,subsampling=0);b=base64.b64encode(p.read_bytes()).decode();(out/f'{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="768" height="824"><title>{sub}</title><image width="768" height="824" xlink:href="data:image/jpeg;base64,{b}"/></svg>')
baseline=[('molded','Molded locks: 15,552 triangles'),('cards','54 authored alpha cards'),('curves48','864 native fibers'),('reference','2,304 native fibers')]
for v,l in [(0,0),(1,1)]:sheet(root/'output',v,l,baseline,f'hair-initial-v{v}-l{l}','24 sample preview; original unrooted groom')
hero=[('molded','Molded lock geometry'),('cards','54 source-baked alpha cards'),('matched48','864 coverage-compensated fibers'),('reference','4,608 finer native fibers')]
for l in [0,1]:
 if (root/'hero'/f'reference.v2.l{l}.png').exists():sheet(root/'hero',2,l,hero,f'hair-hero-light{l}','96 sample rooted fine strand close-up; matched camera and lighting')
mask=[('molded','Molded lock coverage'),('cards','Alpha card coverage'),('matched48','864 native fiber coverage'),('reference','4,608 native fiber coverage')]
for v in [0,2]:
 if (root/'masks'/f'reference.v{v}.l0.png').exists():
  # Actual mask PNG alpha composited over black for visible hair-only area.
  dest=out/'mask-pngs';dest.mkdir(exist_ok=True)
  for k,_ in mask:
   p=Image.open(root/'masks'/f'{k}.v{v}.l0.png').convert('RGBA');a=p.getchannel('A');p=Image.merge('RGB',(a,a,a));p.save(dest/f'{k}.v{v}.l0.png')
  sheet(dest,v,0,mask,f'hair-mask-v{v}','Actual Cycles hair coverage alpha, neutral scalp holdout; guarded polyline source')

if (root/'polished'/'reference.v2.l0.png').exists():sheet(root/'polished',2,0,hero,'hair-polished-natural','128 sample gentle darker light, guarded native polyline author groom; undenoised CPU')

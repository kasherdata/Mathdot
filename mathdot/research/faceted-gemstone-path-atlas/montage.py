import sys,os,base64,json
from PIL import Image,ImageDraw,ImageFont
p=sys.argv[1];rows=json.load(open(p+'/results.json'));font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
for c in [0,1]:
 im=Image.new('RGB',(4*192,2*216+28),(15,18,23));d=ImageDraw.Draw(im);d.text((5,6),f'Actual 96px CPU optical motion: cut {c}, enlarged 2x. Upper: entry refraction; lower: guarded atlas48 (exact full48).',font=font,fill='white')
 for f in range(4):
  for r,k in enumerate(['ordinary','atlas48']):
   x=f*192;y=r*216+28;pic=Image.open(f'{p}/{c}-{f}-{k}.png').convert('RGB').resize((192,192),Image.Resampling.NEAREST);im.paste(pic,(x,y));rr=rows[c*4+f]['metrics'][k];d.text((x+4,y+194),f'frame {f} RMS {rr:.3f}',font=font,fill='white')
 name=f'{p}/motion-cut{c}';im.save(name+'.jpg',quality=94,subsampling=0)
 raw=base64.b64encode(open(name+'.jpg','rb').read()).decode();w,h=im.size
 open(name+'.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}"><image width="{w}" height="{h}" xlink:href="data:image/jpeg;base64,{raw}"/></svg>')

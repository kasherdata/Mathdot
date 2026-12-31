import sys,os,json,base64
from PIL import Image,ImageDraw,ImageFont
p=sys.argv[1];out=p
r=json.load(open(p+'/final/results.json'));l=json.load(open(p+'/local/results.json'))
bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',16);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
cols=[('final',1,'Baked fine normal'),('final',2,'Strong height + shadow'),('final',9,'Feature mesh + normal'),('final',6,'Native meshopt'),('local',12,'Local XY repair'),('final',5,'Fine source')]
for m in [0,1]:
 n=256;im=Image.new('RGB',(n*len(cols),3*(n+34)+32),(21,24,29));d=ImageDraw.Draw(im);d.text((8,8),f'Original authored engraved inlay | actual CPU 256px | motif {m}, fixed outer boundary',font=bold,fill='white')
 for v in range(3):
  for j,(dr,k,label) in enumerate(cols):
   x=j*n;y=32+v*(n+34);pic=Image.open(f'{p}/{dr}/{m}-{v}-{k}.png').convert('RGB');im.paste(pic,(x,y));rr=(l if dr=='local' else r)[m]['views'][v]['modes'][str(k)]['metric']['rgb_RMS'];d.text((x+4,y+n+1),label,font=font,fill='white');d.text((x+4,y+n+17),f'RGB RMS {rr:.3f}',font=font,fill='#bfc8d4')
 name=f'{out}/inlay-motif{m}';im.save(name+'.jpg',quality=92,subsampling=0);raw=base64.b64encode(open(name+'.jpg','rb').read()).decode();w,h=im.size
 open(name+'.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}"><image width="{w}" height="{h}" xlink:href="data:image/jpeg;base64,{raw}"/></svg>')

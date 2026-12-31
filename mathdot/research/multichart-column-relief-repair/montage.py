import os,sys,json,base64
from PIL import Image,ImageDraw,ImageFont
p=sys.argv[1];low=json.load(open(p+'/cylindrical/results.json'));hi=json.load(open(p+'/high/high-results.json'))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14);bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',16)
for m in [0,1]:
 n=256;im=Image.new('RGB',(n*4,32+3*(n+35)),(20,23,28));d=ImageDraw.Draw(im);d.text((8,7),f'Engraved curved column | motif {m} | actual CPU 256px | four shared seam charts',font=bold,fill='white')
 for j in range(3):
  x0=[('cylindrical',f'{m}-{j}-0','Fine normal oracle (33k)',low[m]['close'][j]['modes']['0']['metric']['rgb_RMS']),('cylindrical',f'{m}-{j}-2','Repaired real 65,536',low[m]['close'][j]['modes']['2']['metric']['rgb_RMS']),('high',f'{m}-{j}-high','Repaired real 98,304',hi[m]['close'][j]['rgb_RMS']),('cylindrical',f'{m}-{j}-5','Fine 524,288 triangles',0)]
  for i,(f,name,label,err) in enumerate(x0):
   x=i*n;y=32+j*(n+35);im.paste(Image.open(f'{p}/{f}/{name}.png').convert('RGB'),(x,y));d.text((x+4,y+n+2),label,font=font,fill='white');d.text((x+4,y+n+18),f'RGB RMS {err:.3f}',font=font,fill='#bfc8d4')
 name=f'{p}/column-motif{m}';im.save(name+'.jpg',quality=94,subsampling=0);raw=base64.b64encode(open(name+'.jpg','rb').read()).decode();w,h=im.size
 open(name+'.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}"><image width="{w}" height="{h}" xlink:href="data:image/jpeg;base64,{raw}"/></svg>')

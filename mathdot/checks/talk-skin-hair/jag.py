import sys; sys.path.insert(0,'/tmp/w')
from lib import *
from PIL import ImageDraw,ImageFont
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
for n in('0_godot','0_none','1_godot','1_none','day'): print(n,float(np.abs(exr(f'out/off_new_{n}.exr')-exr(f'out/off_k16_{n}.exr')).max()))
x0,y0,x1,y1=470,190,580,330; W,H=620,789
L=["Today's skin",'New skin, before','New skin, repaired','Blender Cycles']
for k in('day','lamp'):
    im=Image.new('RGB',(4*(W+8)-8,H+60),'#111'); d=ImageDraw.Draw(im)
    for c,(n,g,m) in enumerate(((f'h_today_{k}',10,2),(f'h_old_{k}',10,2),(f'h_new_{k}',10,2),(f'rc_{k[0]}2',1,1))):
        im.paste(Image.fromarray(tone(exr(f'out/{n}.exr')*g)[y0*m:y1*m,x0*m:x1*m]).resize((W,H),Image.BICUBIC),(c*(W+8),60)); d.text((c*(W+8)+W/2,30),L[c],font=F(32),fill='white',anchor='mm')
    im.save(f'jag_{k}.png'); im.save(f'/mnt/project-files/skin-and-hair/ear-edge-{k}.jpg',quality=93)

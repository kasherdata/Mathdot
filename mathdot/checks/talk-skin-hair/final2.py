import sys; sys.path.insert(0,'/tmp/w')
from lib import *
from PIL import ImageDraw,ImageFont
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
for n in('0_godot','0_none','1_godot','1_none','day'): print(n,float(np.abs(exr(f'out/off_new_{n}.exr')-exr(f'out/off_chk_{n}.exr')).max()))
def sheet(rows,box,z,labels,p):
    x0,y0,x1,y1=box; w,h=int((x1-x0)*z),int((y1-y0)*z); im=Image.new('RGB',(len(labels)*(w+6)-6,40+len(rows)*(h+6)-6),'#111'); d=ImageDraw.Draw(im)
    for r,row in enumerate(rows):
        for c,(n,g) in enumerate(row): im.paste(Image.fromarray(tone(exr(f'out/{n}.exr')*g)[y0:y1,x0:x1]).resize((w,h),Image.LANCZOS),(c*(w+6),40+r*(h+6)))
    for c,t in enumerate(labels): d.text((c*(w+6)+w/2,20),t,font=F(17),fill='white',anchor='mm')
    im.save(p,quality=92); print(im.size)
D='/mnt/project-files/skin-and-hair/'
sheet([[(f'r{k}_today',10),(f'r{k}_new',10),(f'r{k}_k4',10),(f'rc_{k}2',1)] for k in 'dl'],(370,80,600,480),1.9,["Today's skin",'New skin, before','New skin, repaired','Blender Cycles'],D+'ears-before-after.jpg')
sheet([[(f'{k[0]}_new',10),(f'{k[0]}_new5',10),(f'e_{k}',1)] for k in('day','lamp')],(980,459,1199,556),3,['New eyes, before','With lid shadows','Blender Cycles'],D+'eyes-lid-shadows.jpg')

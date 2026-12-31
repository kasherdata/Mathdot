# comparison sheet, and how many pixels each part changes
from PIL import Image,ImageDraw,ImageFont
import numpy as np
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',30)
def lab(a,t):
  q=ImageDraw.Draw(a);w=q.textlength(t,F);q.rectangle((14,14,34+w,60),fill=(0,0,0));q.text((24,19),t,(255,255,255),F);return a
half=lambda n:Image.open(f'o/{n}.png').convert('RGB').resize((1920,1080),Image.BOX)
W=Image.new('RGB',(1920*2+12,1068*2+540*2+24),(255,255,255))
c=lambda n,t:lab(half(n).crop((0,12,1920,1080)),t)
W.paste(c('F_usual','As usual'),(0,0));W.paste(c('F_z12','Finer within 12 m, fading over the last 4 m'),(1932,0))
W.paste(c('F_z8','Finer within 8 m, fading over the last 4 m'),(0,1080));W.paste(c('F_all','Finer everywhere the camera sees'),(1932,1080))
W=W.crop((0,0,3852,2160+1086))
for i,(n,t)in enumerate((('C_usual','As usual, four times enlarged'),('C_z12','Finer, four times enlarged'))):W.paste(lab(Image.open(f'o/{n}.png').convert('RGB').resize((1920,1080),Image.LANCZOS),t),(1932*i,2160))
W.save('o/zone-sheet.png');print(W.size)
g=lambda n:np.asarray(half(n)).astype(float)@[.3,.59,.11];u=g('F_usual')
for n in('K_ground','K_grass','K_debris','K_shadow','F_z8','F_z12','F_all'):print(n,'%.1f%%'%((abs(g(n)-u)>12).mean()*100))

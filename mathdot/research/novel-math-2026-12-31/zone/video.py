from PIL import Image,ImageDraw,ImageFont
import os
os.makedirs('vf',exist_ok=True)
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34)
k=0
for d,t in((0,'As usual'),(12,'Finer within 12 m of the hero, fading over the last 4 m'),(0,'As usual'),(8,'Finer within 8 m only: the edge shows')):
  for i in range(66):
    a=Image.open(f'w{d}/{i:03d}.png').convert('RGB').crop((0,12,1920,1080)).crop((0,0,1920,1068))
    q=ImageDraw.Draw(a);w=q.textlength(t,F);q.rectangle((20,18,44+w,72),fill=(0,0,0));q.text((32,24),t,(255,255,255),F)
    a.save(f'vf/{k:03d}.jpg',quality=96);k+=1

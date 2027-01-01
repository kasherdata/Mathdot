from PIL import Image,ImageDraw
from pathlib import Path
p=Path(__file__).resolve().parent/'visual_data'
sheet=Image.new('RGB',(960,4*260),(20,21,24));d=ImageDraw.Draw(sheet)
for i,t in enumerate(['0.16 s: animated start','0.8 s: released','1.6 s: settling','3.15 s: settled']):
 im=Image.open(p/f'wide_{i}.png').convert('RGB').resize((960,240))
 sheet.paste(im,(0,i*260+20));d.text((10,i*260+4),t,fill=(255,255,255))
sheet.save(p/'wide.jpg',quality=84)
s=Image.new('RGB',(1280,425),(20,21,24));d=ImageDraw.Draw(s)
for j,i in enumerate([1,3]):
 s.paste(Image.open(p/f'close_{i}.png').convert('RGB'),(640*j,25))
 d.text((640*j+10,5),['0.8 s','3.15 s'][j],fill='white')
s.save(p/'close.jpg',quality=86)

from PIL import Image,ImageDraw
from pathlib import Path
p=Path(__file__).resolve().parent/'visual_data'
s=Image.new('RGB',(1920,465),(20,21,24));d=ImageDraw.Draw(s)
for i,t in enumerate(['INTACT AUTHORING BASELINE','ORDINARY RUIN / SAME ERODED HILL','CONTACT BLEND / UNIQUE STONE GEOMETRY']):
 s.paste(Image.open(p/f'wide_{i}.png').convert('RGB'),(640*i,25))
 d.text((640*i+10,6),t,fill='white')
s.save(p/'overview.jpg',quality=86)
s=Image.new('RGB',(1280,465),(20,21,24));d=ImageDraw.Draw(s)
for j,i in enumerate([1,2]):
 s.paste(Image.open(p/f'close_{i}.png').convert('RGB'),(640*j,25))
 d.text((640*j+10,6),['ORDINARY RUIN','BLENDED / UNIQUE STONES'][j],fill='white')
s.save(p/'contact.jpg',quality=86)

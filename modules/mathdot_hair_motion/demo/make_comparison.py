from PIL import Image,ImageDraw
from pathlib import Path
p=Path(__file__).resolve().parent/'visual_data'
for group,title in [([0,1],'sprint_stop'),([2,3],'roll_settle')]:
 sheet=Image.new('RGB',(960,780),(19,20,24));d=ImageDraw.Draw(sheet)
 for j,i in enumerate(group):
  for k,mode in enumerate(['static','animated']):
   sheet.paste(Image.open(p/f'frame_{i}_{mode}.png').convert('RGB'),(480*k,390*j+30))
   d.text((480*k+10,j*390+8),f"{['SPRINT','STOP','ROLL','SETTLE'][i]} | {mode.upper()}",fill='white')
 sheet.save(p/f'{title}.jpg',quality=86)

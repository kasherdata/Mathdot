from PIL import Image, ImageDraw
from pathlib import Path
import numpy as np
p=Path(__file__).resolve().parent/'visual_data'
for cases,name in [(['day','night'],'comparison_14m'),(['day_close','day_far'],'comparison_distance')]:
 sheet=Image.new('RGB',(1280,780),(18,19,22)); d=ImageDraw.Draw(sheet)
 for i,when in enumerate(cases):
  for j,kind in enumerate(['flat','high']):
   im=Image.open(p/f'{when}_{kind}.png').convert('RGB')
   sheet.paste(im,(640*j,390*i+30))
   d.text((640*j+10,390*i+8),f"{when.upper()} / {'MATCHED NORMAL MAP' if kind=='flat' else 'REAL MESH'}",fill=(255,255,255))
  a=np.asarray(Image.open(p/f'{when}_flat.png').convert('RGB'),dtype=float)
  b=np.asarray(Image.open(p/f'{when}_high.png').convert('RGB'),dtype=float)
  print(when, 'whole-frame RGB RMS (0..255)',round(float(np.sqrt(np.mean((a-b)**2))),3))
 sheet.save(p/f'{name}.jpg',quality=84)

import os,json,sys,base64,math
from PIL import Image,ImageDraw,ImageFont
import numpy as np
p=sys.argv[1]
modes=['bump','medium','hybrid','dense','reference']
labels=['Baked 1K height/bump','Real plates (20k tris)','Real plates + fine bump','Dense plates (120k tris)','Reference (325k tris)']
rows={}
for v in [0,1]:
 a={m:np.array(Image.open(os.path.join(p,f'{m}-{v}.png')).convert('RGB'),dtype=float)/255 for m in modes}
 ref=a['reference'];mask=np.max(ref,axis=2)>.38
 # image-space narrow silhouette region (based on brightness not geometric segmentation; separately report)
 for m,q in a.items():
  d=q-ref;rows[f'{v}:{m}']={'rgb_rmse':float(np.sqrt(np.mean(d*d))),'bright_reference_rmse':float(np.sqrt(np.mean(d[mask]**2))),'p95_abs_rgb':float(np.quantile(abs(d),.95))}
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
 small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
 im=Image.new('RGB',(320*5,372),(21,24,29));d=ImageDraw.Draw(im)
 for i,m in enumerate(modes):
  im.paste(Image.open(os.path.join(p,f'{m}-{v}.png')).convert('RGB'),(320*i,34))
  d.text((320*i+7,8),labels[i],font=font,fill='white')
  if m!='reference':d.text((320*i+7,355),f'RGB RMS {rows[f"{v}:{m}"]["rgb_rmse"]:.3f}',font=small,fill='#c6ccd5')
 im.save(os.path.join(p,f'armor-comparison-{v}.jpg'),quality=93,subsampling=0)
 jpg=open(os.path.join(p,f'armor-comparison-{v}.jpg'),'rb').read()
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1600" height="372"><image width="1600" height="372" xlink:href="data:image/jpeg;base64,{base64.b64encode(jpg).decode()}"/></svg>'
 open(os.path.join(p,f'armor-comparison-{v}.svg'),'w').write(svg)
json.dump(rows,open(os.path.join(p,'metrics.json'),'w'),indent=2)
print(json.dumps(rows,indent=2))

"""Device-only ordinary baseline comparison, 1:1 screen pixels.
No ground-truth/native quality ranking from pairwise differences."""
import os,sys,json
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from scipy.ndimage import label,find_objects
p=sys.argv[1];modes=['glossy','metal-glossy','native-refract-low','native-refract-high','simple-refract'];sizes=[4,8,16,24,32];rows=[]
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13) if os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else ImageFont.load_default()
# 1:1 central strip (no enlargement), actual full 1280x720 frames also saved.
sheet=Image.new('RGB',(1280, (96+23)*len(modes)*4),(18,21,25));draw=ImageDraw.Draw(sheet)
for f in range(4):
 mask=np.asarray(Image.open(f'{p}/mask-{f}.png').convert('RGB'),dtype=np.float32).mean(axis=2)/255
 assert mask.shape==(720,1280)
 lab,n=label(mask>.04);boxes=find_objects(lab);components=[]
 for i,b in enumerate(boxes):
  if b is None:continue
  y,x=b
  if np.count_nonzero(lab[b]==i+1)>1:components.append((x.start,i+1,b))
 components.sort();assert len(components)==5,f'expected five gem mask components, got {len(components)}'
 images={m:np.asarray(Image.open(f'{p}/{m}-{f}.png').convert('RGB'),dtype=np.float32)/255 for m in modes}
 row={'frame':f,'gem_extents':[],'pairwise_to_ordinary_gloss':[]}
 for nominal,(_,i,b) in zip(sizes,components):
  y,x=b;roi=lab==i
  row['gem_extents'].append({'nominal':nominal,'width_px':x.stop-x.start,'height_px':y.stop-y.start,'mask_samples':int(roi.sum())})
  for m,a in images.items():
   ref=images['metal-glossy'];d=a[roi]-ref[roi]
   row['pairwise_to_ordinary_gloss'].append({'nominal':nominal,'mode':m,'display_RMS_difference':float(np.sqrt(np.mean(d*d))),'changed_pixels_over_.05':int(np.count_nonzero(np.max(abs(d),axis=1)>.05))})
 for j,m in enumerate(modes):
  y=(f*len(modes)+j)*119;draw.text((6,y+3),f'frame {f}: {m} (native screen pixels, no zoom)',font=font,fill='white')
  sheet.paste(Image.open(f'{p}/{m}-{f}.png').convert('RGB').crop((0,312,1280,408)),(0,y+23))
 rows.append(row)
json.dump(rows,open(p+'/ordinary-pairwise.json','w'),indent=2)
sheet.save(p+'/ordinary-1to1-strips.png')

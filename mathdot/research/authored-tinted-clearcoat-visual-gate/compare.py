from PIL import Image, ImageDraw
import numpy as np,sys,json
from pathlib import Path
p=Path(sys.argv[1]);modes=['raw','baked','baked_tuned','coat_view','two_angle'];rows=['ordinary','light_grazing','view_grazing']
sheet=Image.new('RGB',(5*256,3*278),'#202020');d=ImageDraw.Draw(sheet);metrics={}
for j,row in enumerate(rows):
    images=[]
    for i,mode in enumerate(modes):
      im=Image.open(p/(row+'_'+mode+'.png')).convert('RGB');sheet.paste(im,(i*256,j*278+22));d.text((i*256+4,j*278+4),row+' | '+mode,fill='white');images.append(np.asarray(im,np.float64)/255)
    tar=images[-1]
    # broad but fixed per-object ROIs include floor pixels at oblique angles; all display pixels are actual 1:1.
    for i,mode in enumerate(modes[:-1]):
      a=images[i];absdiff=np.abs(a-tar);metrics[row+':'+mode]={}
      for name,sl in [('all',(slice(None),slice(None))),('wood_ROI',(slice(76,181),slice(15,120))),('metal_ROI',(slice(76,181),slice(136,241)))]:
       dd=absdiff[sl];metrics[row+':'+mode][name]={'pair_rms_codes':float(np.sqrt(np.mean(dd**2))*255),'frac_max_channel_gt5_codes':float(np.mean(dd.max(-1)>5/255))}
sheet.save(p/'sheet.jpg',quality=95,subsampling=0)
(p/'metrics.json').write_text(json.dumps(metrics,indent=2));print(json.dumps(metrics,indent=2))

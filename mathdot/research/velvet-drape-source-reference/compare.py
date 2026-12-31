"""Make actual 1:1 vertical pairs and compare display differences over fully covered cloth."""
from pathlib import Path
import sys,json,numpy as np
from PIL import Image,ImageDraw
p=Path(sys.argv[1]);out={}
for name in ['front_left','opposite','grazing']:
    d=np.load(p/(name+'-inputs.npz'));mask=d['coverage']>.995
    sheet=Image.new('RGB',(640,1506),'#222222');dr=ImageDraw.Draw(sheet)
    a={}
    for i,(mode,title) in enumerate([('pbr','Ordinary rough PBR'),('artist','Artist-tuned ordinary rim/aniso PBR'),('sheen','Actual Principled LTC sheen')]):
        im=Image.open(p/(name+'_'+mode+'.png')).convert('RGB');sheet.paste(im,(0,22+i*502));dr.text((5,5+i*502),name+' | '+title,fill='white');a[mode]=np.asarray(im,dtype=float)/255.
    sheet.save(p/(name+'-sheet.jpg'),quality=92,subsampling=0)
    for mode in ['pbr','artist']:
        delta=abs(a[mode][mask]-a['sheen'][mask]);out[name+':'+mode]={'covered_RMS_codes':float(np.sqrt(np.mean(delta*delta))*255),'frac_max_gt5_codes':float(np.mean(delta.max(-1)>5/255)),'mean_rgb_code_diff':(np.mean(a[mode][mask]-a['sheen'][mask],axis=0)*255).tolist()}
(p/'display_metrics.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))

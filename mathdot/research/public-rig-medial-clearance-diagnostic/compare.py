from PIL import Image,ImageDraw
from pathlib import Path
import sys
p=Path(sys.argv[1]);r=384
rows=[('CesiumMan','whole','Cesium Man © 2017 Cesium, CC BY 4.0'),('CesiumMan','zoom','Cesium Man, left knee'),('Fox','whole','Fox: PixelMannen, tomkranis, AsoboStudio/scurest'),('Fox','zoom','Fox, right foot; geometry-only derived view')]
modes=['authored','medial','heat'];labels=['Authored animation','Medial pivot hypothesis','Displacement: red=1% bbox']
im=Image.new('RGB',(3*r,len(rows)*(r+42)),(22,26,33));d=ImageDraw.Draw(im)
for j,(n,v,label) in enumerate(rows):
 for i,m in enumerate(modes):
  q=Image.open(p/(n+'_'+v+'_'+m+'.png')).convert('RGBA');im.paste(q,(i*r,j*(r+42)+42),q)
  d.text((i*r+7,j*(r+42)+6),label if i==0 else n+' | '+v,fill='white')
  d.text((i*r+7,j*(r+42)+23),labels[i],fill='white')
im.save(p/'presentation.jpg',quality=85)

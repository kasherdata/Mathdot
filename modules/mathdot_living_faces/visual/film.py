"""CPU projection of actual Godot evaluated face mesh vertices, not a renderer screenshot."""
import json,sys,math
from pathlib import Path
from PIL import Image,ImageDraw
p=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
with p.open() as f:
 meta=json.loads(next(f));rows=[json.loads(l) for l in f]
tri=meta["indices"];colors=meta["colors"]
def frame(row,distance):
 im=Image.new("RGB",(640,360),(32,37,45));dr=ImageDraw.Draw(im)
 focal=180/math.tan(math.radians(20))
 for i,face in enumerate(row["faces"]):
  vertices=face["vertices"]
  # Original demo's tracked face centers +/-0.17m, camera directly along +Z.
  projected=[(320+focal*(v[0]+(i-.5)*.34)/(distance-v[2]),180-focal*v[1]/(distance-v[2])) for v in vertices]
  order=sorted(range(0,len(tri),3),key=lambda j:sum(vertices[k][2] for k in tri[j:j+3]))
  for j in order:
   ix=tri[j:j+3];c=tuple(round(255*x) for x in colors[ix[0]])
   dr.polygon([projected[k] for k in ix],fill=c)
 dr.text((12,12),f"Actual pose values | {distance:g} m | t={row['t']:.2f}s",fill="white")
 dr.text((12,338),f"speaker: jaw={row['faces'][0]['coefficients'][24]:.2f} close={row['faces'][0]['coefficients'][26]:.2f} | listener: blink={row['faces'][1]['coefficients'][8]:.2f}",fill="white")
 return im
chosen=[min(rows,key=lambda row:abs(row["t"]-t)) for t in [.30,.49,.68,.92,1.32,1.60]]
for distance,name in [(.72,"close"),(14,"game")]:
 sheet=Image.new("RGB",(640*3,360*2))
 for i,row in enumerate(chosen):sheet.paste(frame(row,distance),(640*(i%3),360*(i//3)))
 sheet.save(dest/(name+".jpg"),quality=88)
 for i,row in enumerate(rows):
  frame(row,distance).save(dest/(f"{name}-{i:04d}.jpg"),quality=82)
blink=[r["faces"][1]["coefficients"][8]>.5 for r in rows]
print("Recorded",len(rows),"actual sample rows at 20Hz; listener blink peaks",sum(v and (i==0 or not blink[i-1]) for i,v in enumerate(blink)))

"""CPU projection of actual stock Godot MultiMesh submitted matrices from compiled simulation.
No synthetic replacement geometry, interpolation or native render claim.
"""
import json,sys,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
source=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
with source.open() as f:
 meta=json.loads(next(f))
 rows={}
 for i,line in enumerate(f):
  # All frames in 12 seconds after stimulus plus five later timeline observations.
  if i<=140 or i in (300,450,600,750,900,1050,1200):rows[i]=json.loads(line)
models=[[np.array([t[:3] for t in p],dtype=np.float64) for p in group] for group in meta["models"]]
colors=[[np.asarray([t[3] for t in p]) for p in group] for group in meta["models"]]
def box(center,size):
 c=np.array(center);a=np.array(size)*.5
 v=np.array([[x,y,z] for x in (-1,1) for y in (-1,1) for z in (-1,1)])*a+c
 faces=[[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]
 return v[faces]
grounds=[];ground_cols=[]
for k in range(8):
 x=-12+6*(k%4);z=-6+6*(k//4);y=-.75 if k==5 else 0
 g=box((x+3,y-.05,z+3),(5.8,.1,5.8));grounds.append(g)
 color=(.20,.41,.45) if k==5 else (.51,.51,.42)
 ground_cols.append(np.tile(color,(len(g),1)))
for ledge in meta["ledges"]:
 g=box(ledge[:3],ledge[3:]);grounds.append(g);ground_cols.append(np.tile((.5,.44,.37),(len(g),1)))
gtri=np.concatenate(grounds);gcol=np.concatenate(ground_cols)
def render(row,target,distance,view,only=None):
 w,h=640,360
 target=np.array(target,float)
 yaw=.0 if view=="game" else .45
 direction=np.array([math.sin(yaw)*.5,.68,math.cos(yaw)*.73]);direction/=np.linalg.norm(direction)
 eye=target+direction*distance;forward=-direction;right=np.cross(forward,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,forward)
 triangles=[gtri];cols=[gcol]
 for k,group in enumerate(row["groups"]):
  if only is not None and k!=only:continue
  for node in group:
   for p,data in enumerate(node[0]):
    a=np.array(data).reshape(4,3);tri=models[k][p]@a[:3]+a[3]
    triangles.append(tri);cols.append(colors[k][p])
 tri=np.concatenate(triangles);col=np.concatenate(cols)
 rel=tri-eye
 z=rel@forward;x=rel@right;y=rel@up
 focal=h/2/math.tan(math.radians(20))
 zsafe=np.maximum(z,1e-3)
 px=w/2+focal*x/zsafe;py=h/2-focal*y/zsafe
 mask=(z.min(axis=1)>.05)&(px.max(axis=1)>=0)&(px.min(axis=1)<w)&(py.max(axis=1)>=0)&(py.min(axis=1)<h)
 order=np.flatnonzero(mask);order=order[np.argsort(-z[order].mean(axis=1))]
 normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);mag=np.linalg.norm(normal,axis=1)
 shade=.62+.38*np.abs(normal@np.array([0.35,.86,.36])/np.maximum(mag,1e-12))
 rgb=np.clip(col*shade[:,None]*255,0,255).astype(np.uint8)
 im=Image.new("RGB",(w,h),(45,56,67));draw=ImageDraw.Draw(im)
 for i in order:
  a=tuple(map(float,[px[i,0],py[i,0]]));b=tuple(map(float,[px[i,1],py[i,1]]));c=tuple(map(float,[px[i,2],py[i,2]]))
  draw.polygon([a,b,c],fill=tuple(map(int,rgb[i])))
 label=f"{view} {distance:g}m | actual submitted matrices t={row['t']:.1f}s"
 if only is not None:label=f"{meta['names'][only]} | "+label
 draw.text((8,9),label,fill="white",stroke_width=1,stroke_fill="black")
 return im
# Real 14m camera overview; two-minute wide observations f0..f1200.
sheet=Image.new("RGB",(1280,1080))
for j,i in enumerate([0,60,120,300,750,1200]):
 sheet.paste(render(rows[i],(0,.6,0),14,"game"),((j%2)*640,(j//2)*360))
sheet.save(dest/"game-timeline.jpg",quality=86)
# View each habitat close (flies closer still, physically tiny).
sheet=Image.new("RGB",(1280,1440))
for k in range(8):
 x=-12+6*(k%4)+3;z=-6+6*(k//4)+3
 # Track a real actor at frame 60, not an invented location.
 actual=rows[60]["groups"][k][7][0][0][9:12]
 distance=[2.4,1.8,1.25,2.0,.65,1.2,.35,1.6][k]
 sheet.paste(render(rows[60],actual,distance,"close",k),((k%2)*640,(k//2)*360))
sheet.save(dest/"species-close.jpg",quality=88)
# Playback first 14 seconds including noise and light, one frame per real 100ms sample.
for i in range(141):
 render(rows[i],(0,.6,0),14,"game").save(dest/f"frame-{i:04d}.jpg",quality=80)
print("Rendered 141 chronological actual simulation frames, six two-minute timepoints and eight close views.")

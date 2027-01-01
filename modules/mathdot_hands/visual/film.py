"""CPU film of the actual recorded Godot modifier output and original triangle vertices.
Not Forward+ screenshots: flat diagnostic material/lighting, perspective raster + depth buffer.
"""
import json,sys,pathlib,math,numpy as np
from PIL import Image,ImageDraw
record=pathlib.Path(sys.argv[1]);dest=pathlib.Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
geo=json.loads((record/'geometry.json').read_text());poses=[json.loads(l) for l in (record/'poses.jsonl').read_text().splitlines()]
W,H=720,480
colors=[np.array([48,88,121]),np.array([190,124,76]),np.array([90,130,143])]
def xform(tr,v):
 t=np.array(tr);return v@t[:3]+t[3]
parts=[(p['bone'],p['group'],np.array(p['vertices'],dtype=float).reshape(-1,3,3)) for p in geo['parts']]
obj=np.array(geo['object'],dtype=float).reshape(-1,3,3)
def unit(v): return v/np.linalg.norm(v)
def render(rec,close):
 focus=np.array([.045,1.24,.39]) if close else np.array([0,.9,0]);cam=focus+(np.array([.25,.24,.55]) if close else 14*unit(np.array([8,9,7.])))
 forward=unit(focus-cam);right=unit(np.cross(forward,[0,1,0]));up=np.cross(right,forward);scale=H/(2*np.tan(np.radians(20)))
 def project(v):
  d=v-cam;z=d@forward;return np.stack([W/2+scale*(d@right)/z,H/2-scale*(d@up)/z,z],axis=-1)
 frame=np.full((H,W,3),[32,38,46],dtype=np.uint8);depth=np.full((H,W),np.inf)
 for triangles,col in [(xform(rec['poses'][b],t),colors[g]) for b,g,t in parts]+[(xform(t,obj),colors[2]) for t in rec['targets']]:
  for tri in triangles:
   normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);ln=np.linalg.norm(normal)
   if ln<1e-12:continue
   normal/=ln;lit=.43+.57*abs(normal@unit(np.array([.4,.8,.6])));s=project(tri)
   if min(s[:,2])<=.02:continue
   x0=max(0,int(np.floor(min(s[:,0]))));x1=min(W-1,int(np.ceil(max(s[:,0]))));y0=max(0,int(np.floor(min(s[:,1]))));y1=min(H-1,int(np.ceil(max(s[:,1]))));
   if x1<x0 or y1<y0:continue
   x,y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5);a,b,c=s[:,:2];den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
   if abs(den)<1e-10:continue
   u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den;v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den;w=1-u-v
   z=1/(u/s[0,2]+v/s[1,2]+w/s[2,2]);d=depth[y0:y1+1,x0:x1+1];mask=(u>=-1e-8)&(v>=-1e-8)&(w>=-1e-8)&(z<d);d[mask]=z[mask];frame[y0:y1+1,x0:x1+1][mask]=np.clip(col*lit,0,255).astype(np.uint8)
 im=Image.fromarray(frame);draw=ImageDraw.Draw(im);draw.text((12,12),f"Actual pose / CPU diagnostic | {geo['shape']} | {'close' if close else '14 m'} | {rec['time']:.2f}s",fill='white');return im
for close in (False,True):
 ims=[]
 for i in [10,45,85]:ims.append(render(poses[min(i,len(poses)-1)],close))
 sheet=Image.new('RGB',(W*len(ims),H));
 for i,im in enumerate(ims):sheet.paste(im,(i*W,0))
 sheet.save(dest/('close.jpg' if close else 'game.jpg'),quality=88)
 # 12 ordered evaluated frames; no interpolation or new poses.
 imgs=[render(poses[i],close).resize((540,360)) for i in range(0,len(poses),max(1,len(poses)//12))][:12]
 imgs[0].save(dest/('close.gif' if close else 'game.gif'),save_all=True,append_images=imgs[1:],duration=166,loop=0)

# Same actual evaluated upstream pose before the modifier, and its output. No geometry changes.
rec=poses[min(45,len(poses)-1)]
if len(rec.get('raw_poses',[]))==len(rec['poses']):
 raw=dict(rec);raw['poses']=rec['raw_poses'];a=render(raw,True);b=render(rec,True)
 sheet=Image.new('RGB',(2*W,H+28));sheet.paste(a,(0,28));sheet.paste(b,(W,28));draw=ImageDraw.Draw(sheet);draw.text((12,8),'Ordinary upstream attack pose (no grip lock)',fill='white');draw.text((W+12,8),'Same pose + baked grip modifier',fill='white');sheet.save(dest/'comparison.jpg',quality=90)

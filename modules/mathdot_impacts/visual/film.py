"""Diagnostic CPU rendering of actual recorded Godot stock-reference geometry and instance buffers.
No post-simulated particles; no Forward+ shading claim. Opaque flat colors, actual perspective z-buffer.
"""
import pathlib,sys,json,numpy as np
from PIL import Image,ImageDraw
source=pathlib.Path(sys.argv[1]);dest=pathlib.Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
g=json.loads((source/'geometry.json').read_text());records=[json.loads(l) for l in (source/'frames.jsonl').read_text().splitlines()]
W,H=780,450
props=[(np.asarray([t['p'] for t in m['triangles']],float),np.asarray([np.mean(t['c'],axis=0) for t in m['triangles']])*np.asarray(m['color'])) for m in g['props']]
fx=[(np.asarray([t['p'] for t in e],float),np.asarray([np.mean(t['c'],axis=0) for t in e])) for e in g['effects']]
def unit(v):return v/np.linalg.norm(v)
def transform(t,verts):
 a=np.array(t);return verts@a[:3]+a[3]
def render(rec,kind=None):
 focus=np.array([0,.70,0]) if kind is None else np.array([(kind-2)*1.75,.75 if kind!=2 else .32,.12]);cam=focus+(14*unit(np.array([0,5.0,13.1])) if kind is None else np.array([.08,.85,2.55]));forward=unit(focus-cam);right=unit(np.cross(forward,[0,1,0]));up=np.cross(right,forward);scale=H/(2*np.tan(np.radians(20)))
 frame=np.full((H,W,3),[25,31,40],np.uint8);depth=np.full((H,W),np.inf)
 def draw(tris,cols,emissive=False):
  for tri,col in zip(tris,cols):
   normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);ln=np.linalg.norm(normal)
   if ln<1e-15:continue
   normal/=ln;light=1.0 if emissive else .55+.45*abs(normal@unit(np.array([.35,.85,.65])));d=tri-cam;z=d@forward
   if min(z)<=.025:continue
   s=np.stack([W/2+scale*(d@right)/z,H/2-scale*(d@up)/z,z],axis=-1);x0=max(0,int(np.floor(min(s[:,0]))));x1=min(W-1,int(np.ceil(max(s[:,0]))));y0=max(0,int(np.floor(min(s[:,1]))));y1=min(H-1,int(np.ceil(max(s[:,1]))))
   if x1<x0 or y1<y0:continue
   a,b,c=s[:,:2];den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
   if abs(den)<1e-10:continue
   x,y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5);u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den;v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den;w=1-u-v
   d=depth[y0:y1+1,x0:x1+1];z=1/(u/s[0,2]+v/s[1,2]+w/s[2,2]);mask=(u>=-1e-9)&(v>=-1e-9)&(w>=-1e-9)&(z<d);d[mask]=z[mask];frame[y0:y1+1,x0:x1+1][mask]=np.clip(col*light*255,0,255).astype(np.uint8)
 for (t,c),a in zip(props,rec['transforms']):draw(transform(a,t),c)
 for k,group in enumerate(rec['groups']):
  tris,cols=fx[k]
  for r in np.asarray(group).reshape(-1,16):
   a=r[:12].reshape(3,4);draw(tris@a[:,:3].T+a[:,3],cols*r[12:15],emissive=k==3)
 im=Image.fromarray(frame);ImageDraw.Draw(im).text((10,10),f"Actual reference geometry | {'14 m' if kind is None else g['names'][kind]} | {rec['time']:.2f}s",fill='white');return im
def nearest(time):return min(records,key=lambda r:abs(r['time']-time))
series=[nearest(t) for t in [.13,.25,.37,1.35]]
sheet=Image.new('RGB',(W,4*H));
for i,r in enumerate(series):sheet.paste(render(r), (0,i*H))
sheet.save(dest/'game.jpg',quality=90)
# Independent close panels, identical scene and camera for each material across time.
ww,hh=390,225;close=Image.new('RGB',(ww*4,hh*5));
for k in range(5):
 for i,r in enumerate(series):close.paste(render(r,k).resize((ww,hh)),(i*ww,k*hh))
close.save(dest/'close.jpg',quality=91)
# ordered sampled actual frames, no new simulation or interpolation
frames=[render(records[i]).resize((650,375)) for i in range(0,len(records),5)]
frames[0].save(dest/'motion.gif',save_all=True,append_images=frames[1:],duration=167,loop=0)

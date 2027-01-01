"""CPU diagnostic of actual recorded wet vertex texture and drip positions.
No shader/Forward+ claim; z-buffered geometry, interpolated actual texture bytes."""
import argparse,base64,json,pathlib,math
import numpy as np
from PIL import Image,ImageDraw
P=argparse.ArgumentParser();P.add_argument("record");P.add_argument("output")
P.add_argument("--size",type=int,default=768);P.add_argument("--close",action="store_true")
P.add_argument("--start",type=int,default=0);P.add_argument("--stride",type=int,default=1);P.add_argument("--limit",type=int,default=0)
args=P.parse_args();path=pathlib.Path(args.output);path.mkdir(exist_ok=True,parents=True)
with open(args.record) as f:
 hdr=json.loads(next(f));frames=[]
 for line in f:
  try:frames.append(json.loads(line))
  except ValueError:pass
points=np.asarray(hdr["points"],np.float32).reshape(-1,3)
tris=np.asarray(hdr["tri"],np.int32).reshape(-1,3)
normal=np.asarray(hdr["normals"],np.float32).reshape(-1,3);tags=np.asarray(hdr["tags"])
w=args.size;h=round(w*9/16)
def unit(a):return a/max(np.linalg.norm(a),1e-9)
pos=np.array([3.1,3.65,3.9] if args.close else hdr["camera"]);look=np.array(hdr["target"])
f=unit(look-pos);r=unit(np.cross(f,[0,1,0]));u=np.cross(r,f);cam=np.array([r,u,f])
def project(v):
 q=(v-pos)@cam.T;s=h/(2*math.tan(math.radians(20)))
 return np.column_stack((w/2+q[:,0]/np.maximum(q[:,2],.1)*s,h/2-q[:,1]/np.maximum(q[:,2],.1)*s,q[:,2]))
screen=project(points)
light=.67+.33*np.maximum(0,normal@unit([.4,.8,.35]))
def smooth(x,a,b):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
# Native shader's artist formula at the recorded world positions; not actual GPU lighting.
def render(row):
 rgb=np.zeros((h,w,3),np.float32);rgb[:]=[.23,.29,.35];zbuffer=np.full((h,w),1e8,np.float32)
 # Floor plane actual fixture at y=-.08.
 plane=np.array([[-7,-.08,-7],[-7,-.08,7],[7,-.08,7],[7,-.08,-7]],np.float32)
 floor=project(plane);image=Image.fromarray((rgb*255).astype("uint8"));d=ImageDraw.Draw(image)
 if np.all(floor[:,2]>.1):d.polygon([tuple(x[:2]) for x in floor],fill=(71,68,61))
 else:d.rectangle((0,0,w,h),fill=(71,68,61))
 rgb=np.asarray(image,np.float32)/255.
 wet=np.frombuffer(base64.b64decode(row["wet"]),np.uint8).reshape(-1,4)[:len(points)]/255.
 for i,ids in enumerate(tris):
  q=screen[ids]
  if q[:,2].min()<=.1:continue
  xmin=max(0,int(np.floor(q[:,0].min())));xmax=min(w-1,int(np.ceil(q[:,0].max())))
  ymin=max(0,int(np.floor(q[:,1].min())));ymax=min(h-1,int(np.ceil(q[:,1].max())))
  if xmax<xmin or ymax<ymin:continue
  a,b,c=q[:,:2];v=b-a;t=c-a;den=v[0]*t[1]-v[1]*t[0]
  if abs(den)<1e-7:continue
  yy,xx=np.mgrid[ymin:ymax+1,xmin:xmax+1].astype(np.float32);xx+=.5;yy+=.5
  vx=xx-a[0];vy=yy-a[1]
  u0=(vx*t[1]-vy*t[0])/den;u1=(v[0]*vy-v[1]*vx)/den
  inside=(u0>=-1e-5)&(u1>=-1e-5)&(u0+u1<=1.00001)
  bary=np.stack([1-u0-u1,u0,u1],axis=-1)/q[:,2]
  z=1./np.sum(bary,axis=-1);bary*=z[...,None]
  old=zbuffer[ymin:ymax+1,xmin:xmax+1];mask=inside&(z<old)
  if not np.any(mask):continue
  ww=bary@wet[ids];p=bary@points[ids]
  grain=.5+.5*np.sin(p[...,0]*37+np.sin(p[...,2]*29))*np.sin(p[...,2]*23+p[...,1]*11)
  alpha=smooth(ww[...,3]+(grain-.5)*.035,.045,.23)*(.18+.5*ww[...,3])
  color=ww[...,:3]*(.52+.41*ww[...,3,None])
  stone=np.array([.38,.35,.30] if tags[i] else [.46,.43,.37])*light[i]
  shaded=stone*(1-alpha[...,None])+color*alpha[...,None]
  rgb[ymin:ymax+1,xmin:xmax+1][mask]=shaded[mask]
  old[mask]=z[mask]
 # Actual worker/reference-selected in-flight parcels and visual sizes.
 drops=np.array(row["drops"]).reshape(-1,7)
 for a in drops:
  q=project(a[:3][None,:])[0]
  if q[2]<=.1:continue
  radius=max(.65,a[3]*h/(2*math.tan(math.radians(20))*q[2]))
  xmin=max(0,int(q[0]-radius));xmax=min(w-1,int(q[0]+radius+1));ymin=max(0,int(q[1]-radius));ymax=min(h-1,int(q[1]+radius+1))
  if xmax<xmin or ymax<ymin:continue
  yy,xx=np.mgrid[ymin:ymax+1,xmin:xmax+1]
  mask=((xx-q[0])**2+(yy-q[1])**2<radius**2)&(q[2]<zbuffer[ymin:ymax+1,xmin:xmax+1])
  rgb[ymin:ymax+1,xmin:xmax+1][mask]=a[4:7]*.82+.15
 im=Image.fromarray(np.clip(rgb*255,0,255).astype("uint8"))
 d=ImageDraw.Draw(im);d.rectangle((0,0,w,25),fill=(21,27,32));d.text((9,5),f"Actual Godot wet buffer | {'close' if args.close else '14 m'} | {row['tick']/30:.2f} s | {len(drops)} drops",fill="white")
 return im
chosen=frames[args.start::args.stride]
if args.limit:chosen=chosen[:args.limit]
for j,row in enumerate(chosen):render(row).save(path/f"{j:04d}.jpg",quality=93)
print("ACTUAL_CPU_FILM",len(chosen))

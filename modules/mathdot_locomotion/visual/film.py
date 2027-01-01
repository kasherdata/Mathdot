#!/usr/bin/env python3
"""CPU film of the actual Godot demo's recorded mesh, skin binds and evaluated poses.
No animation is generated here. Original mesh geometry, no renderer/shadow claim.
Requires numpy, Pillow, ffmpeg (for MP4)."""
import argparse,json,pathlib,subprocess
import numpy as np
from PIL import Image,ImageDraw,ImageFont
P=argparse.ArgumentParser();P.add_argument('prefix');P.add_argument('out');P.add_argument('--close',action='store_true');P.add_argument('--stride',type=int,default=1);P.add_argument('--angles',action='store_true');P.add_argument('--size',type=int,default=640);args=P.parse_args()
out=pathlib.Path(args.out);out.mkdir(parents=True,exist_ok=True)
actors=[]
for i in range(2):
 with open(f'{args.prefix}_{i}.jsonl') as f:
  data=[json.loads(x) for x in f]
 actors.append((data[0],data[1:]))
N=min(len(a[1]) for a in actors);W=args.size;H=round(W*9/16)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',max(11,W//60))
def mat(t):
 a=np.array(t,dtype=float); M=np.eye(4);M[:3,:3]=a[:3].T;M[:3,3]=a[3];return M
def vertices(meta,frame):
 poses=[mat(p) for p in frame['poses']];sk=mat(frame['sk'])
 binds=[sk@poses[b['bone']]@mat(b['matrix']) for b in meta['binds']]
 for s in meta['surfaces']:
  v=np.column_stack([np.array(s['v']),np.ones(len(s['v']))]);b=np.array(s['b']).reshape(-1,4)
  w=np.array(s['w']).reshape(-1,4)
  x=np.einsum('nijk,nk,ni->nj',np.array(binds)[b],v,w)[:,:3]
  yield x,np.array(s['i']).reshape(-1,3),np.array(s['color'])
def camera(frames,close):
 # At 14 m and close uses exact demo camera position convention (+Z, +Y);
 # recompute with both actors midpoint because camera record may precede update.
 p=(np.array(frames[0]['actor'][3])+np.array(frames[1]['actor'][3]))/2
 if 'transition' in args.prefix: p=np.zeros(3)
 eye=p+np.array([0,2,5.3] if close else [0,4,13.4])
 aim=p+np.array([0,.9,0])
 if args.angles:eye=p+np.array([5,2,2.3] if close else [12.7,4,4.5])
 z=(eye-aim);z/=np.linalg.norm(z);x=np.cross([0,1,0],z);x/=np.linalg.norm(x);y=np.cross(z,x)
 return eye,np.array([x,y,z])
def render(k):
 fs=[a[1][k] for a in actors];eye,basis=camera(fs,args.close)
 f=H/(2*np.tan(np.deg2rad(40)/2))
 def project(positions):
  q=(positions-eye)@basis.T;z=-q[:,2]
  return np.column_stack([W/2+f*q[:,0]/z,H/2-f*q[:,1]/z,z])
 # ground from perspective projection using analytical rays
 yy,xx=np.mgrid[:H,:W]
 rays=basis[0]*(xx[:,:,None]+.5-W/2)/f + basis[1]*(H/2-yy[:,:,None]-.5)/f -basis[2]
 distance=(-.025-eye[1])/rays[:,:,1]
 points=eye+distance[:,:,None]*rays
 grid=(np.minimum(np.abs(points[:,:,0]-np.round(points[:,:,0])),np.abs(points[:,:,2]-np.round(points[:,:,2])))<.018)&(distance>0)
 bg=np.empty((H,W,3),dtype=np.uint8);bg[:]=[39,48,58];ground=distance>0
 bg[ground]=[98,106,109];bg[grid]=[80,89,92]
 depth=np.where(ground,distance,np.inf)
 sun=np.array([-.55,.8,.5]);sun/=np.linalg.norm(sun)
 for (meta,_),frame in zip(actors,fs):
  for verts,tri,base in vertices(meta,frame):
   xy=project(verts)
   for ids in tri:
    a,b,c=xy[ids]
    if min(a[2],b[2],c[2])<=.001:continue
    lo=np.maximum(np.floor(np.min([a[:2],b[:2],c[:2]],axis=0)).astype(int),0);hi=np.minimum(np.ceil(np.max([a[:2],b[:2],c[:2]],axis=0)).astype(int),[W-1,H-1])
    if np.any(lo>hi):continue
    xl,yl=lo;xh,yh=hi;Y,X=np.mgrid[yl:yh+1,xl:xh+1];X=X+.5;Y=Y+.5
    v0=b[:2]-a[:2];v1=c[:2]-a[:2];den=v0[0]*v1[1]-v0[1]*v1[0]
    if abs(den)<1e-10:continue
    u=((X-a[0])*v1[1]-(Y-a[1])*v1[0])/den;v=(v0[0]*(Y-a[1])-v0[1]*(X-a[0]))/den
    mask=(u>=0)&(v>=0)&(u+v<=1)
    zz=1/((1-u-v)/a[2]+u/b[2]+v/c[2])
    dst=depth[yl:yh+1,xl:xh+1];mask&=zz<dst
    if not np.any(mask):continue
    va,vb,vc=verts[ids];normal=np.cross(vb-va,vc-va);normal/=max(np.linalg.norm(normal),1e-10)
    if np.dot(normal,eye-va)<0:normal=-normal
    intensity=.45+.72*max(0,np.dot(sun,normal))
    color=np.clip(base*intensity*255,0,255).astype(np.uint8)
    dst[mask]=zz[mask];bg[yl:yh+1,xl:xh+1][mask]=color
 im=Image.fromarray(bg);d=ImageDraw.Draw(im)
 labels=['Ordinary','Locomotion'] if 'match' not in args.prefix else ['Path (matching off)','Matching on']
 for i,frame in enumerate(fs):
  origin=project(np.array([np.array(frame['actor'][3])+[0,2.0,0]]))[0]
  d.text((int(origin[0]),max(3,int(origin[1])-18)),labels[i],font=font,fill='white',anchor='mt')
  if frame.get('mask',0) and i==1:
   for j,t in enumerate(frame.get('targets',[])):
    if frame['mask']&(1<<j):
     x,y,z=project(np.array([t]))[0];col='red' if frame.get('bad',0)&(1<<j) else '#3fffa5';r=max(2,W//180)
     d.ellipse((x-r,y-r,x+r,y+r),outline=col,width=2)
 d.rectangle((0,H-22,W,H),fill=(22,26,30));d.text((6,H-20),f'Actual poses / CPU film | {fs[1]["t"]:.3f}s | {fs[1].get("name","")} | frame {k}',font=font,fill='white')
 return im
for j,k in enumerate(range(0,N,args.stride)):render(k).save(out/f'{j:04d}.png')
print('Rendered',j+1,'of',N,'actual frames')

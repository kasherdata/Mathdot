"""Film actual Godot pose capture, not Godot rendering. Opaque CPU projection using
recorded texture vertices and actual close skeleton transforms. Public photo is not embedded."""
import argparse,json,math,pathlib
import numpy as np
from PIL import Image,ImageDraw
P=argparse.ArgumentParser()
P.add_argument("record");P.add_argument("output");P.add_argument("--close",action="store_true");P.add_argument("--stride",type=int,default=1);P.add_argument("--limit",type=int,default=0)
P.add_argument("--wide",action="store_true");P.add_argument("--size",type=int,default=768);P.add_argument("--start",type=int,default=0)
args=P.parse_args()
path=pathlib.Path(args.output);path.mkdir(parents=True,exist_ok=True)
with open(args.record) as f:
 header=json.loads(next(f)); frames=[]
 for line in f:
  try:frames.append(json.loads(line))
  except ValueError:pass
atlas=np.asarray(header["atlas"],np.float32).reshape(-1,header["nv"],3)
tris=np.asarray(header["indices"],np.int32).reshape(-1,3)
cols=np.asarray(header["colors"],np.float32).reshape(-1,3)
base=np.asarray(header["base"],np.float32).reshape(-1,3)
bones=np.asarray(header["bone"],np.int32)
w=args.size;h=round(w*9/16)
def unit(a):
 return a/max(np.linalg.norm(a),1e-9)
def camera(pos,look):
 f=unit(look-pos);r=unit(np.cross(f,[0,1,0]));u=np.cross(r,f)
 return np.array([r,u,f])
def project(v,origin,cam):
 q=(v-origin)@cam.T
 scale=h/(2*math.tan(math.radians(20)))
 return np.column_stack((w/2+q[:,0]/np.maximum(q[:,2],.1)*scale,h/2-q[:,1]/np.maximum(q[:,2],.1)*scale,q[:,2]))
def far_vertices(buf,t,idx):
 b=buf[idx];phase=b[16];action=int(b[17]);style=b[17]%1;speed=b[18]
 cat=3 if action==3 else 4 if action==4 else 2 if action==2 else 1 if speed<.01 else 0
 ff=header["frames"]
 if cat in (1,2,3):phase=(phase+t*.25)%1
 k=phase*ff;j=int(k)%ff;s=k%1
 v=atlas[cat*ff+j]*(1-s)+atlas[cat*ff+(j+1)%ff]*s
 if cat==0:v=atlas[ff]*(1-speed)+v*speed
 v=v.copy();v[((bones==14)&(style<=.45))|((bones==15)&(style>=.33))]=[0,1.1,0]
 return v@np.array([b[0:3],b[4:7],b[8:11]]).T+np.array([b[3],b[7],b[11]])
def render(row,close):
 buf=np.asarray(row["buffer"],np.float32).reshape(-1,20);ss=np.asarray(row["snapshot"]).reshape(-1,12)
 near={int(x[0]):x for x in row.get("near",[])}
 hero=np.array([row["hero"][0],0,row["hero"][1]])
 if close:
  candidates=[i for i,x in near.items() if x[1]>.5]
  idx=min(candidates,key=lambda i:np.linalg.norm(ss[i,:2]-hero[[0,2]])) if candidates else int(np.argmin(np.linalg.norm(ss[:,:2]-hero[[0,2]],axis=1)))
  look=np.array([ss[idx,0],.84,ss[idx,1]])
  pos=look+np.array([3,2.1,3.1])
 elif args.wide:pos=np.array([0,54,30]);look=np.array([0,0,0])
 else:pos=np.array(row["camera"]);look=hero+np.array([0,.8,0])
 cam=camera(pos,look);im=Image.new("RGB",(w,h),(87,104,124));d=ImageDraw.Draw(im)
 floor=project(np.array([[-18,0,-18],[-18,0,18],[18,0,18],[18,0,-18]]),pos,cam)
 if np.all(floor[:,2]>.1):d.polygon([tuple(x[:2]) for x in floor],fill=(140,129,109))
 else:d.rectangle((0,0,w,h),fill=(136,126,110))
 # Diagnostic grid at the actual demo floor height, no decorative invented characters.
 for a in range(-16,17,2):
  for verts in ([[a,-.01,-16],[a,-.01,16]],[[-16,-.01,a],[16,-.01,a]]):
   q=project(np.array(verts),pos,cam)
   if np.all(q[:,2]>.2):d.line([tuple(x[:2]) for x in q],fill=(120,112,100),width=1)
 actors=[]
 for i in range(len(buf)):
  center=np.array([ss[i,0],.8,ss[i,1]])
  proj=project(center[None,:],pos,cam)[0]
  if proj[2]<.5 or proj[0]<-130 or proj[0]>w+130 or proj[1]<-140 or proj[1]>h+140:continue
  if i in near and near[i][1]>.5:
   trans=np.asarray(near[i][2:],np.float32).reshape(-1,12);mat=trans[bones,:9].reshape(-1,3,3);v=np.einsum("nij,nj->ni",mat.transpose(0,2,1),base)+trans[bones,9:]
  else:v=far_vertices(buf,row["time"],i)
  q=project(v,pos,cam)
  if np.max(q[:,2])<.1:continue
  # Global depth sorted triangle painter; diagnostic material/shading only.
  vv=v[tris];normal=np.cross(vv[:,1]-vv[:,0],vv[:,2]-vv[:,0]);normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-8)
  light=.68+.32*np.abs(normal@unit([.4,.8,.3]))
  color=np.clip(cols[tris[:,0]]*buf[i,12:15]*light[:,None]*255,0,255).astype(np.uint8)
  for j in np.argsort(-q[tris,2].mean(axis=1)):
   qq=q[tris[j]]
   if np.min(qq[:,2])<=.1:continue
   actors.append((qq[:,2].mean(),qq[:,:2],tuple(color[j].tolist())))
 for dep,q,col in sorted(actors,key=lambda v:-v[0]):
  d.polygon([tuple(x) for x in q],fill=col)
 d.rectangle((0,0,w,25),fill=(25,32,41));d.text((9,6),f"Actual CPU-film | {'wide diagnostic' if args.wide else 'close' if close else '14 m'} | {row['time']:.2f} s | {len(buf)} walkers",fill="white")
 return im
selected=frames[args.start::args.stride]
if args.limit:selected=selected[:args.limit]
for j,row in enumerate(selected):render(row,args.close).save(path/f"{j:04d}.jpg",quality=90)
print("CPU_FILM",len(selected),"frames from actual Godot snapshots")

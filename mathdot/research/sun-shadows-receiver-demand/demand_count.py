#!/usr/bin/env python3
"""Synthetic receiver-only page demand. No rasterizer, no engine, no GPU.
Coordinates: metres, y up, camera looking +z with downward pitch.
Requires NumPy. Deliberately conservative one-page ring and coarse parents.
This does not certify shadow quality or count offscreen caster raster work.
"""
import numpy as np,math,collections,json
W,H=1920,1080; aspect=W/H; tan=math.tan(math.radians(25)); P=128;s0=.005
e=math.radians(35);az=math.radians(45)
sun=np.array([math.cos(e)*math.cos(az),math.sin(e),math.cos(e)*math.sin(az)])
lx=np.cross([0,1,0],sun);lx/=np.linalg.norm(lx);ly=np.cross(sun,lx);L=np.stack((lx,ly))
def calc(kind,pan=0):
 pitch=math.radians(45 if kind=='gameplay14' else 5);h=14*math.sin(pitch) if kind=='gameplay14' else 2.0
 f=np.array([0,-math.sin(pitch),math.cos(pitch)]);u=np.array([0,math.cos(pitch),math.sin(pitch)]);r=np.array([1,0,0]);o=np.array([pan,h,0])
 dx=2*tan*aspect*r/W;dy=-2*tan*u/H;sx=((np.arange(W)+.5)/W*2-1)*tan*aspect
 total=collections.Counter(); keys=set(); unresolved=0; hits=0; label_counts=collections.Counter()
 for y in range(0,H,30):
  sy=(1-(np.arange(y,min(y+30,H))+.5)/H*2)*tan
  D=f[None,None,:]+sx[None,:,None]*r[None,None,:]+sy[:,None,None]*u[None,None,:]
  Ts=np.full(D.shape[:-1],np.inf); normals=np.zeros(D.shape);labels=np.full(D.shape[:-1],-1)
  planes=[(np.array([0,1.,0]),0,None,0)]
  if kind=='wide':planes += [(np.array([0,0,1.]),1.5,(-1.0,-.25,.8,3.0),1),(np.array([0,0,1.]),80,(-12,12,0,18),2)]
  for n,b,box,l in planes:
   den=D@n
   with np.errstate(divide='ignore',invalid='ignore'):T=(b-o@n)/den; pos=o+T[...,None]*D
   good=(T>=.1)&(T<=100)&(T<Ts)
   if box is not None:good &= (pos[...,0]>=box[0])&(pos[...,0]<=box[1])&(pos[...,1]>=box[2])&(pos[...,1]<=box[3])
   Ts[good]=T[good]; normals[good]=n;labels[good]=l
  good=np.isfinite(Ts);d=D[good];N=normals[good];T=Ts[good];nD=(N*d).sum(1);pos=o+T[:,None]*d
  px=T[:,None]*(dx-d*((N@dx)/nD)[:,None]);py=T[:,None]*(dy-d*((N@dy)/nD)[:,None])
  jx=px@L.T;jy=py@L.T
  aa=(jx*jx).sum(1);bb=(jy*jy).sum(1);ab=(jx*jy).sum(1)
  sigma=np.sqrt(np.maximum(0,(aa+bb-np.sqrt((aa-bb)**2+4*ab**2))/2))
  unresolved+=int((sigma<s0).sum());hits+=len(T)
  level=np.clip(np.floor(np.log2(np.maximum(sigma,s0)/s0)).astype(int),0,8);scale=(P*s0*2.**level)
  uv=pos@L.T;tile=np.floor(uv/scale[:,None]).astype(np.int64)
  keys.update(map(tuple,np.unique(np.stack((level,tile[:,0],tile[:,1]),axis=1),axis=0)))
  total.update(level.tolist());label_counts.update(labels[good].tolist())
 ring={(l,x+i,y+j) for l,x,y in keys for i in [-1,0,1] for j in [-1,0,1]}
 full=set(ring)
 for l,x,y in ring:
  for L0 in range(l+1,9):
   x//=2;y//=2;full.add((L0,x,y))
 return hits,unresolved,keys,ring,full,total,label_counts
def summary(kind,pan=False):
 a=calc(kind);b=calc(kind,.5) if pan else None
 return {"scene":kind,"finest_texel_m":s0,"hits":a[0],"below_finest":a[1],
 "label_hits":{int(k):v for k,v in a[6].items()},"level_pixels":{int(k):v for k,v in a[5].items()},
 "visible_pages":len(a[2]),"one_page_ring":len(a[3]),"ring_and_parents":len(a[4]),
 "pages_by_level":{int(k):v for k,v in collections.Counter(k[0] for k in a[4]).items()},
 "pan_new_pages":len(b[4]-a[4]) if b else None,"pan_total_pages":len(b[4]) if b else None,
 "d16_one_raw_MiB":len(a[4])*(132**2)*2/1024**2,
 "d16_two_raw_MiB":len(a[4])*(132**2)*4/1024**2}
def pssm_texels_mm(splits):
 out=[]
 for lo,hi in zip(splits[:-1],splits[1:]):
  radius=math.sqrt((hi*tan*aspect)**2+(hi*tan)**2+((hi-lo)/2)**2)*2048/2046
  out.append(2000*radius/2048)
 return out
if __name__=="__main__":
 default=[.1,.1+.1*99.9,.1+.2*99.9,.1+.5*99.9,100.]
 tuned=[.1]+[.7*.1*(100/.1)**(i/4)+.3*(.1+99.9*i/4) for i in range(1,4)]+[100.]
 print(json.dumps({"hard_sun_pssm_default_splits_m":default,"hard_sun_pssm_default_texels_mm":pssm_texels_mm(default),"tuned_lambda_0p7_splits_m":tuned,"tuned_lambda_0p7_texels_mm":pssm_texels_mm(tuned)},sort_keys=True),flush=True)
 for s0 in (.005,.00125):
  for kind in ("gameplay14","wide"):
   print(json.dumps(summary(kind,pan=s0==.005),sort_keys=True),flush=True)

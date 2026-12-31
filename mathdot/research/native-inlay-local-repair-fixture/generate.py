"""Standalone author-side native Godot inlay fixture data generator.
Exact prior source mesh and local repair; public pinned meshoptimizer wrapper.
Produces local scratch assets only, no engine or user project modification."""
import os,sys,json,ctypes as C,hashlib,struct
import numpy as np
from PIL import Image
from author_v3 import build,grid,meshopt,local_repair,field,shape,height,macro,B
ROOT=os.path.dirname(__file__);OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True)
mo=C.CDLL(sys.argv[2] if len(sys.argv)>2 else ROOT+'/meshopt.so');mo.simplify.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_float)];mo.simplify.restype=C.c_size_t
EXPECTED=[('afeddbfa04a50370dc7939902cee4b0c46d6ec192a394dadacd33e93a28bb970','b8d5d58f73e7c0ddbd38ff0b9adb4cf4b793330664cfea20171968c0a984e434'),('2f4f53a060304327704fdf4f11eee177d47e3b47a7e5fba955ea92640f6a8131','26bd2274e51a4833998f1c198810ed73679c390d22e086a8799b53bec27097ea')]
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-30)
def encode(mesh,m,mode):
 v,t=mesh;ids=np.unique(t);idx=np.full(len(v),-1,np.int32);idx[ids]=np.arange(len(ids));tri=idx[t].astype('<u4');v=v[ids]
 assert np.array_equal(ids[:len(B)],np.arange(len(B)))
 uv=(v[:,:2]+1)*.5;n=v[:,3:].astype(float);T=norm(np.stack([np.ones(len(n)),np.zeros(len(n)),-n[:,0]/n[:,2]],axis=1))
 tangent=np.concatenate([T,np.ones((len(T),1))],axis=1)
 data=np.concatenate([v,uv,tangent],axis=1).astype('<f4')
 path=f'{OUT}/{m}-{mode}.meshbin'
 with open(path,'wb') as f:f.write(struct.pack('<4sIIII',b'INLY',1,len(v),len(tri)*3,len(B)));f.write(data.tobytes());f.write(tri.tobytes())
 return {'mode':mode,'vertices':len(v),'indices':len(tri)*3,'triangles':len(tri),'source_bytes':os.path.getsize(path),'source_sha256':hashlib.sha256(open(path,'rb').read()).hexdigest(),'position_sha256':hashlib.sha256(np.ascontiguousarray(data[:,:3]).tobytes()).hexdigest(),'index_sha256':hashlib.sha256(tri.tobytes()).hexdigest()}
def hsh(x,y,s):
 x=np.asarray(x,np.int64).astype(np.uint32);y=np.asarray(y,np.int64).astype(np.uint32)
 with np.errstate(over='ignore'):
  h=x*np.uint32(0x9e3779b1)^y*np.uint32(0x85ebca77)^np.uint32(s)
  h^=h>>np.uint32(16);h*=np.uint32(0x7feb352d);h^=h>>np.uint32(15);h*=np.uint32(0x846ca68b);h^=h>>np.uint32(16)
 return (h&np.uint32(0xffffff)).astype(float)/16777215
def noise(x,y,f,s):
 x=x*f;y=y*f;i=np.floor(x);j=np.floor(y);u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
 return (1-v)*((1-u)*hsh(i,j,s)+u*hsh(i+1,j,s))+v*((1-u)*hsh(i,j+1,s)+u*hsh(i+1,j+1,s))
def srgb(x):return np.where(x<=.0031308,12.92*x,1.055*np.maximum(x,0)**(1/2.4)-.055)
def save(x,path):Image.fromarray(np.uint8(np.clip(x*255+.5,0,255))).save(path)
def texture(m):
 n=1024;v=(np.arange(n)+.5)*2/n-1;x,y=np.meshgrid(v,v);f=field(x,y,m)
 a=noise(x,y,31,912);b=noise(x,y,127,311)
 col=np.array([.106,.139,.177])+(.25*a+.15*b)[...,None]*(np.array([.057,.076,.102])-np.array([.106,.139,.177]))
 rough=.28+.14*a;metal=np.full_like(x,.96)
 mask=f<.026;col[mask]=np.array([.20,.16,.10])+(.38+.35*a[mask])[...,None]*(np.array([.052,.058,.069])-np.array([.20,.16,.10]));rough[mask]=.42+.15*b[mask];metal[mask]=.88
 mask=f<.011;col[mask]=np.array([.87,.58,.14])+(.27*a[mask]+.10*b[mask])[...,None]*(np.array([.71,.37,.09])-np.array([.87,.58,.14]));rough[mask]=.19+.12*a[mask];metal[mask]=.96
 # tangent-space authored full relief normal relative to analytic macro basis,
 # y increments with UV V and PNG row. Native vertex tangents use + handedness.
 step=2/512
 dx=(height(x+step,y,m)-height(x-step,y,m))/(2*step);dy=(height(x,y+step,m)-height(x,y-step,m))/(2*step)
 N=norm(np.stack([-dx,-dy,np.ones_like(x)],axis=-1));base=norm(np.stack([.09*x,.09*y,np.ones_like(x)],axis=-1));tan=norm(np.stack([np.ones_like(x),np.zeros_like(x),-.09*x],axis=-1));binorm=np.cross(base,tan)
 normal=np.stack([np.sum(N*tan,axis=-1),np.sum(N*binorm,axis=-1),np.sum(N*base,axis=-1)],axis=-1)*.5+.5
 save(srgb(col),f'{OUT}/{m}-albedo.png');save(rough,f'{OUT}/{m}-roughness.png');save(metal,f'{OUT}/{m}-metallic.png');save(normal,f'{OUT}/{m}-normal.png');save((shape(f)+.012)/.013,f'{OUT}/{m}-height.png')
 return {k:{'bytes':os.path.getsize(f'{OUT}/{m}-{k}.png'),'sha256':hashlib.sha256(open(f'{OUT}/{m}-{k}.png','rb').read()).hexdigest(),'width':n,'height':n} for k in ['albedo','roughness','metallic','normal','height']}
rows=[]
for m,target,un in [(0,65138,182),(1,62412,178)]:
 fine=build(grid(512),m);native,a=meshopt(fine,target,m,mo);local,b=local_repair(native);assert b['unresolved']==0
 assert hashlib.sha256(native[1].tobytes()).hexdigest()==EXPECTED[m][0] and hashlib.sha256(local[1].tobytes()).hexdigest()==EXPECTED[m][1]
 modes={'fine':fine,'raw':native,'repair':local,'uniform':build(grid(un),m),'macro':build(grid(96),m,0)}
 rows.append({'motif':m,'source_exact_prior_native_and_repair_index_hash':list(EXPECTED[m]),'repair':b,'meshes':[encode(mesh,m,k) for k,mesh in modes.items()],'textures':texture(m)})
 print(m,[(x['mode'],x['vertices'],x['triangles']) for x in rows[-1]['meshes']],flush=True)
json.dump(rows,open(OUT+'/manifest.json','w'),indent=2)

"""Native multi-chart authored radial relief fixture source generator."""
import os,sys,json,ctypes as C,hashlib,struct
import numpy as np
from PIL import Image
from author_v2 import chart,seam_bank,N,R,Z,field,profile,h,normal,simplify,local_repair,intcoords,cross
ROOT=os.path.dirname(__file__);OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True)
mo=C.CDLL(sys.argv[2] if len(sys.argv)>2 else ROOT+'/meshopt.so');mo.simplify.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_float)];mo.simplify.restype=C.c_size_t
FINE=[76588700936376965660672,76649642431734897180672]
LOW=[[(12,1588915772215443849216),(7,85490182621888512),(7,786046581975044063232),(6,31148638304128598016)],[(14,386393569529692160),(18,635984907201413120),(15,5552107520),(12,155964743071825920)]]
HIGH=[[(4,636753841050465533952),(0,393398808821753446400),(0,655479159197506109440),(1,408978255913515089920)],[(6,219561355518483169280),(4,424678244615251918848),(3,424561099376095395840),(8,469945065623895998464)]]
def sha(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-30)
def encode(mesh,m,mode,k,n):
 v,t,b=mesh;ids=np.unique(t);idx=np.full(len(v),-1,np.int32);idx[ids]=np.arange(len(ids));tri=idx[t].astype('<u4')
 grid=np.arange((n+1)**2).reshape(n+1,n+1)
 left=idx[grid[:,0]].astype('<u4');right=idx[grid[:,-1]].astype('<u4');border=idx[b].astype('<u4');assert np.min(np.concatenate([idx[b],idx[grid[:,0]],idx[grid[:,-1]]]))>=0
 vv=v[ids];p=vv[:,:3].astype(float);rad=norm(np.column_stack([p[:,0],p[:,1],np.zeros(len(p))]));tang=np.column_stack([-rad[:,1],rad[:,0],np.zeros(len(p))]);ns=vv[:,3:6].astype(float)
 T=norm(tang-(np.sum(ns*tang,axis=1)/np.maximum(np.sum(ns*rad,axis=1),1e-30))[:,None]*rad)
 tangent=np.concatenate([T,np.ones((len(T),1))],1)
 # UV U follows native chart winding in physical angle; canonical wrap at seam3.
 u=np.arctan2(p[:,1],p[:,0]);center=k*np.pi/2;u=u+2*np.pi*np.round((center-u)/(2*np.pi));u=(u+np.pi/4)/(2*np.pi)
 u[left]=(k/4);u[right]=(k+1)/4
 uv=np.stack([u,(p[:,2]+Z)/(2*Z)],1)
 data=np.concatenate([vv[:,:6],uv,tangent,vv[:,6:10]],axis=1).astype('<f4')
 path=f'{OUT}/{m}-{mode}-{k}.meshbin'
 with open(path,'wb') as f:
  f.write(struct.pack('<4sIIIII',b'COLM',1,len(vv),len(tri)*3,n,len(border)));f.write(data.tobytes());f.write(tri.tobytes());f.write(border.tobytes());f.write(left.tobytes());f.write(right.tobytes())
 return {'mode':mode,'chart':k,'n':n,'vertices':len(vv),'triangles':len(tri),'source_bytes':os.path.getsize(path),'source_sha256':hashlib.sha256(open(path,'rb').read()).hexdigest(),'full_source_vertex_sha256':sha(v),'full_source_index_sha256':sha(t),'compacted_source_index_sha256':sha(tri),'compacted_source_attribute_sha256':sha(data)}
def hsh(x,y,s):
 x=np.asarray(x,np.int64).astype(np.uint32);y=np.asarray(y,np.int64).astype(np.uint32)
 with np.errstate(over='ignore'):
  h=x*np.uint32(0x9e3779b1)^y*np.uint32(0x85ebca77)^np.uint32(s);h^=h>>np.uint32(16);h*=np.uint32(0x7feb352d);h^=h>>np.uint32(15);h*=np.uint32(0x846ca68b);h^=h>>np.uint32(16)
 return (h&np.uint32(0xffffff)).astype(float)/16777215
def noise(x,y,f,s):
 x=x*f;y=y*f;i=np.floor(x);j=np.floor(y);u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
 return (1-v)*((1-u)*hsh(i,j,s)+u*hsh(i+1,j,s))+v*((1-u)*hsh(i,j+1,s)+u*hsh(i+1,j+1,s))
def srgb(x):return np.where(x<=.0031308,12.92*x,1.055*np.maximum(x,0)**(1/2.4)-.055)
def save(x,path):Image.fromarray(np.uint8(np.clip(x*255+.5,0,255))).save(path)
def texture(m):
 w,h0=2048,1024;u=(np.arange(w)+.5)/w*2*np.pi-np.pi/4;z=(np.arange(h0)+.5)/h0*2*Z-Z;th,z=np.meshgrid(u,z);f=field(th,z,m);r=R+profile(f);x=r*np.cos(th);y=r*np.sin(th)
 a=noise(x+y*.7,z,31,912);b=noise(y-x*.6,z,127,311)
 col=np.array([.106,.139,.177])+(.25*a+.15*b)[...,None]*(np.array([.057,.076,.102])-np.array([.106,.139,.177]));rough=.28+.14*a;metal=np.full_like(x,.96)
 mask=f<.026;col[mask]=np.array([.20,.16,.10])+(.38+.35*a[mask])[...,None]*(np.array([.052,.058,.069])-np.array([.20,.16,.10]));rough[mask]=.42+.15*b[mask];metal[mask]=.88
 mask=f<.011;col[mask]=np.array([.87,.58,.14])+(.27*a[mask]+.10*b[mask])[...,None]*(np.array([.71,.37,.09])-np.array([.87,.58,.14]));rough[mask]=.19+.12*a[mask];metal[mask]=.96
 n=normal(th,z,m);nr=n[:,:,0]*np.cos(th)+n[:,:,1]*np.sin(th);nt=-n[:,:,0]*np.sin(th)+n[:,:,1]*np.cos(th)
 normalmap=np.stack([nt,n[:,:,2],nr],axis=-1)*.5+.5
 save(srgb(col),f'{OUT}/{m}-albedo.png');save(rough,f'{OUT}/{m}-roughness.png');save(metal,f'{OUT}/{m}-metallic.png');save(normalmap,f'{OUT}/{m}-normal.png');save((profile(f)+.012)/.013,f'{OUT}/{m}-height.png')
 return {k:{'bytes':os.path.getsize(f'{OUT}/{m}-{k}.png'),'sha256':hashlib.sha256(open(f'{OUT}/{m}-{k}.png','rb').read()).hexdigest(),'width':w,'height':h0} for k in ['albedo','roughness','metallic','normal','height']}
rows=[]
for m in range(2):
 seams=seam_bank(m,N);ms=seam_bank(m,64,0);rec=[]
 for k in range(4):
  fine=chart(k,m,N,seams=seams);q,exp=intcoords(fine[0],k);assert exp==31
  assert min(cross(q,*x) for x in fine[1])==FINE[m]
  rec.append(encode(fine,m,'fine',k,N));rec.append(encode(chart(k,m,64,0,ms),m,'macro',k,64))
  for name,target,expect in [('low',16384,LOW[m][k]),('high',24576,HIGH[m][k])]:
   raw,err=simplify(fine,target,mo);repaired,rep=local_repair(raw,k);assert rep['flips']==expect[0] and not rep['unresolved'] and min(cross(q,*x) for x in repaired[1])==expect[1]
   # independent repeat at same source/library; prior archive had exact audit/counts,
   # not source index hashes, so record actual repeated exact hash now.
   raw2,_=simplify(fine,target,mo);repair2,rep2=local_repair(raw2,k)
   assert np.array_equal(raw[1],raw2[1]) and np.array_equal(repaired[1],repair2[1]) and rep==rep2
   a=encode(raw,m,'raw-'+name,k,N);b=encode(repaired,m,'repair-'+name,k,N);a['source_replay_index_exact']=True;b['source_replay_index_exact']=True;b['prior_min_homogeneous_exact']=str(expect[1]);b['repair']=rep;rec.extend([a,b])
  print('generated',m,k,flush=True)
 rows.append({'motif':m,'meshes':rec,'textures':texture(m)})
json.dump(rows,open(OUT+'/manifest.json','w'),indent=2)

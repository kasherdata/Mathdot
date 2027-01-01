import numpy as np,json,struct,itertools
from pathlib import Path
from scipy.spatial.transform import Rotation,Slerp
rng=np.random.default_rng(0x883d11)
out=Path('glbs');out.mkdir(exist_ok=True)
def rot(axis,deg):
 a=np.array(axis,dtype=float);a/=np.linalg.norm(a);return Rotation.from_rotvec(a*np.deg2rad(deg)).as_matrix()
def mat(t,R,s):
 M=np.eye(4);M[:3,:3]=R@np.diag(s);M[:3,3]=t;return M
def joints(t,r,s):
 M=[mat(t[i],r[i],s[i]) for i in range(3)]
 return np.array([M[0],M[0]@M[1],M[0]@M[1]@M[2]])
def canonical(R,s):
 signs=np.sign(s);assert np.all(signs!=0)
 sig=np.prod(signs);D=np.diag(signs/sig);assert np.linalg.det(D)>0
 return R@D,sig*np.abs(s)
def glb(path,P,weights,joint_ids,rest_t,rest_r,rest_s,IBM,anim,placement,times=None):
 buf=bytearray();views=[];access=[]
 def acc(data,ctype,typ,target=None,minmax=False):
  nonlocal buf
  arr=np.asarray(data);arr=np.asarray(arr,dtype={5126:'<f4',5123:'<u2'}[ctype])
  while len(buf)%4:buf.append(0)
  off=len(buf);raw=arr.tobytes();buf+=raw
  v={'buffer':0,'byteOffset':off,'byteLength':len(raw)}
  if target:v['target']=target
  views.append(v);a={'bufferView':len(views)-1,'componentType':ctype,'count':len(arr),'type':typ}
  if minmax:a.update(min=np.min(arr,axis=0).tolist() if arr.ndim>1 else [float(np.min(arr))],max=np.max(arr,axis=0).tolist() if arr.ndim>1 else [float(np.max(arr))])
  access.append(a);return len(access)-1
 pos=acc(P,5126,'VEC3',34962,True)
 normals=acc(np.tile([0,0,1],(len(P),1)),5126,'VEC3',34962)
 uv=acc(np.column_stack([np.arange(len(P))/(len(P)-1),np.tile([0,.3,.7],len(P)//3)]),5126,'VEC2',34962)
 jo=acc(joint_ids,5123,'VEC4',34962);we=acc(weights,5126,'VEC4',34962)
 ind=acc(np.arange(len(P)),5123,'SCALAR',34963)
 ib=acc(np.array(IBM).transpose(0,2,1).reshape(-1,16),5126,'MAT4')
 nodes=[{'name':'Placement','translation':placement.tolist(),'children':[1,4]}]
 for i in range(3):
  n={'name':f'Bone{i}','translation':rest_t[i].tolist(),'rotation':Rotation.from_matrix(rest_r[i]).as_quat().tolist(),'scale':rest_s[i].tolist()}
  if i<2:n['children']=[i+2]
  nodes.append(n)
 nodes.append({'name':'SkinMesh','mesh':0,'skin':0})
 j={'asset':{'version':'2.0','generator':'Mathdot synthetic rig QA'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':nodes,'meshes':[{'primitives':[{'attributes':{'POSITION':pos,'NORMAL':normals,'TEXCOORD_0':uv,'JOINTS_0':jo,'WEIGHTS_0':we},'indices':ind,'mode':4}]}],'skins':[{'joints':[1,2,3],'skeleton':1,'inverseBindMatrices':ib}]}
 if anim:
  time=acc(np.array([0.,.5,1.] if times is None else times),5126,'SCALAR',minmax=True);sam=[];ch=[]
  for bone,kind,values in anim:
   ai=acc(values,5126,'VEC4' if kind=='rotation' else 'VEC3')
   sam.append({'input':time,'output':ai,'interpolation':'LINEAR'});ch.append({'sampler':len(sam)-1,'target':{'node':bone+1,'path':kind}})
  j['animations']=[{'name':'Motion','samplers':sam,'channels':ch}]
 j.update(buffers=[{'byteLength':len(buf)}],bufferViews=views,accessors=access)
 js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);buf+=b'\0'*((-len(buf))%4)
 raw=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(buf))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(buf),0x004E4942)+buf
 path.write_bytes(raw)


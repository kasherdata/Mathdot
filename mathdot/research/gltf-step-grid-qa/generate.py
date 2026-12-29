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
def glb(path,P,weights,joint_ids,rest_t,rest_r,rest_s,IBM,anim,placement):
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
  sam=[];ch=[]
  for bone,kind,knots,interp,values in anim:
   time=acc(knots,5126,'SCALAR',minmax=True)
   ai=acc(values,5126,'VEC4' if kind=='rotation' else 'VEC3')
   sam.append({'input':time,'output':ai,'interpolation':interp});ch.append({'sampler':len(sam)-1,'target':{'node':bone+1,'path':kind}})
  j['animations']=[{'name':'Motion','samplers':sam,'channels':ch}]
 j.update(buffers=[{'byteLength':len(buf)}],bufferViews=views,accessors=access)
 js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);buf+=b'\0'*((-len(buf))%4)
 raw=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(buf))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(buf),0x004E4942)+buf
 path.write_bytes(raw)
# 24 distinct vertices, non-degenerate triangles with authored bind weights.
P=[]
for k in range(8):
 c=np.array([.023+k*.028,.012*np.sin(k),.008*np.cos(k)])
 P.extend([c,c+[.014,.006,.002],c+[.003,.02,.005]])
P=np.array(P);joint_ids=np.tile([0,1,2,0],(len(P),1));weights=np.zeros((len(P),4))
for i in range(len(P)):
 if i%4==0:weights[i,i//4%3]=1
 elif i%4==1:weights[i,:3]=1/3
 elif i%4==2:weights[i,:2]=[32767/65535,32768/65535]
 else:weights[i,1:3]=[32768/65535,32767/65535]
# glTF unused joint values zero.
joint_ids=np.where(weights>0,joint_ids,0)
rest_t=np.array([[.012,.02,-.01],[.11,.015,.008],[.10,-.008,.02]])
rest_r=np.array([rot([0,1,0],13),rot([1,1,.5],24),rot([0,0,1],-18)])
base_s=np.array([[1.05,.95,1.02],[1,1,1],[1,1,1]])
times=np.array([0,.125,.25,.375,.5,.625,.75,.875,1.])
rot_keys=np.array([rest_r[1],rest_r[1]@rot([.3,.8,1],53),rest_r[1]@rot([.3,.8,1],-38)])
base_s[:]=1;cases=[];Jrest=joints(rest_t,rest_r,base_s);IBM=np.linalg.inv(Jrest)
K0=np.array([0.,.25,.5,1.]);K1=np.array([0.,.253,.61,1.],dtype=np.float32).astype(float);K2=np.array([0.,.253,.257,1.],dtype=np.float32).astype(float)
# Avoid exact non-binary comparisons and test both sides of all authored and resampled knots.
sample=sorted(set([0.,.125,.2,.9,1.]+[float(x+d) for K in [K0,K1,K2] for x in K[1:-1] for d in [-.00005,.00005]]+[float(x+d) for x in [.25,.258333333,.266666667,.275,.283333333,.3,.5,.608333333,.616666667,.633333333] for d in [-.00005,.00005]]))
for tag,K in [('aligned',K0),('offgrid',K1),('narrow_pulse',K2)]:
 delta=np.array([[0,0,0],[.06,.01,-.02],[-.03,.025,.01],[0,0,0]])
 if tag=='narrow_pulse':delta[2]=0
 V=rest_t[1]+delta;reference=[]
 for t in sample:
  a=rest_t.copy();a[1]=V[np.searchsorted(K,t,side='right')-1];reference.append(joints(a,rest_r,base_s))
 for fps in [30,60,120]:
  name=f'{tag}_{fps}';glb(out/(name+'.glb'),P,weights,joint_ids,rest_t,rest_r,base_s,IBM,[(1,'translation',K,'STEP',V)],np.zeros(3))
  cases.append({'name':name,'shape':tag,'reference':np.array(reference).tolist(),'rest':Jrest.tolist(),'ibm':IBM.tolist(),'fps':fps,'knots':K.tolist(),'values':V.tolist()})
Path('fixture.json').write_text(json.dumps({'rows':cases,'p':P.tolist(),'weights':weights.tolist(),'joints':joint_ids.tolist(),'times':sample},separators=(',',':')))
print('GLBs',len(cases),'times',len(sample))

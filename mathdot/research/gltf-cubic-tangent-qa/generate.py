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
# Positive scale and ordinary local coordinates; no signed/far issues.
base_s[:]=1
K=np.array([0.,.25,1.]); sample=np.array([0,.05,.1,.125,.2,.25,.3,.4,.5,.6,.7,.75,.8,.9,1.]); dense=np.arange(121)/120; sample=np.array(sorted(set(sample.tolist()+[(k+.5)/120 for k in [0,1,5,11,18,28,31,45,52,68,77,95,105,117,119]])))
cases=[]
def f32(x): return np.array(x,dtype=np.float32).astype(float)
def hval(k,V,t,kind):
 if t<=k[0]: z=V[0,1]
 elif t>=k[-1]: z=V[-1,1]
 else:
  i=np.searchsorted(k,t,side='right')-1;dt=k[i+1]-k[i];u=(t-k[i])/dt
  # Independent polynomial in Bernstein form after derivative-to-control conversion.
  a=V[i,1];b=a+dt*V[i,2]/3;d=V[i+1,1];c=d-dt*V[i+1,0]/3
  z=(1-u)**3*a+3*(1-u)**2*u*b+3*(1-u)*u*u*c+u**3*d
 if kind=='rotation':z=z/np.linalg.norm(z)
 return z
# Companion transform ensures a valid animation even if the target track vanishes.
comp_t=np.array([rest_t[0],rest_t[0]+[.006,0,0],rest_t[0]+[.012,0,0]])
root_rest=rest_t.copy();root_rest[0]=f32(root_rest[0]);rest_t=f32(rest_t)
rr=rest_r.copy();s0=f32(base_s);q0=f32(Rotation.from_matrix(rr[1]).as_quat());q0/=np.linalg.norm(q0)
# Native rest source is float32 normalized quaternion; independent matrix source agrees.
rr[1]=Rotation.from_quat(q0).as_matrix();Jrest=joints(rest_t,rr,s0);IBM=np.linalg.inv(Jrest)
for kind in ['translation','scale','rotation']:
 base=rest_t[1] if kind=='translation' else (s0[1] if kind=='scale' else q0)
 for shape in ['constant','closed','ease','curved']:
  V=np.zeros((3,3,len(base)));V[:,1]=base
  if kind=='rotation':
   if shape in ['ease','curved']: V[:,1]=Rotation.from_matrix(np.array([rr[1],rr[1]@rot([0,0,1],65),rr[1]@rot([0,1,0],-42)])).as_quat()
   if shape in ['closed','curved']:
    for i in range(3):
     q=V[i,1];z=np.array([.5,1.,-.2,.1]);z-=q*np.dot(q,z);V[i,0]=(.6-i*.1)*z;V[i,2]=(1.1-i*.3)*z
  elif kind=='translation':
   if shape in ['ease','curved']:V[:,1]+=np.array([[0,0,0],[.04,.025,-.015],[-.025,.01,.03]])
   if shape in ['closed','curved']:V[:,0]=[[0,0,0],[-.5,.3,.1],[.2,-.4,.1]];V[:,2]=[[.7,.4,-.2],[.1,-.55,.3],[0,0,0]]
  else:
   if shape in ['ease','curved']:V[:,1]+=np.array([[0,0,0],[.2,-.1,.12],[-.12,.15,-.1]])
   if shape in ['closed','curved']:V[:,0]=[[0,0,0],[-.8,.4,.1],[.4,-.3,.2]];V[:,2]=[[.9,.6,-.1],[.3,-.8,.2],[0,0,0]]
  V=f32(V);vals=np.array([hval(K,V,t,kind) for t in sample]);assert kind!='scale' or np.min(vals)>.6
  reference=[]
  for t,v in zip(sample,vals):
   a=rest_t.copy();b=rr.copy();c=s0.copy();a[0]=[np.interp(t,K,comp_t[:,i]) for i in range(3)]
   if kind=='translation':a[1]=v
   elif kind=='scale':c[1]=v
   else:b[1]=Rotation.from_quat(v).as_matrix()
   reference.append(joints(a,b,c))
  for variant in ['cubic','linear_dense','linear_knots']:
   kn=K if variant!='linear_dense' else dense
   interp='CUBICSPLINE' if variant=='cubic' else 'LINEAR'
   vv=V.reshape((-1,len(base))) if variant=='cubic' else np.array([hval(K,V,t,kind) for t in kn])
   name=f'{kind}_{shape}_{variant}'
   glb(out/(name+'.glb'),P,weights,joint_ids,rest_t,rr,s0,IBM,[(0,'translation',K,'LINEAR',comp_t),(1,kind,kn,interp,vv)],np.zeros(3))
   cases.append({'name':name,'kind':kind,'shape':shape,'variant':variant,'reference':np.array(reference).tolist(),'rest':Jrest.tolist(),'ibm':IBM.tolist(),'fps':120})
Path('fixture.json').write_text(json.dumps({'rows':cases,'p':P.tolist(),'weights':weights.tolist(),'joints':joint_ids.tolist(),'times':sample.tolist()},separators=(',',':')))
print('GLBs',len(cases))

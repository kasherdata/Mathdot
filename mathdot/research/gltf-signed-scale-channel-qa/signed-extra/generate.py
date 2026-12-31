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
  time=acc(np.array([0.,.5,1.]),5126,'SCALAR',minmax=True);sam=[];ch=[]
  for bone,kind,values in anim:
   ai=acc(values,5126,'VEC4' if kind=='rotation' else 'VEC3')
   sam.append({'input':time,'output':ai,'interpolation':'LINEAR'});ch.append({'sampler':len(sam)-1,'target':{'node':bone+1,'path':kind}})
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
rest_r=np.array([rot([.3,1,.2],-37),rot([.2,-.7,1],78),rot([.1,1,.4],41)])
base_s=np.array([[1.35,.65,1.2],[1,1,1],[.85,1.22,.91]])
times=np.array([0,.125,.25,.375,.5,.625,.75,.875,1.])
rot_keys=np.array([rest_r[1],rest_r[1]@rot([.7,-.2,.5],113),rest_r[1]@rot([.7,-.2,.5],-69)])
cases=[]
def evaluate(t0,r0,s0,rotation,scale,translation=None):
 out=[]
 for ti in times:
  t=t0.copy();r=r0.copy();s=s0.copy()
  if rotation is not None:r[1]=Slerp([0,.5,1],Rotation.from_matrix(rotation))([ti]).as_matrix()[0]
  if scale is not None:s[1]=np.array([np.interp(ti,[0,.5,1],scale[:,i]) for i in range(3)])
  if translation is not None:t[0]=np.array([np.interp(ti,[0,.5,1],translation[:,i]) for i in range(3)])
  out.append(joints(t,r,s))
 return np.array(out)
patterns=[(np.array(sign)*[1.2,.7,1.3]).tolist() for sign in itertools.product([1,-1],repeat=3)]
for f,signed in enumerate(patterns):
 s0=base_s.copy();s0[1]=signed
 Jrest=joints(rest_t,rest_r,s0);IBM=np.linalg.inv(Jrest)
 scale_keys=np.array([s0[1],s0[1]*[1.12,.9,1.05],s0[1]*[.92,1.1,.95]])
 for mode in ['rotation','scale','both']:
  rk=rot_keys if mode in ['rotation','both'] else None;sk=scale_keys if mode in ['scale','both'] else None
  ref=evaluate(rest_t,rest_r,s0,rk,sk)
  for variant in ['original','paired','canonical']:
   rr=rest_r.copy();ss=s0.copy();ra=rk;sa=sk
   if variant=='paired':
    if ra is None:ra=np.tile(rest_r[1],(3,1,1))
    if sa is None:sa=np.tile(s0[1],(3,1))
   if variant=='canonical':
    rr[1],ss[1]=canonical(rr[1],ss[1])
    if ra is not None:ra=np.array([canonical(x,s0[1])[0] for x in ra])
    if sa is not None:sa=np.array([canonical(rest_r[1],x)[1] for x in sa])
   equiv=evaluate(rest_t,rr,ss,ra,sa)
   assert np.max(abs(equiv-ref))<1e-12
   anim=[]
   if ra is not None:anim.append((1,'rotation',Rotation.from_matrix(ra).as_quat()))
   if sa is not None:anim.append((1,'scale',sa))
   name=f'signed{f}_{mode}_{variant}';glb(out/(name+'.glb'),P,weights,joint_ids,rest_t,rr,ss,IBM,anim,np.zeros(3))
   cases.append({'name':name,'kind':'signed','pattern':f,'mode':mode,'variant':variant,'reference':ref.tolist(),'rest':Jrest.tolist(),'ibm':IBM.tolist(),'offset':[0,0,0]})
# Separate far-origin precision, all signed-scale positive.
for offset in []:
 T=np.array([offset,-.5*offset,.25*offset]);s0=base_s.copy();s0[1]=[1.15,.95,1.07]
 Jrest=joints(rest_t,rest_r,s0);IBM=np.linalg.inv(Jrest)
 move=np.array([rest_t[0],rest_t[0]+[.0085,-.0063,.0041],rest_t[0]+[-.0047,.0031,.0094]])
 Jref=evaluate(rest_t,rest_r,s0,rot_keys,None,move)
 TW=np.eye(4);TW[:3,3]=T
 for variant in ['local','world']:
  tt=rest_t.copy();Q=P.copy();ib=IBM.copy();tr=move.copy();placement=T.copy()
  if variant=='world':
   tt[0]+=T;Q+=T;ib=IBM@np.linalg.inv(TW);tr+=T;placement=np.zeros(3)
  anim=[(0,'translation',tr),(1,'rotation',Rotation.from_matrix(rot_keys).as_quat())]
  name=f'far{int(offset)}_{variant}';glb(out/(name+'.glb'),Q,weights,joint_ids,tt,rest_r,s0,ib,anim,placement)
  # Check exact authored-space world and local equivalence in binary64 before serialization.
  Jw=TW@Jref
  a=np.einsum('pbik,bkj,vj->pvbi',Jw,IBM,np.column_stack([P,np.ones(len(P))]))
  b=np.einsum('pbik,bkj,vj->pvbi',Jw,ib,np.column_stack([Q,np.ones(len(P))]))
  assert np.max(abs(a-b))<5e-7
  cases.append({'name':name,'kind':'far','variant':variant,'reference':Jref.tolist(),'rest':Jrest.tolist(),'ibm':IBM.tolist(),'offset':T.tolist()})
Path('fixture.json').write_text(json.dumps({'rows':cases,'p':P.tolist(),'weights':weights.tolist(),'joints':joint_ids.tolist(),'times':times.tolist()},separators=(',',':')))
print('GLBs',len(cases))

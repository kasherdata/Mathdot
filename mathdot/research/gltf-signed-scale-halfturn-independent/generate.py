import numpy as np,json
from pathlib import Path
from scipy.spatial.transform import Rotation,Slerp
from glb_helper import glb,rot,joints
pairs=json.load(open('pairs.json'))
# Ordinary non-half-turn controls with same reflected hierarchy.
for i in range(4):
 q0=np.array(pairs[i]['q0']);q1=(Rotation.from_quat(q0)*Rotation.from_rotvec(np.array([.4,-.5,.7])/np.linalg.norm([.4,-.5,.7])*np.deg2rad(113))).as_quat()
 D=Rotation.from_matrix(np.diag([1.,-1.,-1.]))
 pairs.append(dict(q0=q0.tolist(),q1=q1.tolist(),ap=(Rotation.from_quat(q0)*D).as_quat().tolist(),bp=(Rotation.from_quat(q1)*D).as_quat().tolist()))
P=[]
for k in range(8):
 c=np.array([.023+k*.028,.012*np.sin(k),.008*np.cos(k)])
 P.extend([c,c+[.014,.006,.002],c+[.003,.02,.005]])
P=np.array(P);ids=np.tile([0,1,2,0],(len(P),1));weights=np.zeros((len(P),4))
for i in range(len(P)):
 if i%4==0:weights[i,i//4%3]=1
 elif i%4==1:weights[i,:3]=1/3
 elif i%4==2:weights[i,:2]=[32767/65535,32768/65535]
 else:weights[i,1:3]=[32768/65535,32767/65535]
ids=np.where(weights>0,ids,0)
t=np.array([[.012,.02,-.01],[.11,.015,.008],[.10,-.008,.02]])
s=np.array([[-1.35,.65,1.2],[1.2,-.7,-1.3],[.85,-1.22,.91]])
times=[0,.125,.25,.375,.5,.625,.75,.875,1.]
rows=[]
for i,p in enumerate(pairs):
 q=np.array([p['q0'],p['q1'],p['q1']])
 qp=np.array([p['ap'],p['bp'],p['bp']])
 # Reference is actual stored binary32 quaternion keys, normalized in binary64.
 # Their dyadic dot product has the same sign under exact signed permutation.
 qf=q.astype(np.float32).astype(float);qpf=qp.astype(np.float32).astype(float)
 assert np.array_equal(qpf,np.stack([qf[:,3],qf[:,2],-qf[:,1],-qf[:,0]],axis=1))
 r=np.array([rot([.3,1,.2],-37),Rotation.from_quat(q[0]).as_matrix(),rot([.1,1,.4],41)])
 IBM=np.linalg.inv(joints(t,r,s))
 rr=[];ss=[]
 for a,b in zip(r,s):
  sg=np.sign(b);sig=np.prod(sg);D=np.diag(sg/sig);rr.append(a@D);ss.append(sig*abs(b))
 rr=np.array(rr);ss=np.array(ss)
 assert np.max(abs(joints(t,r,s)-joints(t,rr,ss)))<1e-14
 qr=Rotation.from_quat(qf);qpr=Rotation.from_quat(qpf)
 # Reference global pose from represented original quats. Same exact arc as canonical matrices.
 R=Slerp([0,.5,1],qr)(times).as_matrix();RP=Slerp([0,.5,1],qpr)(times).as_matrix()
 assert np.max(abs(R*s[1][None,None,:]-RP*ss[1][None,None,:]))<1e-10
 refs=[]
 for rotmat in R:
  r0=r.copy();r0[1]=rotmat;refs.append(joints(t,r0,s))
 for variant in ['original','paired','canonical']:
  name=f'pair{i:02d}_{variant}'
  if variant=='canonical':
   anim=[(1,'rotation',qp)];rest_r=rr;rest_s=ss
  else:
   anim=[(1,'rotation',q)]
   if variant=='paired':anim.append((1,'scale',np.tile(s[1],(3,1))))
   rest_r=r;rest_s=s
  glb(Path('glbs')/(name+'.glb'),P,weights,ids,t,rest_r,rest_s,IBM,anim,np.zeros(3))
  rows.append(dict(name=name,pair=i,kind='near' if i<12 else 'ordinary',variant=variant,reference=np.array(refs).tolist(),dot64=float(np.dot(qf[0],qf[1]))))
Path('fixture.json').write_text(json.dumps(dict(rows=rows,times=times,p=P.tolist(),weights=weights.tolist(),joints=ids.tolist()),separators=(',',':')))
print('synthetic GLBs',len(rows))

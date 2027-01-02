import pathlib,sys,json, numpy as np
assert len(sys.argv)==5, 'usage: audit_static.py BASE MID SEED OUTPUT_DIR'
base,mid,seed,out=map(pathlib.Path,sys.argv[1:])
sys.path.insert(0,str((mid/'native-linked-firststep/actual-result').resolve()))
from importlib import import_module
a=import_module('audit-signed-resource-id')
fixture=json.loads(a.read(base/'fixture-4.json',a.SHA_FIX))
X,_,_=a.packet(a.read(seed/'neutral-input-f64le.bin',a.SHA_SEED),3)
b=np.frombuffer(a.read(seed/'holder-bounds-f64le.bin',a.SHA_BOUNDS),dtype='<f8')
t=np.array(fixture['tets']);faces=np.array(fixture['boundary']);cp=np.array(fixture['cap'])
mask=np.zeros(len(X),bool);mask[cp]=True;free=np.ones(X.shape,bool);free[cp,2]=False
Dm=np.transpose(X[t[:,1:]]-X[t[:,0,None]],(0,2,1));vi=np.linalg.det(Dm)/6;inv=np.linalg.inv(Dm)
grad=np.concatenate((-inv.sum(axis=1)[:,None,:],inv),axis=1)
mass=np.zeros(len(X));np.add.at(mass,t.ravel(),np.repeat(vi*a.RHO/4,4))
B=np.zeros((len(X),len(X)))
for f in faces[np.all(mask[faces],axis=1)]:
 area=.5*np.linalg.norm(np.cross(X[f[1]]-X[f[0]],X[f[2]]-X[f[0]]))
 B[np.ix_(f,f)]+=a.MU/a.R*area/12*(np.eye(3)+1.)
frames=[];results=[]
for path in sorted(out.glob('*.bin')):
 anchor,theta=path.stem[2:].split('-',1);anchor=int(anchor)/10;theta=int(theta)
 (q,)=a.packet(path.read_bytes(),1)
 a.bounds(X,q,cp,np.flatnonzero(~mask),b,(float(np.float32(-1.08*a.R)),0.,.25,.25))
 assert (q[:,0]<1.08*a.R).all()
 F=np.transpose(q[t[:,1:]]-q[t[:,0,None]],(0,2,1))@inv;J=np.linalg.det(F)
 P=a.MU*F+(a.LAM*np.log(J)-a.MU)[:,None,None]*np.linalg.inv(F).transpose(0,2,1)
 r=np.zeros_like(X); np.add.at(r,t.ravel(),np.einsum('tia,tna,t->tni',P,grad,vi).reshape(-1,3))
 r[:,:2]+=anchor*B@(q-X)[:,:2]
 rad=np.deg2rad(theta);dg=np.array([0.,9.81*(1-np.cos(rad)),9.81*np.sin(rad)])
 r-=mass[:,None]*dg
 res=a.mx(r[free]);vol=float(vi@J/sum(vi))
 edges=np.unique(np.sort(faces[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0)
 stretch=float((np.linalg.norm(q[edges[:,1]]-q[edges[:,0]],axis=1)/np.linalg.norm(X[edges[:,1]]-X[edges[:,0]],axis=1)).max())
 assert res<a.TOL and J.min()>.05 and abs(vol-1)<.03 and stretch<1.4,(res,vol,J.min(),stretch)
 results.append(dict(anchor=anchor,theta=theta,residual_N=res,volume=vol,minJ=float(J.min()),stretch=stretch,sha=a.sha(path.read_bytes())))
 frames.append(dict(label=path.stem,positions=q.tolist()))
(out/'audit-static.json').write_text(json.dumps(results,indent=2)+'\n');(out/'frames.json').write_text(json.dumps(frames)); print(json.dumps(results,indent=2))

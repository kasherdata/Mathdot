import numpy as np,json
import advanced as A
import overlay as O
from witness import *
R=A.R
CONFIG={
 'cutout':("6-shift2-alphaTrue-('vq', 2, 'joint', 32, 4, 2)",False),
 'wood_floor-atlas128':("6-shift2-alphaFalse-('vq', 2, 'joint', 64, 4, 2)",False),
 'wood_floor-crop256':("8-shift2-alphaFalse-('vq', 4, 'product3', 16, 4, 2)",True),
 'denim_fabric-atlas128':("6-shift2-alphaFalse-('vq', 2, 'joint', 64, 4, 2)",True),
 'fabric_leather_01-atlas128':("8-shift1-alphaFalse-('vq', 4, 'product3', 16, 4, 2)",True)}
def aniso(M,uv,lod,angle,ratio,N,shift=0):
 d=np.stack((np.cos(angle),np.sin(angle)),-1);width=(2.0**lod*ratio/N)[:,None]
 acc=np.zeros((len(uv),9))
 for t in (np.arange(8)+.5)/8-.5:acc+=R.tri(M,uv+t*d*width,np.maximum(lod-shift,0))
 return acc/8
def motion(M,uv,lod,move,shift=0):
 q0=R.tri(M,uv,np.maximum(lod-shift,0));q1=R.tri(M,uv+move,np.maximum(lod-shift,0))
 return np.stack([R.shade(q1,p)-R.shade(q0,p) for p in R.ANGLES_V])
def evaluate(name,source):
 key,patch=CONFIG[name];bs,shift,alpha,cfg=O.parse(key)
 M=R.chain(source);opaque=bool(np.all(source[:,:,8]==1));const=R.fmt(source[0,0])/255
 active=np.union1d(np.where(np.ptp(source.reshape(-1,9),axis=0)>1e-12)[0],np.where(abs(source[0,0]-const)>1e-12)[0]).tolist()
 B=[R.bc(a,opaque) for a in M];AST={bs:[R.astc(a,bs,opaque) for a in M] for bs in [4,6,8]}
 native={q:[R.astc(a,q,True) for a in M] for q in [4,6,8]} if alpha else AST
 Q,I=A.candidate(M,native[bs][shift:],active,cfg,shift,alpha);bytes=I['bytes']
 if patch:
  Q,J=O.patch(M,Q,[v[0] for v in B[1:]],native,active,const,opaque,alpha);bytes+=J['patch_bytes']
  assert Q is not None
 methods={'codec':(Q,0,bytes),'BC-full':([x[0] for x in B],0,sum(x[1] for x in B)),'BC-half':([x[0] for x in B[1:]],1,sum(x[1] for x in B[1:])),'ASTC4':([x[0] for x in AST[4]],0,sum(x[1] for x in AST[4])),'ASTC6':([x[0] for x in AST[6]],0,sum(x[1] for x in AST[6])),'ASTC8':([x[0] for x in AST[8]],0,sum(x[1] for x in AST[8]))}
 rng=np.random.default_rng(97731);uv=rng.random((2048,2));lod=rng.uniform(0,2,len(uv));angle=rng.uniform(0,2*np.pi,len(uv));N=len(source)
 target={r:aniso(M,uv,lod,angle,r,N) for r in [4,8]};move=.17/N*np.stack((np.cos(angle),np.sin(angle)),-1);mot=motion(M,uv,lod,move)
 out={}
 for k,(V,sh,b) in methods.items():
  v={'bytes':b}
  for r in [4,8]:v[f'aniso{r}']=R.metrics(target[r],aniso(V,uv,lod,angle,r,N,sh),R.ANGLES_V)
  e=motion(V,uv,lod,move,sh)-mot;v['motion_delta_rmse']=float(np.sqrt(np.mean(e**2)));v['motion_delta_p99']=float(np.percentile(abs(e),99))
  out[k]=v
 return out
if __name__=='__main__':
 out={}
 for name,s in R.fixtures():
  if name not in CONFIG:continue
  out[name]=evaluate(name,s);print(name,[(m,v['bytes'],round(v['aniso4']['shade'],6),round(v['aniso8']['shade'],6),round(v['motion_delta_rmse'],6)) for m,v in out[name].items()],flush=True)
  print('ROW='+json.dumps({name:out[name]}),flush=True)
 print('RESULTS='+json.dumps(out))

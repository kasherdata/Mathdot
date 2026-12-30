import numpy as np,json
from microdetail_corrected import *
def actual_sampled_metrics(A,chain,shift=0):
 rng=np.random.default_rng(177);uv=rng.random((2048,2));lod=rng.uniform(0,3,len(uv));angle=rng.uniform(0,2*np.pi,len(uv));d=np.stack((np.cos(angle),np.sin(angle)),-1);M=R.chain(A);Q=chain
 aa=R.tri(M,uv,lod);bb=R.tri(Q,uv,np.maximum(lod-shift,0))
 result={'trilinear_distribution':shade_stats(aa,bb),'trilinear_point':R.metrics(aa,bb,R.ANGLES_V)}
 for ratio in [4,8]:
  x=np.zeros_like(aa);y=np.zeros_like(bb);width=(2**lod*ratio/N)[:,None]
  for t in (np.arange(8)+.5)/8-.5:
   x+=R.tri(M,uv+t*d*width,lod)/8;y+=R.tri(Q,uv+t*d*width,np.maximum(lod-shift,0))/8
  result[f'aniso{ratio}_distribution']=shade_stats(x,y);result[f'aniso{ratio}_normal_std']=float(np.std(R.norm(y)[:,:2]))
 move=.17/N*d;A1=R.tri(M,uv+move,lod);B1=R.tri(Q,uv+move,np.maximum(lod-shift,0));v=[];z=[]
 for phi in R.ANGLES_V:v.append(R.shade(A1,phi)-R.shade(aa,phi));z.append(R.shade(B1,phi)-R.shade(bb,phi))
 v=np.array(v);z=np.array(z);result['motion_delta_rms_ref']=float(np.sqrt(np.mean(v*v)));result['motion_delta_rms']=float(np.sqrt(np.mean(z*z)))
 return result

out={}
for asset in ['wood_floor','fabric_leather_01','denim_fabric','rock_04','ToyCar']:
 a=R.toy() if asset=='ToyCar' else R.public(asset);D={}
 for i,(x,y) in enumerate([(256,256),(768,768)]):
  A=a[y:y+128,x:x+128];M=R.chain(A);opaque=bool(np.all(A[:,:,8]==1));AST={b:[R.astc(q,b,opaque) for q in M] for b in [4,6,8]};act=np.where(np.ptp(A.reshape(-1,9),axis=0)>1e-12)[0].tolist()
  if not act:act=[0]
  V,I=ADV.candidate(M,AST[6][2:],act,('vq',4,'product3',16,4,2),shift=2,exact_alpha=False)
  Q={'low-direct-native':actual_sampled_metrics(A,[v[0] for v in AST[6][2:]],2),'prior-authored-codec':actual_sampled_metrics(A,V)}
  for b in [4,6,8]:Q[f'ASTC{b}-authored']=actual_sampled_metrics(A,[v[0] for v in AST[b]])
  D[str(i)]=Q
 out[asset]=D;print('ROW='+json.dumps({asset:D}),flush=True)
print('RESULTS='+json.dumps(out))

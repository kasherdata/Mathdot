import numpy as np,json,itertools
from scipy.ndimage import map_coordinates
from study import *
def run():
 for k in ['constant','varying','chip','shear','height','ornate','ornate_chip']:
  z=np.load(k+'.npz');P=z['P'];B=z['B'];F=z['F'];D=P-B;obs=z['k'];best=[]
  cache={}
  for j in range(3):
   for b in [8,10,12,14,16]:
    Q,q,s=qs(D[...,j],b);cache[j,b]=(Q,q,s)
  for bb in itertools.product([8,10,12,14,16],repeat=3):
   X=np.stack([cache[j,b][0]for j,b in enumerate(bb)],-1);a=metrics(P,B+X,F)
   if not a['eligible']:continue
   g=projection(B+X,obs)
   if g['projected_mu']<=.0625:continue
   z0=sizes([(cache[j,b][1],b)for j,b in enumerate(bb)],b''.join(cache[j,b][2].astype(np.float32).tobytes()for j,b in enumerate(bb)))
   best.append((bb,z0,a,g,B+X))
  if best:
   for name,score in [('channel_raw','raw'),('channel_zlib','zlib')]:
    bb,sz,a,g,Q=min(best,key=lambda x:x[1][score]);print(json.dumps(dict(kind=k,method=name,bits=bb,**sz,**a,**g)),flush=True);np.save(k+'.'+name+'.npy',Q)
  # Conventional lower-res maps upsampled bicubic for all real source tessellated vertices.
  for n in [32,64,96]:
   x=np.linspace(0,N,n+1);grid=np.meshgrid(x,x,indexing='ij');Q0=np.stack([map_coordinates(D[...,j],grid,order=3,mode='nearest')for j in range(3)],-1);Q1,sz=gridpack(Q0,16)
   x=np.linspace(0,n,N+1);grid=np.meshgrid(x,x,indexing='ij');Q=B+np.stack([map_coordinates(Q1[...,j],grid,order=3,mode='nearest')for j in range(3)],-1);a=metrics(P,Q,F);g=projection(Q,obs)
   print(json.dumps(dict(kind=k,method='vector_down'+str(n),**sz,**a,**g)),flush=True)
if __name__=='__main__':run()

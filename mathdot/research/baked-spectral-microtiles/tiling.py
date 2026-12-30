import numpy as np,json
import baked as B
M=B.M;R=B.R
def corr(x,y):
 a=x.reshape(-1,7);b=y.reshape(-1,7);a=a-a.mean(0);b=b-b.mean(0)
 return (np.mean(a*b,0)/np.maximum(a.std(0)*b.std(0),1e-12)).tolist()
out={}
for name,kind,bs,rank in [('wood_floor','spectral',4,True),('fabric_leather_01','spectral',4,True),('rock_04','exemplar',6,False)]:
 A=R.public(name);D=[M.residual(A[y:y+128,x:x+128]) for x,y in [(0,0),(512,0),(0,512),(512,512)]]
 F=B.spectral_field(D,32,count=128)[0] if kind=='spectral' else B.exemplar_field(D,32)
 T=B.tile_codec(F,bs,rank);y,x=np.mgrid[:128,:128];xy=np.stack((x,y),-1);Q0=B.unpack_shape(B.sample_tile(T['mips'][0],xy.reshape(-1,2)),T['matrix']).reshape(128,128,8)
 results={}
 for width in [4,8,16,32]:
  V,c=B.blend_tile(T,xy,32,width,631);rr={}
  for shift in [32,64,128]:
   S,_=B.blend_tile(T,xy+np.array([shift,0]),32,width,631);rr[str(shift)]=corr(V[:,:,:7],S[:,:,:7])
  rng=np.random.default_rng(7);p=np.stack((np.full(1024,32.),rng.uniform(-128,128,1024)),-1);h=1e-4
  a,_=B.blend_tile(T,p-np.array([h,0]),32,width,631);b,_=B.blend_tile(T,p+np.array([h,0]),32,width,631)
  results[str(width)]={'repeat_correlation':rr,'mean_samples':float(c.mean()),'seam_max_value_delta':float(np.max(abs(a-b))),'rms':np.sqrt(np.mean(V[:,:,:7]**2,axis=(0,1))).tolist(),'tile_rms':np.sqrt(np.mean(Q0[:,:,:7]**2,axis=(0,1))).tolist()}
 out[name]=results
print(json.dumps(out))

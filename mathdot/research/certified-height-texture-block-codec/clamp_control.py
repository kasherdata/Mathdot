"""Adversarial affine clamp control: valid R8 codes but un-clamped interpolation is wrong.
All four samples same block; guard must still refuse direct affine filter.
"""
import numpy as np,json,math
A=np.array([[1,65534],[65534,1]],dtype=np.int64)
base=int(A.min());step=math.ceil((int(A.max())-base)/255);Q=np.rint((A-base)/step).astype(np.uint8);p=base+Q.astype(np.int64)*step;D=np.clip(p,0,65535);flag=bool(np.any(p>65535));word=base|(step<<16)|(int(flag)<<25)
assert flag and ((word>>25)&1)==1
r=np.linspace(0,1,257);x,y=np.meshgrid(r,r);w=np.stack(((1-x)*(1-y),x*(1-y),(1-x)*y,x*y),-1)
exact=w@D.ravel();unclipped=np.clip(base+(w@Q.ravel())*step,0,65535);wrong=abs(exact-unclipped)
print(json.dumps({'base':base,'step':step,'codes':Q.tolist(),'unclamped_points':p.tolist(),'clamp_flag':flag,'queries':exact.size,'unguarded_max_error_counts':float(wrong.max()),'unguarded_nonzero_queries':int(np.sum(wrong>1e-12)),'guarded_fallback_error':0.0},indent=2))

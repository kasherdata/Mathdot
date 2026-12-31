from test import *
raw=np.arange(1,0x3c01,dtype=np.uint16).view(np.float16)
r=np.repeat(raw,9);a=np.tile(H([-1,-1,-1,0,0,0,1,1,1]),len(raw))
x=np.tile(H([0,2**-24,2**-14]*3),len(raw));y=H(np.zeros_like(x));z=H(np.ones_like(x))
ref=H(reference(r,a,x,y,z)).astype(D)
for name,q in [('float32_source',H(fp32_source(r,a,x,y,z)).astype(D)),('ratio',promoted_ratio(r,a,x,y,z))]:
 print(name,len(r),'invalid',np.sum(~np.isfinite(q)),'absolute max',np.max(abs(q-ref)),'nonmatch',np.sum(q!=ref),'maxrel',np.max(abs(q-ref)/np.maximum(ref,1e-7)))
 i=np.argmax(abs(q-ref));print('max_case',r[i],a[i],x[i],ref[i],q[i])
# explicit invalid domain: zero roughness disabled by current caller, all-zero H invalid, anisotropy outside [-1,1]
print('outside semantics hold: roughness=0 caller skips; zero H, nonfinite/out-of-range anisotropy must not define physical NDF.')

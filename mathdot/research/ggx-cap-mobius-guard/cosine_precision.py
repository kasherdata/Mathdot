import numpy as np
rng=np.random.default_rng(392)
def stable(a,c,cv,dtype=np.float64):
 a=np.asarray(a,dtype=dtype);c=np.asarray(c,dtype=dtype);v=np.asarray(cv,dtype=dtype);aa=a*a
 z=(c-v)+aa*(c+v);h=(v-c)+aa*(c+v);xx=dtype(2)*a*np.sqrt(np.maximum(dtype(0),(dtype(1)-c)*(dtype(1)+c)))
 W=np.hypot(z,xx);tail=dtype(2)*aa*np.maximum(dtype(0),(dtype(1)-v)*(dtype(1)+v))/(W*(W+abs(h)))
 return np.where(h>=0,tail,dtype(1)-tail)
n=200000
a=10**rng.uniform(-4,0,n)
cv=rng.uniform(-1,1,n);c=rng.uniform(-1,1,n)
# stress exact closeness and tiny cap angles
ii=np.arange(n//2);cv[ii]=np.cos(10**rng.uniform(-5,np.log10(np.pi),len(ii)));c[ii]=np.clip(cv[ii]+rng.uniform(-8,8,len(ii))*a[ii]*np.sqrt(1-cv[ii]**2),-1,1)
ii=np.arange(100);cv[ii]=np.resize([-1.,1.,0.,-1.,1.],100);c[ii]=np.resize([-1.,1.,-1.,1.,0.],100)
af=a.astype(np.float32);cf=c.astype(np.float32);vf=cv.astype(np.float32)
y=stable(af,cf,vf,np.float64);z=stable(af,cf,vf,np.float32)
exact=stable(a,c,cv,np.float64)
# naïve formula in F32 for comparison
aa=af*af;A=1+aa;B=1-aa;zz=A*cf-B*vf;h=A*vf-B*cf;W=np.hypot(zz,2*af*np.sqrt(np.maximum(0,1-cf*cf)));bad=.5*(1-h/W)
print('represented-cos 200k','stable max',np.max(abs(y-z)),'invalid stable',np.count_nonzero(~np.isfinite(z)), 'out-of-range',np.count_nonzero((z<0)|(z>1)),'naive max finite',np.nanmax(abs(y-bad)),'naive nonfinite',np.count_nonzero(~np.isfinite(bad)), 'naive out of range',np.count_nonzero((bad<0)|(bad>1)), 'input quantization max',np.max(abs(y-exact)), 'source angle cap near zero may disappear',np.count_nonzero((vf==1)&(cv<1)))

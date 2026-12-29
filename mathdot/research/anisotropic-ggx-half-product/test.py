import numpy as np
np.seterr(all='ignore')
H=np.float16;F=np.float32;D=np.float64
CAP=65504.
def params_half(r,a):
 r,a=H(r),H(a)
 alpha=H(r*r);aspect=H(np.sqrt(H(H(1)-H(a*H(.9)))))
 return H(alpha/aspect),H(alpha*aspect)
def source_half(r,a,x,y,z,ftz=False,clip=False):
 def p(x):
  x=H(x)
  if ftz:x=np.where(abs(x)<2**-14,H(0),x)
  return H(x)
 r,a,x,y,z=map(p,(r,a,x,y,z))
 alpha=p(r*r);aspect=p(np.sqrt(p(p(1)-p(a*p(.9)))))
 ax=p(alpha/aspect);ay=p(alpha*aspect);a2=p(ax*ay)
 v=np.array([p(ay*x),p(ax*y),p(a2*z)],dtype=F)
 v2=F(np.sum(F(v*v),axis=0))
 w=p(F(a2)/v2)
 d=p(p(p(a2*w)*w)*p(1/np.pi))
 return (np.minimum(d,H(CAP)) if clip else d).astype(D)
def reference(r,a,x,y,z,cap=True):
 alpha=D(r)**2;aspect=np.sqrt(1-D(a)*.9)
 ax,ay=alpha/aspect,alpha*aspect
 s=(D(x)/ax)**2+(D(y)/ay)**2+D(z)**2
 d=(1/s)**2/(np.pi*ax*ay)
 return np.minimum(d,CAP) if cap else d
def fp32_source(r,a,x,y,z):
 r,a,x,y,z=map(F,(r,a,x,y,z));alpha=F(r*r);aspect=F(np.sqrt(F(1)-F(a*F(.9))))
 ax,ay=alpha/aspect,alpha*aspect;a2=F(ax*ay)
 v=np.array([ay*x,ax*y,a2*z],dtype=F);v2=np.sum(v*v,axis=0,dtype=F)
 w=a2/v2;d=a2*w*w*F(1/np.pi)
 return np.minimum(d,F(CAP)).astype(D)
def promoted_ratio(r,a,x,y,z,from_half_axes=False):
 r,a,x,y,z=map(F,(r,a,x,y,z))
 if from_half_axes:ax,ay=map(F,params_half(r,a))
 else:
  alpha=r*r;aspect=np.sqrt(F(1)-a*F(.9));ax,ay=alpha/aspect,alpha*aspect
 s=(x/ax)**2+(y/ay)**2+z*z;i=F(1)/s
 d=(i*i)/(F(np.pi)*ax*ay)
 return np.minimum(d,F(CAP)).astype(H).astype(D)
def describe(name,d,ref,mask):
 q=d[mask];r=ref[mask];valid=np.isfinite(q)
 rel=np.abs(q[valid]-r[valid])/np.maximum(r[valid],1e-7)
 # absolute normalized max by representable target; floor important at subnormal output
 print(name,'n',len(q),'invalid',len(q)-valid.sum(),'nan',np.sum(np.isnan(q)),'inf',np.sum(np.isinf(q)),'zero_when_nonzero',np.sum((q==0)&(r>=2**-24)),
 'rel>1%',np.sum(rel>.01),'relative>10%',np.sum(rel>.1),'maxrel',np.max(rel,initial=0),'RMSE log1p',np.sqrt(np.mean((np.log1p(q[valid])-np.log1p(r[valid]))**2)))
def main():
 rng=np.random.default_rng(57137);n=180000
 r=H(10**rng.uniform(-5,0,n));a=H(rng.uniform(-1,1,n))
 # first half full hemisphere, other half microfacet near peak with slope scale adapted to roughness
 theta=rng.uniform(0,np.pi/2,n)
 theta[n//2:]=np.arctan(D(r[n//2:])**2*10**rng.uniform(-2,2,n//2))
 phi=rng.uniform(0,2*np.pi,n)
 x=H(np.sin(theta)*np.cos(phi));y=H(np.sin(theta)*np.sin(phi));z=H(np.cos(theta))
 # Some exact mirror directions; legal source dot input not assumed perfectly unit after half rounding
 x[:100]=0;y[:100]=0;z[:100]=1
 ref=reference(r,a,x,y,z)
 refround=H(ref).astype(D)
 methods={'half_raw':source_half(r,a,x,y,z),'half_capped_proxy':source_half(r,a,x,y,z,clip=True),'half_ftz_raw':source_half(r,a,x,y,z,True),'fp32_source':H(fp32_source(r,a,x,y,z)).astype(D),'promoted_half_axes':promoted_ratio(r,a,x,y,z,True),'promoted_ratio':promoted_ratio(r,a,x,y,z)}
 methods['gate_r0125']=np.where(r<H(.125),methods['promoted_ratio'],methods['half_raw'])
 for lo,hi in [(0,.001),(.001,.01),(.01,.05),(.05,.125),(.125,.25),(.25,1.0001)]:
  m=(r>=lo)&(r<hi);print('bin',lo,hi,'cap_reference',np.sum(ref[m]==CAP),'half_axis_zero',np.sum((params_half(r,a)[0][m]==0)|(params_half(r,a)[1][m]==0)))
  for name,d in methods.items():describe(name,d,refround,m)
 # exact ordinary represented source directions
 for rr in [.001,.005,.01,.02,.05,.1,.2,.5]:
  u=np.array([H(rr)]*4);v=np.array([H(.95)]*4);X=H(np.array([0,rr**2,2*rr**2,.5]));Y=H([0,0,0,.5]);Z=H(np.sqrt(np.maximum(0,1-D(X)**2-D(Y)**2)))
  print('control',rr,'reference',H(reference(u,v,X,Y,Z)),'source',source_half(u,v,X,Y,Z),'ratio',promoted_ratio(u,v,X,Y,Z))
 # integrated projected NDF expectation via slopes sampled from exact represented roughness/anisotropy. D*NoH dω probability distribution.
 for rr in [.005,.01,.02,.05,.1,.2,.5]:
  for aa in [0,.95]:
   R=H([rr]*50000);A=H([aa]*50000)
   alpha=D(R)**2;aspect=np.sqrt(1-D(A)*.9);u=rng.random(len(R));phi=rng.uniform(0,2*np.pi,len(R));s=np.sqrt(u/(1-u))
   rx=s*np.cos(phi)*alpha/aspect;ry=s*np.sin(phi)*alpha*aspect;nrm=np.sqrt(rx*rx+ry*ry+1)
   X,Y,Z=H(rx/nrm),H(ry/nrm),H(1/nrm)
   true=reference(R,A,X,Y,Z,False);cap=reference(R,A,X,Y,Z)
   src=source_half(R,A,X,Y,Z);srcclip=source_half(R,A,X,Y,Z,clip=True);promo=promoted_ratio(R,A,X,Y,Z)
   # Invalid source rows counted; no inventing energy from NaNs, show finite sum separately.
   print('energy',rr,aa,'cap_mass',np.mean(cap/true),'source_finite_mass',np.sum(src[np.isfinite(src)]/true[np.isfinite(src)])/len(R),'invalid',np.sum(~np.isfinite(src)),'capped_proxy_mass',np.sum(srcclip[np.isfinite(srcclip)]/true[np.isfinite(srcclip)])/len(R),'promoted_mass',np.mean(promo/true))
if __name__=='__main__':main()

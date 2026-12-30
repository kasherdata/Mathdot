import sys; sys.path.insert(0,'dot64')
from probe import *; from pack import best_knots,cert_packed
for seed in range(3):
 phi=seed*.31; f=lambda x: .025*np.exp(-((np.mod(5*x+phi,1)-.5)/.17)**2)
 xs=np.linspace(0,1,200001); 
 for n in (32,64,128,256):
  g=np.arange(n+1)/n; print(seed,n,'slices: chord error to the real smooth curve mm',round(1e3*np.abs(np.interp(xs,g,f(g))-f(xs)).max(),3))
# rotate flutes
print('rotation test')
for deg in (0,.1,.5,1,2,5,10,45):
 t=np.radians(deg);U=X*np.cos(t)+Y*np.sin(t); h=.025*np.exp(-((np.mod(5*U,1)-.5)/.17)**2)
 nref=normal(grad_src(h).reshape(-1,2)); g,q=profiles(h); out=[]
 for b in (128,512,2048,8192):
  kx,ky=best_knots(h,b); Z=g[kx][:,None]+q[ky][None,:]; e,a=cert_packed(h,kx,ky,Z,nref); out.append((2*(len(kx)-1)*(len(ky)-1),round(e*1e3,2),round(a,1)))
 print(deg,out)

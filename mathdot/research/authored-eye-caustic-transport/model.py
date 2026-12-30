
import numpy as np
from scipy.stats import qmc
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.linalg import sqrtm
from scipy.interpolate import PchipInterpolator
from PIL import Image,ImageDraw
import io,base64,time
from dataclasses import dataclass
@dataclass
class Surface:
 R:float; Q:float; z0:float; join:float; cap:float
 def sag(self,r):
  R=self.R;k=1+self.Q;j=self.join;s=np.sqrt(np.maximum(1e-30,R*R-k*np.minimum(r,j)**2));w=-(np.minimum(r,j)**2)/(R+s)
  m=j/np.sqrt(max(1e-30,R*R-k*j*j));return self.z0+w-m*np.maximum(0,r-j)
 def grad(self,r):
  return -np.minimum(r,self.join)/np.sqrt(np.maximum(1e-30,self.R**2-(1+self.Q)*np.minimum(r,self.join)**2))
@dataclass
class Eye:
 A:Surface;B:Surface; depth:float;radius:float;bow:float;pupil:float;n1:float=1.376;n2:float=1.336
def eye(kind='standard'):
 if kind=='standard':return Eye(Surface(7.8,-.25,0,5.0,6.45),Surface(6.6,-.25,-.53,4.8,6.45),3.74,6.4,.33,2.0)
 if kind=='shallow':return Eye(Surface(8.1,-.1,0,5.1,6.45),Surface(7.4,-.05,-.48,5.0,6.45),3.1,6.2,.18,1.7)
 if kind=='steep':return Eye(Surface(6.8,-.3,0,4.65,6.15),Surface(6.0,-.3,-.62,4.5,6.15),3.9,6.1,.52,2.35)
 if kind=='sphere':return Eye(Surface(7.8,0,0,6.45,6.45),Surface(6.6,0,-.53,6.45,6.45),3.74,6.4,.33,2.0)
 if kind=='extreme':return Eye(Surface(5.8,-.5,0,4.3,5.9),Surface(5.25,-.45,-.8,4.,5.9),4.9,5.8,-.6,2.8,1.42,1.32)
 raise ValueError(kind)
def unit(v):return v/np.maximum(1e-30,np.linalg.norm(v,axis=-1,keepdims=True))
def roots(A,B,C):
 ds=B*B-4*A*C;s=np.sqrt(np.maximum(0,ds));q=-(B+np.where(B>=0,s,-s))/2
 r1=np.divide(q,A,out=np.full_like(B,np.inf),where=abs(A)>1e-18);r2=np.divide(C,q,out=np.full_like(B,np.inf),where=abs(q)>1e-18)
 linear=np.divide(-C,B,out=np.full_like(B,np.inf),where=abs(B)>1e-18)
 r1=np.where(abs(A)>1e-18,r1,linear);r2=np.where(abs(A)>1e-18,r2,np.inf)
 return np.where(ds>=0,r1,np.inf),np.where(ds>=0,r2,np.inf)
def normal_at(S,P):
 r=np.linalg.norm(P[:,:2],axis=1);g=S.grad(r);n=np.c_[-g[:,None]*np.divide(P[:,:2],r[:,None],out=np.zeros_like(P[:,:2]),where=r[:,None]>1e-20),np.ones(len(P))];return unit(n)
def inter(S,O,D):
 x,y,z=O.T;u,v,w=D.T;z=z-S.z0;k=1+S.Q
 a=u*u+v*v+k*w*w;b=2*(x*u+y*v+k*z*w+S.R*w);c=x*x+y*y+k*z*z+2*S.R*z
 ts=[];tmin=np.full(len(O),np.inf)
 for t in roots(a,b,c):
  P=O+np.where(np.isfinite(t),t,0)[:,None]*D;r=np.linalg.norm(P[:,:2],axis=1)
  valid=np.isfinite(t)&(t>1e-7)&(r<=S.join+1e-8)&(r<=S.cap+1e-8)&(P[:,2]>=S.z0-S.R/k-1e-8)&(np.sum(normal_at(S,P)*D,1)<0)
  tmin=np.minimum(tmin,np.where(valid,t,np.inf))
 m=-float(S.grad(np.array([S.join]))[0]);b0=float(S.sag(np.array([S.join]))[0])+m*S.join
 a=m*m*(u*u+v*v)-w*w;b=2*(m*m*(x*u+y*v)+(b0-O[:,2])*w);c=m*m*(x*x+y*y)-(b0-O[:,2])**2
 for t in roots(a,b,c):
  P=O+np.where(np.isfinite(t),t,0)[:,None]*D;r=np.linalg.norm(P[:,:2],axis=1)
  valid=np.isfinite(t)&(t>1e-7)&(r>=S.join-1e-8)&(r<=S.cap+1e-8)&(b0-P[:,2]>=-1e-8)&(np.sum(normal_at(S,P)*D,1)<0)
  tmin=np.minimum(tmin,np.where(valid,t,np.inf))
 P=O+np.where(np.isfinite(tmin),tmin,0)[:,None]*D;return P,np.isfinite(tmin)
def snell(D,N,n0,n1):
 c=-np.sum(D*N,1);eta=n0/n1;s=1-eta*eta*(1-c*c);v=np.sqrt(np.maximum(0,s));L=eta*D+(eta*c-v)[:,None]*N
 R1=((n0*c-n1*v)/np.maximum(1e-20,n0*c+n1*v))**2;R2=((n0*v-n1*c)/np.maximum(1e-20,n0*v+n1*c))**2
 T=np.where((c>0)&(s>=0),np.maximum(0,1-(R1+R2)*.5),0)
 return unit(L),T,(c>0)&(s>=0)
def irishit(E,P,D):
 # z = -depth + bow*(r/radius)^2, bowl/cone-free smooth synthetic shape.
 k=E.bow/(E.radius**2);x,y,z=P.T;u,v,w=D.T
 a=-k*(u*u+v*v);b=w-2*k*(x*u+y*v);c=z+E.depth-k*(x*x+y*y)
 tmin=np.full(len(P),np.inf)
 for t in roots(a,b,c):
  Q=P+np.where(np.isfinite(t),t,0)[:,None]*D;r=np.linalg.norm(Q[:,:2],axis=1);Ni=unit(np.c_[-2*k*Q[:,:2],np.ones(len(Q))]);valid=np.isfinite(t)&(t>1e-7)&(r<=E.radius+1e-8)&(np.sum(D*Ni,1)<0)
  tmin=np.minimum(tmin,np.where(valid,t,np.inf))
 Q=P+np.where(np.isfinite(tmin),tmin,0)[:,None]*D;return Q,np.isfinite(tmin)
def trace_after(E,P,D,mode='two',lid=None):
 N=normal_at(E.A,P);L,T,V=snell(D,N,1,E.n1 if mode=='two' else E.n2)
 if mode=='two':
  Q,v=inter(E.B,P,L);V&=v
  L,T2,v2=snell(L,normal_at(E.B,Q),E.n1,E.n2);T*=T2;V&=v2
 else:Q=P
 if lid is not None:
  zlid=.8;u=(zlid-P[:,2])/np.maximum(1e-20,-D[:,2]);Y=P[:,1]-D[:,1]*u
  V&=(Y>=lid[0])&(Y<=lid[1])&(-D[:,2]>1e-5)
 Q,v=irishit(E,Q,L);V&=v;T=np.where(V,T,0.)
 return Q,T,V
def lightdirs(theta,U,soft=0.,az=0.):
 th=np.deg2rad(theta);ph=np.deg2rad(az);L0=np.array([np.sin(th)*np.cos(ph),np.sin(th)*np.sin(ph),np.cos(th)]);X=np.array([np.cos(th)*np.cos(ph),np.cos(th)*np.sin(ph),-np.sin(th)]);Y=np.array([-np.sin(ph),np.cos(ph),0.])
 if soft:
  co=1-U[:,0]*(1-np.cos(np.deg2rad(soft)));si=np.sqrt(np.maximum(0,1-co*co));eta=2*np.pi*U[:,1];L=co[:,None]*L0+si[:,None]*(np.cos(eta)[:,None]*X+np.sin(eta)[:,None]*Y)
 else:L=np.broadcast_to(L0,(len(U),3)).copy()
 return L
def rays(E,theta,pow2=18,seed=1,soft=1.,mode='two',lid=None,az=0.,sample='aperture'):
 U=qmc.Sobol(4,scramble=True,seed=seed).random_base2(pow2);L=lightdirs(theta,U[:,2:],soft,az);D=-L
 if sample=='aperture':
  r=E.A.cap*np.sqrt(U[:,0]);ph=2*np.pi*U[:,1];P=np.c_[r*np.cos(ph),r*np.sin(ph),E.A.sag(r)]
  c=np.maximum(0,np.sum(normal_at(E.A,P)*L,1));weight=c*np.sqrt(1+E.A.grad(r)**2)*(np.pi*E.A.cap**2/len(U))
 elif sample=='lightplane':
  axis=np.eye(3)[np.argmin(abs(L),axis=1)];X=unit(np.cross(axis,L));Y=np.cross(L,X)
  # generous projected bounding square encompasses cap (z up to 3mm), no clipping.
  R=E.A.cap+4.;O=18*L+(U[:,0,None]-.5)*(2*R)*X+(U[:,1,None]-.5)*(2*R)*Y
  P,valid=inter(E.A,O,D);weight=np.where(valid,(2*R)**2/len(U),0.)
 else:raise ValueError(sample)
 Q,T,V=trace_after(E,P,D,mode,lid);weight=weight*T
 return Q[:,:2],weight,V
def splat(E,Q,w,n=128,blur=.65):
 # energy per projected XY area, cloud-in-cell quadrature; zero outside square.
 a=(Q/E.radius+1)*n/2-.5;ij=np.floor(a).astype(int);t=a-ij;out=np.zeros((n,n))
 for dx in [0,1]:
  for dy in [0,1]:
   x=ij[:,0]+dx;y=ij[:,1]+dy;good=(x>=0)&(x<n)&(y>=0)&(y<n)&(w>0)
   z=w*(t[:,0] if dx else 1-t[:,0])*(t[:,1] if dy else 1-t[:,1]);np.add.at(out,(y[good],x[good]),z[good])
 if blur:out=gaussian_filter(out,blur,mode='constant')
 return out/((2*E.radius/n)**2)
def image(E,th,seed=1,pow2=18,n=128,soft=1.,mode='two',lid=None,az=0.,sample='aperture'):
 Q,w,V=rays(E,th,pow2,seed,soft,mode,lid,az,sample);return splat(E,Q,w,n),w.sum()
def coord(E,n):
 x=np.linspace(-E.radius,E.radius,n,endpoint=False)+E.radius/n;return np.meshgrid(x,x)
def mask(E,n,pupil=True):
 x,y=coord(E,n);r=np.hypot(x,y);return (r<E.radius)&((r>E.pupil) if pupil else True)
def rel(a,b,m=None):
 if m is not None:a,b=a[m],b[m]
 return np.linalg.norm(a-b)/max(1e-30,np.linalg.norm(b))
def base_lambert(E,theta,n=128):
 X,Y=coord(E,n);r=np.hypot(X,Y);k=E.bow/E.radius**2;N=unit(np.c_[-2*k*X.ravel(),-2*k*Y.ravel(),np.ones(X.size)]);th=np.deg2rad(theta);L=np.array([np.sin(th),0,np.cos(th)])
 # crude flat iris irradiance corrected for surface area and normal; no local focusing.
 val=np.maximum(0,N@L).reshape(X.shape)*np.sqrt(1+4*k*k*r*r)*.96
 return np.where(r<=E.radius,val,0.)
def props(E,I):
 X,Y=coord(E,len(I));m=I.sum();x=(I*X).sum()/max(m,1e-20);y=(I*Y).sum()/max(m,1e-20)
 cov=np.array([[(I*(X-x)**2).sum(),(I*(X-x)*(Y-y)).sum()],[(I*(X-x)*(Y-y)).sum(),(I*(Y-y)**2).sum()]])/max(m,1e-20)
 return m,np.array([x,y]),cov
def run():
 E=eye()
 for th in [0,15,30,45,60,70,78,85]:
  A,flux=image(E,th,pow2=18,soft=1,seed=73);B,fl2=image(E,th,pow2=18,soft=1,seed=127,sample='lightplane');one,_=image(E,th,pow2=18,soft=1,seed=73,mode='one')
  sph,_=image(eye('sphere'),th,pow2=18,soft=1,seed=73)
  m=mask(E,len(A));print('case',th,'flux',flux,fl2,'independent map',rel(A,B,m),'one',rel(one,B,m),'sphere',rel(sph,B,m),'Lambert',rel(base_lambert(E,th),B,m),'max',A.max(),'moment',props(E,A),flush=True)
if __name__=='__main__':run()

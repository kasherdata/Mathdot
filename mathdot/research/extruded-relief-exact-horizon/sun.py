import numpy as np
from scipy.integrate import quad
rng=np.random.default_rng(80021)
def frame(s):
 t=np.cross([0,1,0],s)
 if np.linalg.norm(t)<1e-6:t=np.cross([1,0,0],s)
 t=t/np.linalg.norm(t);return np.stack([t,np.cross(s,t)],1)
def exact(R,a,b,n0,np2):
 # independent gnomonic quadrature: clip vertical slice of the circular disk
 # by all great-circle halfspaces; integrate rational y kernel analytically
 def funct(x):
  Y=np.sqrt(max(0,R*R-x*x));lo=-Y;hi=Y
  for ai,bi in zip(a,b):
   if abs(bi[1])<1e-14:
    if ai+bi[0]*x<0:return 0.
   elif bi[1]>0:lo=max(lo,(-ai-bi[0]*x)/bi[1])
   else:hi=min(hi,(-ai-bi[0]*x)/bi[1])
  if lo>=hi:return 0.
  C=1+x*x
  F=lambda y:y/(2*C*(C+y*y))+np.arctan(y/np.sqrt(C))/(2*C**1.5)
  G=lambda y:-.5/(C+y*y)
  return (n0+np2[0]*x)*(F(hi)-F(lo))+np2[1]*(G(hi)-G(lo))
 cuts=[]
 for ai,bi in zip(a,b):
  k=bi@bi
  if k==0:continue
  center=-ai*bi/k;d2=center@center
  if d2<R*R:
   off=np.sqrt(R*R-d2)*np.array([-bi[1],bi[0]])/np.sqrt(k);cuts.extend([center[0]-off[0],center[0]+off[0]])
 if len(a)>=2:
  if abs(np.linalg.det(b[:2]))>1e-15:
   x=np.linalg.solve(b[:2],-a[:2])[0];cuts.append(x)
 cuts=sorted(set(x for x in cuts if -R<x<R))
 return max(0,quad(funct,-R,R,epsabs=2e-15,epsrel=2e-10,points=cuts,limit=100)[0])
def one_cap(R,a,b,n0,np2):
 mag=np.linalg.norm(b,axis=1);lo=a-R*mag;hi=a+R*mag
 if np.any(hi<=0):return 0.,'dark'
 cut=np.flatnonzero(lo<0)
 if len(cut)==0:return np.pi*R*R*n0,'full'
 if len(cut)>1:return np.nan,'both'
 j=cut[0];x=np.clip(-a[j]/(R*mag[j]),-1,1);y=np.sqrt(max(0,1-x*x));theta=np.arctan2(y,x)
 if theta<.005:
  area=theta**3*(2/3+theta*theta*(-2/15+theta*theta*4/315))
 else:area=theta-x*y
 moment=2/3*y**3
 return R*R*(area*n0+R*moment*(np2@b[j]/mag[j])),'one'
for angle in [.27,1,5,15]:
 R=np.tan(np.deg2rad(angle));rows=[];bad=0;counts={};point=[];pack=[]
 for i in range(650):
  hp,hm=rng.uniform(0,2.2,2);slope=rng.uniform(-hm,hp)
  N=np.array([-slope,0,1]);N/=np.linalg.norm(N)
  az=rng.uniform(0,2*np.pi)
  # focus on penumbra; 20% along-groove azimuth where both planes may intersect
  if i%5==0:az=np.pi/2+rng.normal(0,R*.4)
  target=np.arctan(hp*max(np.cos(az),0)+hm*max(-np.cos(az),0))
  el=target+rng.uniform(-2,2)*np.deg2rad(angle)
  s=np.array([np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el)]);E=frame(s)
  v=np.array([[-hp,0,1],[hm,0,1]]);v=v/np.linalg.norm(v,axis=1)[:,None]
  a=v@s;b=v@E;n0=N@s;np2=N@E
  y=exact(R,a,b,n0,np2);g,tag=one_cap(R,a,b,n0,np2);counts[tag]=counts.get(tag,0)+1
  den=np.pi*R*R
  if np.isfinite(g):
   err=abs(g-y)/den
   if y>g+2e-13 or y<g*np.cos(np.deg2rad(angle))**4-2e-13:bad+=1
   rows.append([err,(g-y)/max(g,1e-30)])
  center=max(0,n0)*np.all(a>=0)*den
  point.append(abs(center-y)/den)
 print(angle,counts,'bound fail',bad,'absolute normalized mean,max',np.mean(np.array(rows)[:,0]),np.max(np.array(rows)[:,0]),'rel to approx max %',np.max(np.array(rows)[:,1])*100,'center point mean,max',np.mean(point),np.max(point),'certificate%',100*(1-np.cos(np.deg2rad(angle))**4))

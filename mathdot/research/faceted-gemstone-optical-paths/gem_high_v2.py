"""Deterministic original virtual gemstone ray study; plain CPU NumPy.
No physical design, engine integration, or GPU execution."""
import os,sys,time,json,math
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
import numpy as np
from scipy.spatial import ConvexHull
from PIL import Image
OUT=sys.argv[1]
os.makedirs(OUT,exist_ok=True)
N=int(sys.argv[2]) if len(sys.argv)>2 else 256
S=2  # 2x2 deterministic pixel sample grid
EPS=1e-8
def norm(x):
 return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-300)
# Original virtual cut shape with a flat top, crown, girdle and pavilion.
def planes(cut):
 pts=[]
 for rad,z,n,phase in [(cut[0],.36,8,pi/8),(.84,.16,8,0),(1.,0.,16,0),(cut[1],-.53,8,pi/8),(.025,-.83,8,0)]:
  for i in range(n):
   a=2*pi*i/n+phase;pts.append((rad*np.cos(a),rad*np.sin(a),z))
 q=ConvexHull(pts).equations
 u=[]
 for x in q:
  if not any(np.max(abs(x-y))<1e-8 for y in u):u.append(x)
 return np.array(u)
pi=np.pi
SHAPE=[(.52,.37),(.65,.48)]
wavelength=np.arange(450,651,25)
centers=np.array([610,535,455])
sigma=np.array([48,38,32])
sensor=np.exp(-.5*((wavelength[:,None]-centers)/sigma)**2)
sensor/=sensor.sum(axis=0,keepdims=True)
def ior(lam,nd):
 # authored Cauchy dispersion profile, not calibrated optical material
 return nd+.014*((550/lam)**2-1)
def basis(cam):
 f=norm(cam);r=norm(np.cross([0,0,1],f));up=np.cross(f,r);return f,r,up
def camera(view):
 cam=np.array([[.22,-.38,1.55],[.74,-1,1.05]])[view]
 f,r,u=basis(cam)
 grid=(np.arange(N*S)+.5)/(N*S)*2.6-1.3
 x,y=np.meshgrid(grid,grid[::-1]);o=5*f+x.ravel()[:,None]*r+y.ravel()[:,None]*u
 d=np.broadcast_to(-f,o.shape).copy()
 return o,d
def env(d,view):
 # original bounded positive directional HDR studio: softboxes, thin rim,
 # colored window segments and ambient. Maximum each channel <=12.5.
 a=norm(np.array([-.8,-.4,1.]));b=norm(np.array([.98,-.2,.48]));c=norm(np.array([-.2,1.,.18]))
 if view: a=norm(np.array([-.35,-.92,.8]));b=norm(np.array([1.,.45,.2]))
 out=np.broadcast_to(np.array([.10,.12,.15]),d.shape).copy()
 for axis,power,col in [(a,30,[7.4,7.1,6.4]),(b,110,[3.4,3.9,4.7]),(c,17,[.48,1.5,2.7])]:
  out+=np.maximum(0,d@axis)[:,None]**power*np.array(col)
 return np.minimum(out,12.5)
def spectrum(d,view,lam):
 rgb=env(d,view)
 g=np.exp(-.5*((lam-centers)/sigma)**2);g/=g.sum()
 return rgb@g
def intersect(o,d,P,inside=False):
 n=P[:,:3];b=P[:,3]
 a=o@n.T+b;v=d@n.T
 with np.errstate(divide='ignore',invalid='ignore'):
  t=-a/v
 if inside:
  t=np.where((v>1e-10)&(t>EPS),t,np.inf)
  j=np.argmin(t,axis=1);t=t[np.arange(len(o)),j]
  return t,n[j]
 lo=np.where(v<-1e-10,t,-np.inf);hi=np.where(v>1e-10,t,np.inf)
 j=np.argmax(lo,axis=1);ent=lo[np.arange(len(o)),j];ext=np.min(hi,axis=1)
 ok=(ent>EPS)&(ext>=ent)&~np.any((abs(v)<=1e-10)&(a>EPS),axis=1)
 return ok,ent,n[j]
def refraction(d,n,eta,n1,n2):
 # n points against incoming d
 c=np.clip(-np.sum(d*n,axis=1),0,1)
 k=1-eta*eta*(1-c*c)
 ct=np.sqrt(np.maximum(k,0))
 trans=norm(eta*d+(eta*c-ct)[:,None]*n)
 refl=norm(d+(2*c)[:,None]*n)
 rs=(n1*c-n2*ct)/np.maximum(n1*c+n2*ct,1e-300)
 rp=(n1*ct-n2*c)/np.maximum(n1*ct+n2*c,1e-300)
 R=np.where(k<=0,1,.5*(rs*rs+rp*rp))
 return trans,refl,R,k>0
def trace(o,d,n,P,lam,nd,view,steps,cap):
 eta=ior(lam,nd)
 tr,refl,F,valid=refraction(d,n,1/eta,1,eta)
 accum=F*spectrum(refl,view,lam)
 weight=(1-F)
 # strong conventional one-bend approximation: sample entry direction
 entry=accum+weight*spectrum(tr,view,lam)
 # stronger straight exit: first interface exit ray, TIR represented by reflected direction environment approximation
 vals={0:entry.copy()}
 res={};counts={};queries={};idx=np.arange(len(o))
 pos=o+tr*EPS*4;dir=tr
 steps_count=np.zeros(len(o),dtype=np.int16)
 budget=np.full(len(o),-1,np.int16)
 adapt=accum.copy();adapt_bound=np.zeros(len(o)); adapt_steps=np.zeros(len(o),np.int16)
 if not np.all(valid):raise RuntimeError("entry failure")
 for s in range(1,steps+1):
  if not len(idx):break
  tt,n2=intersect(pos,dir,P,True)
  if not np.all(np.isfinite(tt)):raise RuntimeError("lost inside ray")
  pos2=pos+tt[:,None]*dir
  trans,refl,R,ok=refraction(dir,-n2,eta,eta,1)
  q=idx[ok]
  accum[q]+=weight[q]*(1-R[ok])*spectrum(trans[ok],view,lam)
  weight[idx]*=R
  steps_count[idx]+=1
  # exact positive tail bound for finite environment cap
  new=idx[(budget[idx]<0)&(12.5*weight[idx]<=cap)]
  budget[new]=s;adapt[new]=accum[new];adapt_bound[new]=12.5*weight[new];adapt_steps[new]=s
  if s in [1,3,6,12,24,48,96,steps]:
   vals[s]=accum.copy();res[s]=float(np.mean(weight));counts[s]=int(steps_count.sum())
  keep=weight[idx]>1e-9
  idx=idx[keep];dir=refl[keep];pos=pos2[keep]+dir*EPS*4
 # handle all already-completed paths; if cap not met the adaptive result is flagged unavailable
 pending=budget<0;adapt[pending]=accum[pending];adapt_bound[pending]=12.5*weight[pending];adapt_steps[pending]=steps_count[pending]
 vals['adaptive']=adapt
 for s in [1,3,6,12,24,48,96,steps]:
  if s not in vals:vals[s]=accum.copy();res[s]=float(np.mean(weight));counts[s]=int(steps_count.sum())
 return vals,dict(mean_final_weight=float(np.mean(weight)),max_final_weight=float(np.max(weight)),pending=int(pending.sum()),adaptive_steps=int(adapt_steps.sum()),full_steps=int(steps_count.sum()),max_tail=float(np.max(adapt_bound)),mean_tail=float(np.mean(adapt_bound)),res=res,counts=counts),weight,adapt_bound
def down(a):
 return a.reshape(N,S,N,S,3).mean(axis=(1,3))
def display(a):
 # fixed exposure and filmic compression; not a scene-color metric
 return (np.maximum(a,0)/(1+np.maximum(a,0)))**(1/2.2)
def save(a,path):
 Image.fromarray(np.uint8(np.clip(display(a)*255+.5,0,255))).save(path)
def main():
 report=[]
 for vie in range(1):
  P=planes(SHAPE[vie]);o,d=camera(vie);ok,t,n=intersect(o,d,P)
  o=o[ok]+t[ok,None]*d[ok];d=d[ok];n=n[ok]
  nd=[2.42,1.76][vie]
  # strong ordinary opaque material using environment reflection with exact entry Fresnel plus colored diffuse fill
  _,rr,fr,_=refraction(d,n,1/nd,1,nd)
  base=fr[:,None]*env(rr,vie)+(1-fr[:,None])*np.array([.18,.22,.26])
  modes=[0,1,3,6,12,24,48,96,256,'adaptive'];vals={k:np.zeros((len(o),3)) for k in modes}
  controls={};tails=[];bounds=[];spectral=[];start=time.time()
  for i,lam in enumerate(wavelength):
   v,r,w,b=trace(o,d,n,P,lam,nd,vie,256,.02)
   for k in modes:vals[k]+=v[k][:,None]*sensor[i]
   controls[str(lam)]=r;tails.append(w);bounds.append(b);spectral.append(v[256])
   print('view',vie,'lambda',lam,'seconds',time.time()-start,'remaining',r['mean_final_weight'],flush=True)
  vals['opaque']=base
  # Positive nearest-node spectral quadrature: exact same source sensor weights
  for nodes in ([0,4,7],[0,2,4,6,8]):
   target=np.zeros_like(vals[256]);mapping=np.argmin(abs(wavelength[:,None]-wavelength[nodes][None,:]),axis=1)
   for j,idx in enumerate(nodes):target+=spectral[idx][:,None]*sensor[mapping==j].sum(axis=0)
   vals['spectral'+str(len(nodes))]=target
  background=np.broadcast_to(np.array([.045,.055,.075]),(N*S*N*S,3)).copy()
  images={}
  for k,v in vals.items():
   a=background.copy();a[ok]=v;images[k]=down(a);save(images[k],os.path.join(OUT,f'{vie}-{k}.png'))
  ref=images[256];dr=display(ref);geom=down(np.repeat(ok[:,None],3,axis=1))[:,:,0]>0
  metrics={str(k):{'linear_rmse':float(np.sqrt(np.mean((q[geom]-ref[geom])**2))),'display_rmse':float(np.sqrt(np.mean((display(q[geom])-dr[geom])**2))),'display_p95_abs':float(np.quantile(abs(display(q[geom])-dr[geom]),.95))} for k,q in images.items()}
  # per-channel conservative reference residual and adaptive bound over visible sample rays
  w=np.array(tails).T@ sensor;b=np.array(bounds).T@sensor
  report.append(dict(view=vie,ior=nd,planes=len(P),hit_subpixels=int(ok.sum()),seconds=time.time()-start,reference_mean_tail=float(np.mean(w)*12.5),reference_max_tail=float(np.max(w)*12.5),unresolved_reference_rays=int(np.count_nonzero(np.max(w,axis=1)*12.5>.02)),adaptive_mean_bound=float(np.mean(b)),adaptive_max_bound=float(np.max(b)),metrics=metrics,controls=controls))
  json.dump(report,open(os.path.join(OUT,'results.json'),'w'),indent=2)
if __name__=='__main__':main()

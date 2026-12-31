"""Cross-section center placement diagnostic on explicitly authored synthetic shells.
No skeleton inference from arbitrary meshes. Convex section and known limb-axis assumptions.
"""
import numpy as np,math
from scipy.optimize import linprog
from scipy.spatial import ConvexHull
rng=np.random.default_rng(8851)
def polygon(t,shape,ry,rz,phase,bulge):
 # authored underlying core at origin except deliberate ambiguous alternative.
 y=ry*np.cos(t);z=rz*np.sin(t)
 if shape=='ellipse':pass
 elif shape=='bulge':
  # one-sided broad displaced surface patch, mostly convex for modest magnitude.
  g=np.exp(3.2*(np.cos(t-phase)-1))
  y+=bulge*ry*g*np.cos(phase);z+=bulge*rz*g*np.sin(phase)
 elif shape=='double':
  y*=1+.22*np.cos(3*t);z*=1+.22*np.cos(3*t)
 elif shape=='flat':
  y=ry*np.tanh(3*np.cos(t))/np.tanh(3);z=rz*np.tanh(3*np.sin(t))/np.tanh(3)
 return np.column_stack([y,z])
def area_centroid(p):
 q=np.roll(p,-1,axis=0);c=p[:,0]*q[:,1]-q[:,0]*p[:,1];A=.5*c.sum()
 return ((p+q)*c[:,None]).sum(0)/(6*A),abs(A)
def center(p):
 H=ConvexHull(p);S=H.equations[:,:2];b=-H.equations[:,2]
 cen,A=area_centroid(p);ratio=A/H.volume
 if ratio<.992:return None,None,ratio,None
 C=np.column_stack([S,np.ones(len(S))]);r=linprog([0,0,-1],A_ub=C,b_ub=b,bounds=[(None,None),(None,None),(0,None)],method='highs')
 if not r.success:return None,None,ratio,None
 rr=r.x[2];eps=max(.0001,.01*rr);bb=b-(rr-eps)
 lo=[];hi=[]
 for d in np.eye(2):
  l=linprog(d,A_ub=S,b_ub=bb,bounds=[(None,None)]*2,method='highs')
  h=linprog(-d,A_ub=S,b_ub=bb,bounds=[(None,None)]*2,method='highs')
  lo.append(l.fun);hi.append(-h.fun)
 dim=np.linalg.norm(np.array(hi)-lo)
 c=(np.array(hi)+lo)/2
 # bounding rectangle midpoint may be outside convex near-optimal set; project by choose original LP if unsafe.
 if np.min(b-S@c)<rr-eps-1e-8:c=r.x[:2]
 return c,rr,ratio,dim
def run():
 allres=[]
 for shape in ['ellipse','bulge','double','flat','ambiguous']:
  rows=[]
  for j in range(80):
   ry=rng.uniform(.020,.060);rz=ry*rng.uniform(.54,1.1);phi=rng.uniform(-math.pi,math.pi);bg=rng.uniform(.06,.40)
   # Nonuniform vertex densities: surface samples are actual polygon line segments.
   t=np.sort(np.mod(np.linspace(0,2*math.pi,96,endpoint=False)+.60*np.sin(np.linspace(0,2*math.pi,96,endpoint=False)+rng.uniform(-math.pi,math.pi)),2*math.pi))
   off=rng.uniform(-.012,.012,2)
   p=polygon(t,'ellipse' if shape=='ambiguous' else shape,ry,rz,phi,bg)+off
   truth=off.copy()
   if shape=='ambiguous':truth+=.30*np.array([ry*math.cos(phi),rz*math.sin(phi)]) # identical surface, arbitrary internal authored core
   near=truth+np.array([.65*ry*math.cos(phi),.65*rz*math.sin(phi)])
   cent,A=area_centroid(p);bbox=(p.min(0)+p.max(0))/2;mean=p.mean(0)
   med,rad,ratio,dim=center(p)
   valid=med is not None
   # Conservative use: known simple near-symmetric author tube, narrow medial locus and centroid/medial agreement.
   # No purely surface gate can detect the deliberate ambiguous core; treat that class as externally unknown.
   accept=valid and dim<.45*rad and np.linalg.norm(med-cent)<.12*min(ry,rz)
   # Distinct pose center is not inferred from shape alone. Compare to declared center.
   est=[near,mean,bbox,cent,med if valid else cent]
   errs=[np.linalg.norm(c-truth)*1000 for c in est]
   # Exact polygon supporting-plane clearance only in convex accepted sections.
   H=ConvexHull(p);S=H.equations[:,:2];b=-H.equations[:,2];cl=[float(np.min(b-S@c)*1000) for c in est]
   rows.append((accept,valid,errs,cl))
  err=np.array([q[2] for q in rows]);cl=np.array([q[3] for q in rows]);acc=np.array([q[0] for q in rows]);val=np.array([q[1] for q in rows])
  print('CLASS',shape,'valid',int(val.sum()),'geometry_gate',int(acc.sum()),'of',len(rows),'median error mm near/mean/bbox/area/med',np.round(np.median(err,axis=0),4),'P95',np.round(np.quantile(err,.95,axis=0),4))
  if any(acc):print('ACCEPTED',shape,'median errors',np.round(np.median(err[acc],axis=0),4),'median clearance mm',np.round(np.median(cl[acc],axis=0),4))
 # Construct indistinguishable surface exact pair with two authored internal centers.
 p=polygon(np.arange(96)*2*math.pi/96,'ellipse',.035,.025,0,0)
 med,rad,ratio,dim=center(p)
 for truth in [np.array([0.,0.]),np.array([.012,-.004])]:
  print('IDENTICAL SURFACE',truth,'medial',med,'clearance',rad,'error_mm',1000*np.linalg.norm(med-truth))
if __name__=='__main__':run()

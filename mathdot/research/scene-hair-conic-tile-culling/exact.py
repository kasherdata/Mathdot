from fractions import Fraction as Q
import numpy as np,json
from study import *
from oct import diag_camera
def exact(P,B,T):
 p=np.empty(P.shape,dtype=object)
 b=np.vectorize(lambda x:Q(float(x)),otypes=[object])(B);tr=[Q(float(x))for x in T]
 for j in range(4):
  for k in range(3):
   for i in range(3):p[j,k,i]=sum(Q(float(P[j,k,z]))*b[z,i]for z in range(3))+(tr[i]if k==0 else Q(0))
 return p
def check(P,box):
 for j in range(4):
  for axis,ctr in [(0,W//2),(1,H//2)]:
   a,b,c=P[j,:,axis];D,e,f=P[j,:,2]
   # Exact represented control axis projection depth positive for accepted front case.
   assert D>Q(NEAR) and (D-Q(NEAR))**2>e*e+f*f
   for upper in [False,True]:
    h=int(box[int(upper),axis])-ctr
    r=h*D-F*a if upper else F*a-h*D
    v=h*e-F*b;w=h*f-F*c
    assert r>=0 and r*r>=v*v+w*w
def run():
 rng=np.random.default_rng(992);checks=0;coeffs=0;near=0;boxes=0;diagboxes=0
 for t in np.linspace(0,1,9):
  P=scene(t);B,T=camera(t);mid,lo,hi=transform(P,B,T);M,_,_,_=calc_bounds(mid,lo,hi);dm,dl,dh=diag_camera(mid,lo,hi);D,_,_,_=calc_bounds(dm,dl,dh);mn,mx=axis_intervals(lo,hi)
  ids=np.unique(np.r_[rng.choice(len(P),384,replace=False),np.flatnonzero(mn[:,:,2].min(1)<=NEAR)])
  for ix in ids:
   C=exact(P[ix],B,T);checks+=1;coeffs+=C.size
   for ind,p in np.ndenumerate(C):assert Q(float(lo[ix][ind]))<=p<=Q(float(hi[ix][ind]))
   c=C.copy();c[...,0]=C[...,0]+C[...,1];c[...,1]=C[...,0]-C[...,1]
   for ind,p in np.ndenumerate(c):assert Q(float(dl[ix][ind]))<=p<=Q(float(dh[ix][ind]))
   if mn[ix,:,2].min()<=NEAR:near+=1;continue
   for label in ['conic','parallelogram','axis_interval','sphere','best_all_standard']:
    check(C,M[label][ix]);boxes+=1
   for label in ['conic','best_all_standard']:
    check(c,D[label][ix]);diagboxes+=1
 print(json.dumps(dict(scene_spans_checked=checks,coeff_enclosures=coeffs*2,near_spans_checked=near,exact_axis_boxes=boxes,exact_diagonal_boxes=diagboxes)))
 # Deliberate interval edge cases: wholly behind, near intersecting, extremely small ellipse, offscreen.
 # All camera-space source controls represented F32 and explicit identity camera; exact checks front only.
 X=np.zeros((8,4,3,3),np.float32);X[:,:,0,2]=np.array([.03,.08,.081,.081,1.,1.,50.,.08],np.float32)[:,None]
 X[:,:,0,0]=np.array([0,.1,0,.03,10,-10,100,0],np.float32)[:,None]
 X[:,:,1,0]=np.array([.01,.02,.005,.005,1e-6,1e-6,2,0],np.float32)[:,None]
 X[:,:,1,2]=np.array([.001,.01,.00099,.00101,1e-6,1e-6,1.,0],np.float32)[:,None]
 X[:,:,2,1]=np.array([.01,.02,.005,.005,1e-6,1e-6,2,0],np.float32)[:,None]
 B=np.eye(3,dtype=np.float32);T=np.zeros(3,np.float32);mid,lo,hi=transform(X,B,T);mn,mx=axis_intervals(lo,hi);fallback=roundbox(interval_axis_box(mn,mx));fallback[:,0]-=1;fallback[:,1]+=1
 b,g=conservative(exact_ellipse(mid),lo,hi,mn,mx,mn[:,:,2].min(1)>NEAR,fallback)
 for i in range(len(X)):
  front=bool(mn[i,:,2].min()>NEAR);behind=bool(mx[i,:,2].max()<=NEAR)
  if front:check(exact(X[i],B,T),b[i])
  print(json.dumps(dict(control=i,front=front,behind=behind,fallback=not front and not behind,rect=b[i].tolist())))
if __name__=='__main__':run()

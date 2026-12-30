import numpy as np,sys,time,json,os,subprocess
from scipy.interpolate import CubicHermiteSpline
from fixture import make,KNOT,unit
W=768;H=512;F=480;NEAR=.08;TILE=16;NTX=W//TILE;NTY=H//TILE
def down(x):return np.nextafter(x,-np.inf)
def up(x):return np.nextafter(x,np.inf)
def bez(q):
 a=q(KNOT);d=q(KNOT,1);h=np.diff(KNOT)[:,None,None]
 return np.stack([a[:-1],a[:-1]+d[:-1]*h/3,a[1:]-d[1:]*h/3,a[1:]],1)
def scene(t):
 # 24 independent authored clusters, each 15 locks (three styles/five each), variable distance/scale.
 # Last cluster is near-plane stress and some offscreen clusters.
 poses=[bez(make(k,j,t))for k in ['smooth','curl','cross']for j in range(5)]
 base=np.stack(poses);groups=[]
 rng=np.random.default_rng(42)
 for g in range(24):
  row=g//6;col=g%6
  x=(col-2.5)*(.25+.19*row)+rng.uniform(-.07,.07);y=[.7,1.55,4.5,11.][row]+rng.uniform(-.1,.1);z=.02+rng.uniform(-.15,.22)
  scale=[.78,.9,.86,.72][row]*rng.uniform(.85,1.15)
  if g==23:x=.12;y=.15;z=.02;scale=.32
  if g==0:x=-.75;y=.55;scale=1.
  a=rng.uniform(-.8,.8)+.2*np.sin(2*np.pi*t+g)
  R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
  p=base*scale@R.T;p[:,:, :,0,:]+=[x,y,z]
  # exact represented author input: float32 world control data, endpoint duplicates match.
  groups.append(p)
 return np.stack(groups).reshape(-1,4,3,3).astype(np.float32)
def camera(t):
 yaw=.21*np.sin(2*np.pi*t)+.08*np.cos(4*np.pi*t);eye=np.array([.22*np.sin(2*np.pi*t),-.13+.22*np.sin(2*np.pi*t+.3),.06+.08*np.cos(2*np.pi*t)])
 z=unit(np.array([np.sin(yaw),np.cos(yaw),-.035]));x=unit(np.cross(z,[0,0,1]));y=np.cross(x,z);B=np.stack([x,y,z],1).astype(np.float32);T=(-eye@B.astype(float)).astype(np.float32)
 return B,T
def transform(P,B,T):
 # F32 inputs, all products in F64 exactly. Directed addition brackets exact represented affine transform.
 X=P.astype(float)[...,None]*B.astype(float)
 lo=hi=np.zeros(X.shape[:-2]+(3,))
 for i in range(3):
  lo=down(lo+X[...,i,:]);hi=up(hi+X[...,i,:])
 tr=np.zeros_like(lo);tr[:,:,0,:]=T
 lo=down(lo+tr);hi=up(hi+tr)
 mid=X.sum(-2)+tr
 # Also include conservative usual separate/FMA FP32 dot error for transformed coefficients, normal range.
 # γ7 overbound, absolute tiny term. Does NOT yet bound GPU Bezier or trig evaluation.
 u=2**-24;gamma=7*u/(1-7*u);err=up(gamma*up(np.sum(abs(X),axis=-2)+abs(tr)))+2**-140
 return mid,down(lo-err),up(hi+err)
def absmax(lo,hi):return np.maximum(abs(lo),abs(hi))
def radhi(lo,hi):
 a=absmax(lo[:,:,1],hi[:,:,1]);b=absmax(lo[:,:,2],hi[:,:,2]);return up(np.sqrt(up(up(a*a)+up(b*b))))
def axis_intervals(lo,hi):
 r=radhi(lo,hi);mn=down(lo[:,:,0]-r);mx=up(hi[:,:,0]+r);return mn,mx
def exact_ellipse(mid):
 c=mid[:,:,0];u=mid[:,:,1];v=mid[:,:,2];D=c[:,:,2];e=u[:,:,2];f=v[:,:,2]
 A=D*D-e*e-f*f;s0=c[:,:,:2]/D[:,:,None];b=u[:,:,:2]-s0*e[:,:,None];d=v[:,:,:2]-s0*f[:,:,None]
 g=b*e[:,:,None]+d*f[:,:,None];k=b*b+d*d;P=np.sqrt(np.maximum(0,g*g+A[:,:,None]*k));q=-g-np.copysign(P,g)
 x=np.divide(q,A[:,:,None],out=np.zeros_like(q),where=A[:,:,None]>0);y=np.divide(-k,q,out=np.zeros_like(q),where=q!=0)
 mn=np.min(s0+np.minimum(x,y),axis=1);mx=np.max(s0+np.maximum(x,y),axis=1)
 return np.stack([mn,mx],1)*F+np.array([W/2,H/2])
def parallelogram(mid):
 c=mid[:,:,0];u=mid[:,:,1];v=mid[:,:,2];q=np.stack([c+a*u+b*v for a in (-1,1)for b in (-1,1)],2)
 z=q[:,:,:,2];safe=z.min((1,2))>NEAR
 with np.errstate(all='ignore'):p=q[:,:,:,:2]/z[:,:,:,None]
 box=np.stack([np.min(p,axis=(1,2)),np.max(p,axis=(1,2))],1)*F+np.array([W/2,H/2])
 return box,safe
def interval_axis_box(mn,mx):
 # Interval independently bounded x/y and visible z>=near. Per-control when all positive;
 # for near-plane spans use whole-span numerator interval because source interpolation depth crosses near.
 zlo=mn[:,:,2];zhi=mx[:,:,2];front=zlo.min(1)>NEAR
 denlo=np.maximum(zlo,NEAR);denhi=np.maximum(zhi,NEAR)
 A=np.stack([mn[:,:,:2]/denlo[:,:,None],mn[:,:,:2]/denhi[:,:,None],mx[:,:,:2]/denlo[:,:,None],mx[:,:,:2]/denhi[:,:,None]])
 L=down(np.min(A,axis=(0,2)));U=up(np.max(A,axis=(0,2)))
 # near-plane whole-source convex hull intervals, guaranteed even when control depth negative
 nlo=mn[:,:,:2].min(1);nhi=mx[:,:,:2].max(1);zh=np.maximum(zhi.max(1),NEAR)
 B=np.stack([nlo/NEAR,nlo/zh[:,None],nhi/NEAR,nhi/zh[:,None]])
 L=np.where(front[:,None],L,down(B.min(0)));U=np.where(front[:,None],U,up(B.max(0)))
 return np.stack([down(down(L*F)+[W/2,H/2]),up(up(U*F)+[W/2,H/2])],1)
def sphere(mid):
 # strong posed per-span enclosing sphere in camera space: center of control hull, max radius of rails.
 c=mid[:,:,0];u=mid[:,:,1];v=mid[:,:,2];C=c.mean(1)
 # largest singular value of 3x2 ellipse rails (not L1 or loose max).
 a=np.sum(u*u,axis=-1);b=np.sum(v*v,axis=-1);d=np.sum(u*v,axis=-1)
 r=np.sqrt(np.maximum(0,.5*(a+b+np.hypot(a-b,2*d))))
 R=np.max(np.linalg.norm(c-C[:,None,:],axis=-1)+r,axis=1)
 z=C[:,2];safe=z-R>NEAR
 # projected sphere extrema exact-real tangent circle x/z or y/z.
 with np.errstate(all='ignore'):
  den=z*z-R*R;h=C[:,:2]*z[:,None]/den[:,None]
  span=R[:,None]*np.sqrt(np.maximum(0,C[:,:2]**2+z[:,None]**2-R[:,None]**2))/den[:,None]
 return np.stack([h-span,h+span],1)*F+[W/2,H/2],safe
def lin_interval(h,L,U,k,A,B):
 # lower/upper of h*coord - k*coord. h integer pixel offset, k focal integer.
 p=h[:,None,:];x=down(np.minimum(p*L[:,:,None] if False else p*L,p*U)-up(k*B))
 y=up(np.maximum(p*L,p*U)-down(k*A))
 # First multiplication needs directed bound too; do not reuse optimistic rounded p*L.
 x=down(down(np.minimum(p*L,p*U))-up(k*B))
 y=up(up(np.maximum(p*L,p*U))-down(k*A))
 return x,y
def support_check(box,lo,hi):
 # Integer pixel boundary directly verifies all four control ellipses in exact-real camera interval.
 good=np.ones(len(box),bool)
 for upper in (False,True):
  h=box[:,int(upper),:]-[W/2,H/2]
  # q*h relation on each x/y coordinate; replicate z interval.
  A,B=lin_interval(h,lo[:,:,0,2,None],hi[:,:,0,2,None],F,lo[:,:,0,:2],hi[:,:,0,:2])
  C,D=lin_interval(h,lo[:,:,1,2,None],hi[:,:,1,2,None],F,lo[:,:,1,:2],hi[:,:,1,:2])
  E,G=lin_interval(h,lo[:,:,2,2,None],hi[:,:,2,2,None],F,lo[:,:,2,:2],hi[:,:,2,:2])
  r=A if upper else -B
  rhs=up(up(absmax(C,D)**2)+up(absmax(E,G)**2))
  ok=(r>=0)&(down(r*r)>=rhs)
  good &= ok.all((1,2))
 return good
def roundbox(box):
 z=np.clip(np.nan_to_num(box,nan=0.,posinf=1e9,neginf=-1e9),-1e9,1e9)
 return np.stack([np.floor(z[:,0]),np.ceil(z[:,1])],1).astype(np.int64)
def conservative(raw,lo,hi,mn,mx,safe,nearbox):
 front=mn[:,:,2].min(1)>NEAR;behind=mx[:,:,2].max(1)<=NEAR
 b=roundbox(raw);sel=front&safe&np.isfinite(raw).all((1,2));initial=sel.copy()
 if sel.any():
  ix=np.flatnonzero(sel);ok=support_check(b[ix],lo[ix],hi[ix]);bad=ix[~ok]
  if len(bad):
   b[bad,0]-=1;b[bad,1]+=1;ok=support_check(b[bad],lo[bad],hi[bad]);sel[bad[~ok]]=False
 b[~sel]=nearbox[~sel];b[behind,0]=1;b[behind,1]=0
 return b,dict(front=int(front.sum()),initial=int(initial.sum()),certified=int(sel.sum()),refused=int((front&~sel).sum()),near=int((~front&~behind).sum()),behind=int(behind.sum()))
def calc_bounds(mid,lo,hi):
 mn,mx=axis_intervals(lo,hi);nearbox=roundbox(interval_axis_box(mn,mx))
 # nearbox computed from directed interval divisions; widen one pixel for numerical quotient arithmetic and clipping.
 nearbox[:,0]-=1;nearbox[:,1]+=1
 front=mn[:,:,2].min(1)>NEAR;behind=mx[:,:,2].max(1)<=NEAR
 nearbox[behind,0]=1;nearbox[behind,1]=0
 methods={};times={};guards={}
 for name,fun in [('conic',lambda:(exact_ellipse(mid),front)),('parallelogram',lambda:parallelogram(mid)),('axis_interval',lambda:(interval_axis_box(mn,mx),front)),('sphere',lambda:sphere(mid))]:
  t0=time.perf_counter()
  with np.errstate(all='ignore'):raw,ok=fun()
  methods[name],guards[name]=conservative(raw,lo,hi,mn,mx,ok,nearbox);times[name]=time.perf_counter()-t0
 # strong best same-span common bound: intersection of two individually safe standard rectangles
 methods['best_standard']=np.stack([np.maximum(methods['parallelogram'][:,0],methods['axis_interval'][:,0]),np.minimum(methods['parallelogram'][:,1],methods['axis_interval'][:,1])],1)
 methods['best_all_standard']=np.stack([np.maximum(methods['best_standard'][:,0],methods['sphere'][:,0]),np.minimum(methods['best_standard'][:,1],methods['sphere'][:,1])],1)
 # whole-curve culling (same number of source curves, no per-span precision)
 z=methods['best_all_standard'].reshape(-1,8,2,2);valid=(z[:,:,0]<=z[:,:,1]).all(-1);zlo=np.min(np.where(valid[:,:,None],z[:,:,0],1e9),1);zhi=np.max(np.where(valid[:,:,None],z[:,:,1],-1e9),1)
 methods['whole_curve']=np.repeat(np.stack([zlo,zhi],1),8,axis=0).astype(np.int64)
 return methods,times,guards,nearbox
def tilebox(b):
 z=np.stack([np.maximum(b[:,0],0),np.minimum(b[:,1],[W,H])],1);valid=(z[:,1]>z[:,0]).all(1)
 L=np.floor_divide(z[:,0],TILE);U=np.floor_divide(z[:,1]+TILE-1,TILE)-1
 L[~valid]=1;U[~valid]=0
 return L,U,valid
def sampled_meshlet(mid):
 # Same tessellated vertices as CPU renderer, ideal current-pose refit vertex projection (strong discrete-only).
 t=np.linspace(0,1,7);B=np.stack([(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3],1);Q=np.einsum('rn,snkl->srkl',B,mid)
 ang=np.arange(12)*2*np.pi/12;V=Q[:,:,0,None,:]+Q[:,:,1,None,:]*np.cos(ang)[None,None,:,None]+Q[:,:,2,None,:]*np.sin(ang)[None,None,:,None]
 V=V.reshape(len(mid),-1,3)
 front=V[:,:,2].min(1)>NEAR;behind=V[:,:,2].max(1)<=NEAR
 with np.errstate(all='ignore'):
  p=V[:,:,:2]/V[:,:,2,None]*F+[W/2,H/2]
  exact=roundbox(np.stack([p.min(1),p.max(1)],1))
  mn=V.min(1);mx=V.max(1);zlo=np.maximum(mn[:,2],NEAR);zhi=np.maximum(mx[:,2],NEAR)
  a=np.stack([mn[:,:2]/zlo[:,None],mn[:,:2]/zhi[:,None],mx[:,:2]/zlo[:,None],mx[:,:2]/zhi[:,None]])
  aabb=roundbox(np.stack([a.min(0),a.max(0)],1)*F+[W/2,H/2])
 exact[:,0]-=1;exact[:,1]+=1;aabb[:,0]-=1;aabb[:,1]+=1
 # Ref triangle clipped near: use safe sampled AABB, including caps contained in sampled ellipse bounds.
 exact[~front]=aabb[~front];exact[behind,0]=1;exact[behind,1]=0;aabb[behind,0]=1;aabb[behind,1]=0
 return exact,aabb
def analyze(method,b,ref,prev):
 L,U,valid=tilebox(b);touched=ref[:,0]>0;visible=ref[:,1]>0
 # actual raster records tile extrema for coverage, visibility independent depth.
 tfail=touched&(~valid|np.any(ref[:,2:4]<L,axis=1)|np.any(ref[:,4:6]>U,axis=1))
 vfail=visible&(~valid|np.any(ref[:,6:8]<L,axis=1)|np.any(ref[:,8:10]>U,axis=1))
 link=np.sum(np.prod(np.maximum(U-L+1,0),axis=1))
 diag=np.linalg.norm(np.maximum(b[:,1]-b[:,0],0),axis=1)
 # proxy tiny-primitive eligibility, NOT a guarantee of preserving coverage or actual simplified geometry.
 small=valid&(diag<=8)
 if prev is None:hyst=small;sw=0;directsw=0
 else:
  old,old_direct=prev;hyst=valid&np.where(old,diag<=10,diag<=8)
  sw=np.count_nonzero(hyst!=old);directsw=np.count_nonzero(small!=old_direct)
 return dict(method=method,links=int(link),active=int(valid.sum()),false_positive_spans=int((valid&~touched).sum()),coverage_fail=int(tfail.sum()),visibility_fail=int(vfail.sum()),actual_touched_links=int(ref[:,0].sum()),actual_visible_links=int(ref[:,1].sum()),small8=int(small.sum()),small_hysteresis=int(hyst.sum()),switches=int(sw),direct_switches=int(directsw)),(hyst,small)
def run():
 prev={}
 for fr,t in enumerate(np.linspace(0,1,25)):
  P=scene(t);B,T=camera(t);mid,lo,hi=transform(P,B,T)
  methods,timing,guards,nearbox=calc_bounds(mid,lo,hi)
  t0=time.perf_counter();methods['sampled_vertices'],methods['sampled_aabb']=sampled_meshlet(mid);timing['sampled_refit']=time.perf_counter()-t0
  with open('frame.bin','wb')as f:np.array([len(mid)],np.uint32).tofile(f);mid.astype(np.float64).tofile(f)
  subprocess.run(['./raster','frame.bin','frame.out'],check=True)
  ref=np.fromfile('frame.out',np.int32).reshape(len(mid),10)
  for name,b in methods.items():
   rec,prev[name]=analyze(name,b,ref,prev.get(name));print(json.dumps(dict(frame=fr,t=t,spans=len(mid),**rec,guard=guards.get(name,{}),seconds=timing.get(name,0))),flush=True)
   assert rec['coverage_fail']==0 and rec['visibility_fail']==0
if __name__=='__main__':run()

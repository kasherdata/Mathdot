import numpy as np,json
from study import *
def split(B,t=.5):
 L=[B[0]];R=[B[-1]];x=B
 while len(x)>1:
  x=x[:-1]*(1-t)+x[1:]*t;L.append(x[0]);R.append(x[-1])
 return np.stack(L),np.stack(R[::-1])
def bez(q,a,b):
 h=b-a;z=q(np.array([a,b]));D=q(np.array([a,b]),1)
 return np.stack([z[0],z[0]+D[0]*h/3,z[1]-D[1]*h/3,z[1]])
def jac_bounds(A,B):
 # Bivariate hull in axial coordinate and linear animation parameter.
 W=np.stack([A,B]);D=3*np.diff(W,axis=1)
 C=D[:,:,0];U=W[:,:,1];V=W[:,:,2]
 c=C.mean((0,1));u=U.mean((0,1));v=V.mean((0,1))
 dc=np.max(np.linalg.norm(C-c,axis=-1));du=np.max(np.linalg.norm(U-u,axis=-1));dv=np.max(np.linalg.norm(V-v,axis=-1))
 rad=np.hypot(np.max(np.linalg.norm(U,axis=-1)),np.max(np.linalg.norm(V,axis=-1)))
 dr=np.hypot(du,dv)
 frame=np.hypot(np.max(np.linalg.norm(D[:,:,1],axis=-1)),np.max(np.linalg.norm(D[:,:,2],axis=-1)))
 # C' in local normalized axial parameter. Exact real cross lower via Weyl perturbation and triangle inequalities.
 base=np.linalg.svd(np.stack([np.cross(c,-u),np.cross(c,v)],1),compute_uv=False)[-1]
 lo=base-dc*rad-np.linalg.norm(c)*dr-frame*rad
 return float(lo)
def recurse(A,B,ax=0,t=0,maxd=7):
 l=jac_bounds(A,B)
 if l>1e-11:return (1,0,ax+t)
 if ax+t>=maxd:return (0,1,ax+t)
 if ax<=t:
  a,b=split(A);c,d=split(B);x=recurse(a,c,ax+1,t,maxd);y=recurse(b,d,ax+1,t,maxd)
 else:
  m=(A+B)/2;x=recurse(A,m,ax,t+1,maxd);y=recurse(m,B,ax,t+1,maxd)
 return x[0]+y[0],x[1]+y[1],max(x[2],y[2])
def run():
 rng=np.random.default_rng(128);angles=np.arange(1024)*2*PI/1024
 for k in ['smooth','curl','cross']:
  yes=no=depth=0;max_err=0;ort_err=[];npix=[];worst_norm=0;obs_min=1e9;eligible=0;count=0
  for j in range(5):
   q0=make(k,j,0);q1=make(k,j,1)
   for a,b in zip(KNOT[:-1],KNOT[1:]):
    x,y,d=recurse(bez(q0,a,b),bez(q1,a,b));yes+=x;no+=y;depth=max(depth,d)
   for t in np.linspace(0,1,11):
    q=make(k,j,t);s=np.sort(rng.uniform(0,1,96));th=rng.uniform(0,2*PI,len(s))
    W=q(s);D=q(s,1);C,U,V=np.moveaxis(W,-2,0);Cc,Us,Vs=np.moveaxis(D,-2,0)
    Ps=Cc+Us*np.cos(th[:,None])+Vs*np.sin(th[:,None]);Pv=-U*np.sin(th[:,None])+V*np.cos(th[:,None]);obs_min=min(obs_min,float(np.linalg.norm(np.cross(Ps,Pv),axis=-1).min()))
    for ci in range(3):
     eye,B=camera(ci,t);theta,span,ortho,ok,p,val=ring_support(q,s,eye,B);eligible+=ok.sum();count+=len(ok)
     a,b,c,D,e,f=[x[:,None]for x in p]
     zz=(a+b*np.cos(angles)+c*np.sin(angles))/(D+e*np.cos(angles)+f*np.sin(angles))
     hi=val(theta);lo=val(theta+span);orthhi=val(ortho);orthlo=val(ortho+PI)
     if ok.any():
      error=np.maximum(zz.max(1)-hi,lo-zz.min(1))*FOCAL
      max_err=max(max_err,float(error[ok].max()))
      assert error[ok].max()<1e-9
      ort_err.extend((np.maximum(hi-orthhi,orthlo-lo)*FOCAL)[ok]);npix.extend(((hi-lo)*FOCAL)[ok])
  print(json.dumps(dict(k=k,continuous_jacobian_pass_cells=yes,continuous_jacobian_unresolved=no,maxdepth=depth,sampled_jacobian_min=obs_min,support_accepted=int(eligible),support_queries=count,support_outside_dense_pixels=max_err,ortho_support_error_p95=float(np.percentile(ort_err,95)),ortho_support_error_max=float(np.max(ort_err)),screen_width_p95=float(np.percentile(npix,95)))))
 # projective ring control with denominator crossing, near-tangent, or degenerate ellipse
 for lab,D,e,f,K,J,H in [('safe',1,.1,.1,.1,.15,.01),('behind',.07,.1,.1,.1,.15,.01),('degenerate',1,.1,.1,0,0,0),('indeterminate',1,.1,.1,.03,.04,.05)]:
  eligible=D-np.hypot(e,f)>.08 and np.hypot(K,J)>1e-9 and abs(H)<.98*np.hypot(K,J)
  print(json.dumps(dict(control=lab,eligible=bool(eligible))))
if __name__=='__main__':run()

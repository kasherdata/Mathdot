import numpy as np,math
np.seterr(all='ignore')
def normalize(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)
def surf(u,v):
 h=.07*np.sin(2*np.pi*u)+.04*np.cos(4*np.pi*v+.3)
 return h,np.stack([.14*np.pi*np.cos(2*np.pi*u),-.16*np.pi*np.sin(4*np.pi*v+.3)],axis=-1)
def detail(q):
 u,v=np.moveaxis(q,-1,0);h=.025*np.sin(2*np.pi*(3*u+v))+.013*np.cos(2*np.pi*(u-3*v)+.6)
 return h,np.stack([.15*np.pi*np.cos(2*np.pi*(3*u+v))-.026*np.pi*np.sin(2*np.pi*(u-3*v)+.6),.05*np.pi*np.cos(2*np.pi*(3*u+v))+.078*np.pi*np.sin(2*np.pi*(u-3*v)+.6)],axis=-1)
def mask(x,mode):
 u,v=np.moveaxis(x,-1,0)
 if mode=='uniform':return np.ones_like(u)*.6,np.zeros_like(x)
 if mode=='zero':return np.zeros_like(u),np.zeros_like(x)
 # smooth periodic amplitude boundary
 f=.5+.5*np.sin(2*np.pi*u+.3)*np.cos(2*np.pi*v-.2)
 m=f*f*(3-2*f);df=np.stack([np.pi*np.cos(2*np.pi*u+.3)*np.cos(2*np.pi*v-.2),-np.pi*np.sin(2*np.pi*u+.3)*np.sin(2*np.pi*v-.2)],axis=-1)
 return m,df*(6*f*(1-f))[:,None]
def normal_from_gradient(A,n,p,typ=np.float64):
 A=typ(A);n=typ(n);p=typ(p)
 x,y=A[:,0],A[:,1];den=np.dot(x,np.cross(y,n))
 dual=np.stack([np.cross(y,n),np.cross(n,x)],axis=1)/den
 return normalize(n-p@dual.T)
def exact_normal(A,n,p):return normalize(np.cross(A[:,0]+p[:,0,None]*n,A[:,1]+p[:,1,None]*n))
def angle(a,b):return np.arctan2(np.linalg.norm(np.cross(a,b),axis=-1),np.sum(a*b,axis=-1))
def rnm(a,b):
 # shortest rotation +Z to a, b local; both in explicit Mikk tangent frame
 t=a+np.array([0,0,1]);u=b*np.array([-1,-1,1])
 return normalize(t*np.sum(t*u,axis=-1)[:,None]-u*t[:,2,None])
def legacy(a,b,m):
 # engine stores normal map xy unpacks then reconstructs positive z.
 xy=a[:,:2]*(1-m[:,None])+b[:,:2]*m[:,None]
 return normalize(np.c_[xy,np.sqrt(np.maximum(0,1-np.sum(xy*xy,axis=1)))])
def local_from_world(x,B):return x@B
def evaluate(A,T,mode,x):
 n=normalize(np.cross(A[:,0],A[:,1]));t=normalize(A[:,0]);b=np.cross(n,t);B=np.stack([t,b,n],axis=1)
 bh,bd=surf(x[:,0],x[:,1]);h,gd=detail(x@T.T);m,gm=mask(x,mode)
 cov=gd@T
 p0=bd+m[:,None]*cov;p=p0+h[:,None]*gm
 ref=exact_normal(A,n,p)
 base=normal_from_gradient(A,n,bd)
 detailworld=normal_from_gradient(A,n,cov)
 proper_detail=normal_from_gradient(A,n,m[:,None]*cov)
 # Legacy fixed base chart tangent ignores UV2 rotation/distortion; also blends away base.
 # detail authored normal is in nominal orthonormal UV chart; treating as base TBN is existing overlay.
 det_nom=normalize(np.c_[-gd,np.ones(len(gd))]);base_local=local_from_world(base,B)
 old=legacy(base_local,det_nom,m)@B.T
 rn=rnm(base_local,local_from_world(proper_detail,B))@B.T
 pd=normal_from_gradient(A,n,p0)
 candidate=normal_from_gradient(A,n,p)
 f32=normal_from_gradient(A,n,p,np.float32).astype(float)
 return [old,rn,pd,candidate,f32],ref,p,gd,m,h,gm
if __name__=='__main__':
 rng=np.random.default_rng(9193);x=rng.random((4096,2))
 matrices=[('identity',np.eye(2)),('rotate90',np.array([[0.,-1],[1,0]])),('mirror',np.array([[-1.,0],[0,1]])),('anisotropy',np.array([[4.,.5],[0,.25]])),('skew',np.array([[1.,1.2],[-.5,1.]])),('rank1',np.array([[1,1],[1,1.]]))]
 worlds=[('plane',np.array([[1.,0],[0,1],[0,0]])),('skewworld',np.array([[1.,.8],[.2,1],[.1,-.3]])),('stretched',np.array([[.15,.2],[0,3],[.05,.2]]))]
 for wn,A in worlds:
  for tn,T in matrices:
   for mode in ['uniform','boundary','zero']:
    out,ref,*_=evaluate(A,T,mode,x)
    es=[angle(a,ref) for a in out]
    print(wn,tn,mode,'angular RMS',*[round(float(np.sqrt(np.mean(e*e))),8) for e in es],'max',*[round(float(np.max(e)),8) for e in es])
    assert np.max(es[3])<1e-12
 # independently finite-difference geometry surface for 1024 positions incl mirrored and skew charts
 A=worlds[1][1];T=matrices[3][1];n=normalize(np.cross(A[:,0],A[:,1]));u=x[:1024]
 def P(u):
  b,_=surf(u[:,0],u[:,1]);d,_=detail(u@T.T);m,_=mask(u,'boundary')
  return u@A.T+(b+m*d)[:,None]*n
 eps=1e-6;du=np.array([eps,0]);dv=np.array([0,eps]);num=normalize(np.cross((P(u+du)-P(u-du))/(2*eps),(P(u+dv)-P(u-dv))/(2*eps)))
 out,ref,*_=evaluate(A,T,'boundary',u)
 print('independent finite difference max',np.max(angle(ref,num)))
 # fail-closed for geometric metric degeneracy; chart transform rank loss alone is legal for actual height composition.
 for A in [np.array([[1.,1.],[0,0],[0,0]]),np.array([[1.,1.],[0,1e-8],[0,0]]),np.zeros((3,2))]:
  s=np.linalg.svd(A,compute_uv=False);print('geometry refusal',s,'refused',s[0]<=0 or s[1]/s[0]<1e-3)
 # author coverage-only negative: constant detail height has no normal perturbation, physical mask amplitude has boundary slope.
 A=worlds[0][1];n=np.array([0.,0,1]);m,gm=mask(x,'boundary')
 datum=normal_from_gradient(A,n,.1*gm)
 print('constant positive height datum rim max',np.max(angle(datum,np.tile(n,(len(x),1)))))

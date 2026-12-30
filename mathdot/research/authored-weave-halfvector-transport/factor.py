from covariance import *
from scipy.optimize import least_squares
from dataclasses import replace
def lagfit(k,X=128.):
 x=np.geomspace(1,X,2000);init_t=np.geomspace(.003,3,k);init_w=np.ones(k)/k
 def fun(z):
  t=np.exp(z[:k]);w=np.exp(z[k:]);return x*(np.exp(-(x[:,None]-1)*t)@w)-1
 z=least_squares(fun,np.log(np.r_[init_t,init_w]),max_nfev=2000,ftol=1e-11,xtol=1e-11,gtol=1e-11).x
 t=np.exp(z[:k]);w=np.exp(z[k:]);ix=np.argsort(t);t,w=t[ix],w[ix]
 xx=np.geomspace(1,X,20000);e=xx*(np.exp(-(xx[:,None]-1)*t)@w)-1
 print('laplace',k,'t',t,'w',w,'mean,max rel',np.mean(abs(e)),max(abs(e)),'sumw',w.sum(),flush=True)
 return t,w
def smith_a(E,S,d):
 n=S['N']@d;t=S['T']@d;b=S['B']@d
 return np.sqrt(1+((E.rough_t*t)**2+(E.rough_b*b)**2)/np.maximum(n*n,1e-20))
def ndf(E,S,h):
 n=S['N']@h;t=S['T']@h;b=S['B']@h
 return np.where(n>0,1/(np.pi*E.rough_t*E.rough_b*np.maximum(1e-20,((t/E.rough_t)**2+(b/E.rough_b)**2+n*n)**2)),0.)
def fres(E,v,l,h):
 return E.spec+(1-E.spec)*(1-max(0.,np.dot(v,h)))**5
def make_features(E,S,D,A,t):
 w=np.sqrt(S['A']/len(S['A']))
 X=np.stack([(A[i]>0)[None,:]*np.exp(-t[:,None]*(smith_a(E,S,d)[None,:]-1)/2)*w[None,:] for i,d in enumerate(D)])
 return X,w
def lowbasis(X,w,r):
 Z=X.reshape(-1,X.shape[-1]);b0=w/np.linalg.norm(w);Z=Z-(Z@b0)[:,None]*b0[None,:]
 rng=np.random.default_rng(51);om=rng.normal(size=(Z.shape[1],r+8));Y=Z@om;Y=Z@(Z.T@Y);Q,_=np.linalg.qr(Y,mode='reduced');B=Q.T@Z;_,s,V=np.linalg.svd(B,full_matrices=False)
 U=np.c_[b0,V[:r-1].T];return np.linalg.qr(U,mode='reduced')[0]
def partbasis(S,lab):
 U=np.zeros((len(lab),len(np.unique(lab))));w=np.sqrt(S['A']/len(lab))
 for j,k in enumerate(np.unique(lab)):
  ids=np.flatnonzero(lab==k);U[ids,j]=w[ids]/np.linalg.norm(w[ids])
 return U
def htable(E,S,U,step=3,diag=False):
 th=np.r_[np.arange(0,90,step),90.];ph=np.arange(0,360,step*2);r=U.shape[1]
 if diag:
  P=U*U;indices=None
 else:
  ii,jj=np.triu_indices(r);P=U[:,ii]*U[:,jj];indices=(ii,jj)
 mats=[]
 for t in th:
  D=np.stack([ndf(E,S,dvec(t,p)) for p in ph]).astype(np.float32)
  M=D@P.astype(np.float32)
  mats.append(M)
 M=np.stack(mats);Q=M.astype(np.float16).astype(float)
 if not diag:
  # exact represented half errors vs F32 reference; add conservative diagonal shift bound using row sum norms.
  delta=np.abs(Q-M);R=np.zeros(M.shape[:2]+(r,r));R[:,:,ii,jj]=delta;R[:,:,jj,ii]=delta;shift=R.sum(3).max(2)+2e-6*np.max(abs(M),2)
 else:shift=np.zeros(M.shape[:2])
 return th,ph,Q,indices,shift
def hlookup(H,h,r):
 th,ph,Q,idx,shift=H
 # use actual uniform-ish az spacing; lookup handles phi equally spaced (step*2 divides360 in tested steps).
 q=lookup(Q,th,ph,h)
 if idx is None:return np.diag(np.maximum(q,0))
 M=np.zeros((r,r));ii,jj=idx;M[ii,jj]=q;M[jj,ii]=q;M+=np.eye(r)*lookup(shift,th,ph,h);return M
def exact_spec(E,S,v,l,av,al,t,w):
 h=unit(v+l);D=ndf(E,S,h);a=smith_a(E,S,v);b=smith_a(E,S,l);area=S['A']/len(S['A']);vis=(av>0)&(al>0);F=fres(E,v,l,h)/(4*max(1e-20,v[2]));exact=F*np.sum(area*D*vis*2/(a+b))
 X=(av>0)[None,:]*np.exp(-t[:,None]*(a[None,:]-1)/2)*np.sqrt(area)[None,:];Y=(al>0)[None,:]*np.exp(-t[:,None]*(b[None,:]-1)/2)*np.sqrt(area)[None,:]
 q=F*np.sum(w*((X*Y)@D));return h,D,F,exact,q,X,Y
def fitmacro(E,data):
 # generously fitted macro two tangent axes, many roughness lobes, nonnegative coefficients.
 settings=[(.04,.08),(.04,.2),(.06,.4),(.1,.1),(.1,.3),(.15,.5),(.25,.25),(.3,.6),(.5,.5),(.7,.9)]
 def feat(v,l):
  z=np.array([[0.,0,1]]);T=np.array([[1.,0,0],[0,1.,0]]);C=np.zeros((1,3));h=unit(v+l);vals=[]
  for at,ab in settings:
   for tt in T:
    N=z;TT=tt[None];B=np.cross(N,TT);e=replace(E,rough_t=at,rough_b=ab,sheen=0)
    f=local_brdf(e,N,TT,B,C,v,l)[0,0]*l[2];vals.append(f)
  return np.array(vals)
 F=np.stack([feat(x[0],x[1]) for x in data]);y=np.array([x[3] for x in data]);scale=np.maximum(y[:64],np.percentile(y[:64],15));coef,_=nnls(F[:64]/scale[:,None],y[:64]/scale)
 return F@coef,coef
def runfactor():
 for k in [4,6,8]:lagfit(k,128.)
 t,w=lagfit(6,128.)
 for kind in ['silk','linen','velvet','narrow']:
  E=fabric(kind);S=grid(E,64);th,ph,D,A=build_table(E,S,20);X,W=make_features(E,S,D,A,t);dat=[]
  for v,l in direction_set():
   av=direction_factor(E,S,v);al=direction_factor(E,S,l);h,dh,F,a,q,x,y=exact_spec(E,S,v,l,av,al,t,w);total=render_pair(E,S,v,l,av,al).mean(0);dat.append((v,l,h,a,q,x,y,dh,F,total))
  Aref=np.array([x[3] for x in dat]);Qref=np.array([x[4] for x in dat]);Tref=np.stack([x[-1] for x in dat]);scale=np.linalg.norm(Tref,axis=1);floor=np.maximum(Aref,np.percentile(Aref,20)*.1)
  def metrics(p,idx=slice(None)):
   d=abs(p[idx]-Aref[idx]);return [float(np.linalg.norm(d)/max(1e-20,np.linalg.norm(Aref[idx]))),float(np.mean(d/floor[idx])),float(np.max(d/floor[idx])),float(np.mean(np.sqrt(3)*d/np.maximum(1e-20,scale[idx]))),float(np.max(np.sqrt(3)*d/np.maximum(1e-20,scale[idx])))]
  print('factor baseline',kind,'laplace',metrics(Qref),'fraction total mean',np.mean(np.sqrt(3)*Aref/np.maximum(scale,1e-20)),flush=True)
  pred,coef=fitmacro(E,dat);print('factor fitted macro',kind,metrics(pred,slice(64,None)),flush=True)
  for mode,k in [('partition',4),('partition',8),('partition',16),('global',8),('global',16),('global',24)]:
   U=partbasis(S,clusters(S,k)) if mode=='partition' else lowbasis(X,W,k);r=U.shape[1]
   C=(X@U).reshape(len(th),len(ph),len(t),r).astype(np.float16).astype(float)
   H=htable(E,S,U,3,diag=(mode=='partition'))
   vals=[[],[],[]];neg=0;cert=0
   for v,l,h,a,q,x,y,dh,F,total in dat:
    ca=x@U;cb=y@U;M=U.T@(dh[:,None]*U);K1=np.sum(w*np.einsum('ki,ij,kj->k',ca,M,cb))*F
    da=lookup(C,th,ph,v);db=lookup(C,th,ph,l);K2=np.sum(w*np.einsum('ki,ij,kj->k',da,M,db))*F
    MH=hlookup(H,h,r);K3=np.sum(w*np.einsum('ki,ij,kj->k',da,MH,db))*F
    vals[0].append(max(0,K1));vals[1].append(max(0,K2));vals[2].append(max(0,K3));neg+=int(K3<0)
    # weighted Gram projection residual bound using Dmax and actual exact g vectors.
    rx=x-ca@U.T;ry=y-cb@U.T;bound=F*np.sum(w*np.max(dh)*(np.linalg.norm(rx,axis=1)*np.linalg.norm(y,axis=1)+np.linalg.norm(ca,axis=1)*np.linalg.norm(ry,axis=1)))
    cert+=int(abs(K1-q)>bound+1e-9)
   print('factor',kind,mode,k,'r',r,'metrics exact/dir/H',[metrics(np.array(v)) for v in vals],'negative',neg,'bound violation',cert,'H bytes approx',H[2].size*2,'dir bytes',C.size*2,flush=True)
if __name__=='__main__':runfactor()

from spectral import *
from scipy.interpolate import RegularGridInterpolator
def state_grid(n):
 if n==5:return np.array([0.,.25,1.,3.,8.]),np.array([0.,.15,.5,1.2,2.7]),np.array([0.,.15,.5,1.2,2.7])
 raise ValueError(n)
def as_params(G):
 m,o,d=G.T;b=o+d;frac=np.divide(o,b,out=np.zeros_like(b),where=b>0)
 return np.c_[m,b,frac]
def positive_basis(train,K):
 X=train.reshape(-1,len(LAM));norm=np.maximum(1e-12,np.linalg.norm(X,axis=1));Y=X/norm[:,None];best=None
 for seed in [72,183,491]:
  rng=np.random.default_rng(seed+K);W=rng.uniform(.2,.8,(len(Y),K));H=rng.uniform(.2,.8,(K,len(LAM)))*Y.mean()
  for _ in range(600):
   W*=((Y@H.T)+1e-20)/((W@H@H.T)+1e-20);H*=((W.T@Y)+1e-20)/((W.T@W@H)+1e-20)
   scale=np.maximum(1e-20,H.max(1));H/=scale[:,None];W*=scale[None,:]
  e=np.linalg.norm(W@H-Y)
  if best is None or e<best[0]:best=(e,H)
 _,H=best
 C=np.array([nnls(H.T,v)[0] for v in X]).reshape(train.shape[:-1]+(K,))
 return H,C
def interp_grid(axes,X,queries,pack=True,log=False):
 if log:
  # Positive log-linear spectrum interpolation. Coefficients with exact zero need log1p handling separately.
  Y=np.log(np.maximum(X,1e-20))
 else:Y=X
 if pack:Y=Y.astype(np.float16).astype(float)
 Q=RegularGridInterpolator(axes,Y,bounds_error=True)(queries)
 return np.exp(Q) if log else Q
def run_basis_grid():
 S=Skin();M=make_mis(S,.7,30000)
 ax=state_grid(5);G=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3)
 train=spectrum_data(S,M,as_params(G));grid=train.reshape(5,5,5,*train.shape[1:])
 q=qmc.Sobol(3,scramble=True,seed=681).random_base2(6);params=np.array([.1,.15,.1])+q*np.array([7.9,2.55,.85])
 coords=np.c_[params[:,0],params[:,1]*params[:,2],params[:,1]*(1-params[:,2])]
 test=spectrum_data(S,M,params)
 tr,te=lights();a,b=meta_lights(train[len(train)//2].sum(0));te.update({'metaA':a,'metaB':b})
 E=color(test,te);base=rgb_baseline(test,te);eval_errors('RGB',base,E)
 # Direct spectral grids: 3^3 subset versus full 5^3.
 ix=[0,2,4];direct3=grid[np.ix_(ix,ix,ix)];a3=tuple(x[ix] for x in ax)
 for label,AA,GG in [('direct3',a3,direct3),('direct5',ax,grid)]:
  for log in [False,True]:
   P=interp_grid(AA,GG,coords,True,log);eval_errors(label+('log' if log else 'linear'),color(P,te),E)
   print('grid energy',label,log,'bytes',GG.size*2,'max sum exit bins',P.sum(1).max(),'convex upper violations same path ignoring pack',np.sum(interp_grid(AA,GG,coords,False,log)<test-1e-10),flush=True)
 for K in [6,8,12,16]:
  H,C=positive_basis(train,K);C=C.reshape(5,5,5,*train.shape[1:-1],K)
  # positive basis and coefficient half packing. Oracle projection uses complete spectrum for comparison, not runtime.
  HP=H.astype(np.float16).astype(float)
  oracle=np.array([nnls(HP.T,x)[0] for x in test.reshape(-1,len(LAM))]).reshape(test.shape[:-1]+(K,))
  eval_errors('positive oracle'+str(K),color(oracle@HP,te),E)
  Cp=interp_grid(ax,C,coords,True)
  # Smooth coefficient chart log1p with per-component positive scale.
  z=C.reshape(-1,K);scale=np.array([np.median(v[v>1e-9]) if np.any(v>1e-9) else 1. for v in z.T]);scale=np.maximum(1e-8,scale)
  Hc=np.log1p(C/scale);P=interp_grid(ax,Hc,coords,True);Cl=np.maximum(0,np.expm1(P)*scale)
  for k,Q in [('linear',Cp),('log1p',Cl)]:
   Y=Q@HP
   # Direct runtime evaluation in XYZ is exactly same as basis reconstruction, with precomputed authored-light integral weights.
   Lw=np.stack(list(te.values()))[:,:,None]*cie(LAM)[None,:,:]
   BW=np.einsum('kw,lwc->klc',HP,Lw);P0=np.einsum('...k,klc->...lc',Q,BW)
   print('basis direct eval delta',np.max(abs(P0-color(Y,te))),flush=True)
   eval_errors('basis grid '+str(K)+k,P0,E)
   print('basis grid budget',K,k,'bytes',2*(C.size+H.size)+(4*K if k=='log1p' else 0),'min reconstructed',Y.min(),'max sum exit bins',Y.sum(1).max(),flush=True)
if __name__=='__main__':run_basis_grid()

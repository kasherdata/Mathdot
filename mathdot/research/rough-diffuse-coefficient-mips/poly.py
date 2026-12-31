"""Positive endpoint- and furnace-constrained polynomial for EON residual.
Test whether lower-degree fits are actually preferable to published quartic."""
from closure import *
from scipy.optimize import linprog
def basisbern(x,n):return np.column_stack([comb(n,k)*x**k*(1-x)**(n-k) for k in range(n+1)])
def run():
 mu=np.linspace(0,1,40001);truth=h_exact(mu);train=mu[::4]
 for n in [2,3,4,5]:
  B=basisbern(train,n);g=h_exact(train)
  # minimax scalar h fit, nonnegative coefficients bounded AL. Endpoints and exact cos-weighted mean.
  A=np.column_stack([B,-np.ones(len(B))]);C=np.column_stack([-B,-np.ones(len(B))])
  moments=2*(np.arange(n+1)+1)/((n+1)*(n+2))
  res=linprog(np.r_[np.zeros(n+1),1],A_ub=np.vstack([A,C]),b_ub=np.r_[g,-g],
    A_eq=np.array([np.r_[moments,0]]),b_eq=[D],bounds=[(0,0)]+[(0,AL)]*(n-1)+[(AL,AL),(0,None)],method='highs')
  if not res.success:print(n,res.message);continue
  coeff=res.x[:-1];pred=basisbern(mu,n)@coeff
  uv=qmc.Sobol(4,scramble=True,seed=9).random_base2(16);V=direction(uv[:,0],uv[:,1]*2*PI);L=direction(uv[:,2],uv[:,3]*2*PI)
  C=coef(1.,np.ones(3));R=evaluate(C,basis(V,L))*L[:,1,None]
  fn=lambda u:basisbern(np.asarray(u).reshape(-1),n)@coeff
  P=evaluate(C,basis(V,L,fn))*L[:,1,None]
  Q=evaluate(C,basis(V,L,h_pub))*L[:,1,None]
  print('degree',n,'coeff',coeff.tolist(),'h max',np.max(abs(pred-truth)),'radiance RMS',norm(P,R),'radiance max',np.max(abs(P-R)),'published RMS',norm(Q,R),'published max',np.max(abs(Q-R)),flush=True)
if __name__=='__main__':run()

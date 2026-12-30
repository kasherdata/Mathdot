from spatial import *
def groups(P,W,K,isotropic=False):
 m=W.sum();mean=np.sum(P*W[:,None],axis=0)/max(1e-30,m)
 rad=np.linalg.norm(P-(0 if isotropic else mean),axis=1);ix=np.argsort(rad);p=P[ix];w=W[ix]/max(1e-30,m);b=np.cumsum(w);a=b-w
 out=[]
 for j in range(K):
  q=np.maximum(0,np.minimum((j+1)/K,b)-np.maximum(j/K,a))
  if q.sum()<=1e-20:continue
  if isotropic:
   u=np.zeros(2);C=np.eye(2)*np.sum(q*np.sum(p*p,axis=1))/(2*q.sum())
  else:u,C=moment(p,q)
  out.append((q.sum()*m,u,C))
 return out
def mixture(G,ks,N):
 out=np.zeros(len(ks),complex)
 for w,u,C in G:out+=w/N*np.exp(1j*(ks@u)-.5*np.einsum('ki,ij,kj->k',ks,C,ks))
 return out
def run_compound():
 for depth,c in [(.3,0),(1,1),(2,2)]:
  S=preset(depth,c);mu=.7
  A=trace(S,mu,120000,seed=201,mode='black');B=trace(S,.5,200000,seed=301,mode='bottom');C=trace(S,mu,120000,seed=401,mode='full');D=trace(S,mu,120000,seed=701,mode='full')
  P0,W0,_=part(A,'top');PT,WT,_=part(A,'bottom');PR,WR,_=part(B,'bottom');PU,WU,_=part(B,'top')
  PF,WF,OF=part(C,'top');PG,WG,OG=part(D,'top')
  ks=np.array([[k,0] for k in [0,.05,.1,.2,.4,.8,1.6,3.2,6.4,12.8]]+[[0,k] for k in [.1,.4,1.6,6.4]])
  bh=char(P0,W0,ks,A['N']);th=char(PT,WT,ks,A['N']);rh=char(PR,WR,ks,B['N']).real;uh=char(PU,WU,ks,B['N']).real
  mixtures={}
  for k in [1,2,4]:
   mixtures[k]=[mixture(groups(p,w,k,isotropic),ks,n) for p,w,isotropic,n in [(P0,W0,False,A['N']),(PT,WT,False,A['N']),(PR,WR,True,B['N']),(PU,WU,True,B['N'])]]
  for rho in [.45,.75,.93]:
   truth=char(PF,WF*rho**OF,ks,C['N']);ind=char(PG,WG*rho**OG,ks,D['N']);exact=bh+rho*th*uh/(1-rho*rh)
   print('compound',depth,c,rho,'exact port and MC floor',np.linalg.norm(exact-truth)/np.linalg.norm(truth),np.linalg.norm(ind-truth)/np.linalg.norm(truth),flush=True)
   for k,(b,t,r,u) in mixtures.items():
    pred=bh+rho*t*u/(1-rho*r);full=b+rho*t*u/(1-rho*r)
    low=np.linalg.norm(ks,axis=1)<=.4
    print('mixture',depth,c,rho,k,'Gaussian compound with exact/approx black all',np.linalg.norm(pred-truth)/np.linalg.norm(truth),np.linalg.norm(full-truth)/np.linalg.norm(truth),'low',np.linalg.norm((pred-truth)[low])/np.linalg.norm(truth[low]),np.linalg.norm((full-truth)[low])/np.linalg.norm(truth[low]),flush=True)
if __name__=='__main__':run_compound()

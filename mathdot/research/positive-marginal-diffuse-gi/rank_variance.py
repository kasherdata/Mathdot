from compression import *

def compress_rank(sc,K,tol,maxrank):
 groups=[np.flatnonzero(sc['group']==g) for g in np.unique(sc['group'])]
 blocks=[];out=K.copy();stored=visits=cnz=0;ranks=[]
 def split(I):
  p=sc['P'][I];a=np.argmax(np.ptp(p,axis=0));j=I[np.argsort(p[:,a],kind='stable')];k=len(j)//2;return j[:k],j[k:]
 def rec(I,J):
  nonlocal stored,visits,cnz
  X=K[np.ix_(I,J)];nz=np.count_nonzero(X);m,n=X.shape
  if nz==0:return
  rs=X.sum(1);cs=X.sum(0);M=rs.sum();Y=np.outer(rs,cs)/M
  leak=np.any((X==0)&(Y>0))
  if not leak:
   for rank in range(1,maxrank+1):
    if nz<=rank*(m+n)+4:break
    R=X-Y;l1r=.5*np.sum(abs(R),axis=1);l1c=.5*np.sum(abs(R),axis=0)
    metric=max(np.max(l1r/sc['A'][I]),np.max(l1c/sc['A'][J]))
    if metric<=tol:
     gR=np.max(np.divide(l1r,rs,out=np.zeros_like(rs),where=rs>0));gC=np.max(np.divide(l1c,cs,out=np.zeros_like(cs),where=cs>0))
     Q=cs/M;P=rs/M
     row=np.divide(R,rs[:,None],out=np.zeros_like(R),where=rs[:,None]>0);col=np.divide(R,cs[None,:],out=np.zeros_like(R),where=cs[None,:]>0)
     chiR=np.max(np.sum(np.divide(row*row,Q[None,:],out=np.zeros_like(R),where=Q[None,:]>0),axis=1));chiC=np.max(np.sum(np.divide(col*col,P[:,None],out=np.zeros_like(R),where=P[:,None]>0),axis=0))
     out[np.ix_(I,J)]=Y;out[np.ix_(J,I)]=Y.T;blocks.append((I,J,rs,cs,M,gR,gC,l1r,l1c,chiR,chiC));stored+=rank*(m+n)+4;visits+=2*rank*(m+n);cnz+=2*nz;ranks.append(rank);return
    if rank==maxrank:break
    U,S,V=np.linalg.svd(R,full_matrices=False)
    u=U[:,0].copy();v=V[0].copy()
    # force zero sum in active rows/cols, no leakage across pruned zero support
    mask=rs>0;u[~mask]=0;u[mask]-=u[mask].mean()
    mask=cs>0;v[~mask]=0;v[mask]-=v[mask].mean()
    Z=S[0]*np.outer(u,v);neg=Z<0
    if not np.any(neg):break
    scale=min(1.,float(np.min(Y[neg]/(-Z[neg])))*.999999)
    if scale<1e-5:break
    Y=Y+scale*Z
  if max(m,n)>=6 and min(m,n)>=2 and nz>m+n+4:
   if m>=n:
    A,B=split(I);rec(A,J);rec(B,J)
   else:
    A,B=split(J);rec(I,A);rec(I,B)
   return
  stored+=nz;visits+=2*nz
 for i,I in enumerate(groups):
  nz=np.count_nonzero(K[np.ix_(I,I)]);stored+=np.count_nonzero(np.triu(K[np.ix_(I,I)]));visits+=nz
  for J in groups[i+1:]:rec(I,J)
 return out,blocks,stored,visits,ranks
def chi_bound(sc,blocks,X):
 er=np.zeros_like(X);er2=np.zeros_like(X)
 for I,J,rs,cs,M,gR,gC,l1r,l1c,cR,cC in blocks:
  q=cs/M;p=rs/M;mu=q@X[J];nu=p@X[I]
  v=q@((X[J]-mu)**2);w=p@((X[I]-nu)**2)
  r=rs[:,None]*np.minimum(gR*np.ptp(X[J],axis=0),np.sqrt(cR*v))
  c=cs[:,None]*np.minimum(gC*np.ptp(X[I],axis=0),np.sqrt(cC*w))
  er[I]+=r;er[J]+=c;er2[I]+=rs[:,None]*(gR*np.ptp(X[J],axis=0));er2[J]+=cs[:,None]*(gC*np.ptp(X[I],axis=0))
 return er*sc['rho']/sc['A'][:,None],er2*sc['rho']/sc['A'][:,None]
def test_rank():
 for name in ['furnished','alcove']:
  sc=scene(name);K=build(sc,13,177);E=sources(sc,name);B=[exact(sc,K,e) for e in E];W,grp,gs=responses(sc,K);F=K/sc['A'][:,None];rho=sc['rho'];nz=np.count_nonzero(K);uniq=np.count_nonzero(np.triu(K))
  for grouping in ['4x4','surface']:
   if grouping=='surface':sc['group']=sc['surf']
   for rank in [1,2,3]:
    Kc,blocks,stored,visits,ranks=compress_rank(sc,K,.012,rank)
    rr=[];bad=0
    for e,y in zip(E,B):
     z,x=solve_tail(sc,K,Kc,e,1);er,er2=chi_bound(sc,blocks,x)
     actual=np.abs(rho*((F-Kc/sc['A'][:,None])@x));bad+=np.count_nonzero(actual>er+1e-10)
     a=prop(W,grp,gs,er);b=prop(W,grp,gs,er2)
     bad+=np.count_nonzero(np.abs(z-y)>a+1e-9)
     rr.append([np.linalg.norm(z-y)/np.linalg.norm(y-e),np.max(a)/np.max(y),np.max(b)/np.max(y)])
    r=np.array(rr)
    print(name,grouping,'rank',rank,'ranks',np.unique(ranks,return_counts=True),'scalar store',stored/uniq,'visits',visits/nz,'row drift',np.max(abs(Kc.sum(1)-K.sum(1))),'min',Kc.min(),'unsupported',np.count_nonzero((K==0)&(Kc>0)),'mean',r.mean(0),'max',r.max(0),'admit2%',np.sum(r[:,1:]<=.02,0),'bad',bad,flush=True)
if __name__=='__main__':test_rank()

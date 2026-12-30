from core import *

def compress(sc,K,tol,support=True):
 groups=[np.flatnonzero(sc['group']==g) for g in np.unique(sc['group'])]
 blocks=[];out=K.copy();sv=K.copy();stored=0;visits=0;nonzero=0;exactnz=0;compressedpairs=0;supportfails=0
 def split(I):
  p=sc['P'][I];a=np.argmax(np.ptp(p,axis=0));j=I[np.argsort(p[:,a],kind='stable')];k=len(j)//2
  return j[:k],j[k:]
 def rec(I,J):
  nonlocal stored,visits,nonzero,exactnz,compressedpairs,supportfails
  X=K[np.ix_(I,J)];nz=np.count_nonzero(X);m,n=X.shape
  if nz==0:return
  rs=X.sum(1);cs=X.sum(0);M=rs.sum();Y=np.outer(rs,cs)/M
  l1r=np.sum(abs(X-Y),axis=1)*.5;l1c=np.sum(abs(X-Y),axis=0)*.5
  gR=np.max(np.divide(l1r,rs,out=np.zeros_like(rs),where=rs>0));gC=np.max(np.divide(l1c,cs,out=np.zeros_like(cs),where=cs>0))
  metric=max(np.max(l1r/sc['A'][I]),np.max(l1c/sc['A'][J]))
  leak=np.any((X==0)&(Y>0))
  if nz>m+n+2 and metric<=tol and (not support or not leak):
   out[np.ix_(I,J)]=Y;out[np.ix_(J,I)]=Y.T
   U,S,V=np.linalg.svd(X,full_matrices=False);zz=S[0]*np.outer(U[:,0],V[0])
   # positive rank-one Frobenius best (sign of both consistent), roundoff clip
   zz=np.maximum(0,zz);sv[np.ix_(I,J)]=zz;sv[np.ix_(J,I)]=zz.T
   blocks.append((I,J,rs,cs,M,gR,gC,l1r,l1c));stored+=m+n+2;visits+=2*(m+n);nonzero+=2*nz;compressedpairs+=1
   return
  if leak:supportfails+=1
  if max(m,n)>=6 and min(m,n)>=2 and nz>m+n+2:
   if m>=n:
    A,B=split(I);rec(A,J);rec(B,J)
   else:
    A,B=split(J);rec(I,A);rec(I,B)
   return
  stored+=nz;visits+=2*nz;exactnz+=2*nz
 for i,I in enumerate(groups):
  nz=np.count_nonzero(K[np.ix_(I,I)]);stored+=np.count_nonzero(np.triu(K[np.ix_(I,I)]));visits+=nz;exactnz+=nz
  for J in groups[i+1:]:rec(I,J)
 scal=np.minimum(1,sc['A']/np.maximum(1e-30,sv.sum(1)));sv2=sv*scal[:,None]*scal
 return out,sv,sv2,blocks,stored,visits,nonzero,exactnz,supportfails
def error_bound(sc,blocks,X,rowspecific=False):
 err=np.zeros_like(X)
 for I,J,rs,cs,M,gR,gC,l1r,l1c in blocks:
  r=np.ptp(X[J],axis=0);c=np.ptp(X[I],axis=0)
  err[I]+=(l1r if rowspecific else gR*rs)[:,None]*r
  err[J]+=(l1c if rowspecific else gC*cs)[:,None]*c
 return err*sc['rho']/sc['A'][:,None]
def responses(sc,K):
 F=K/sc['A'][:,None];grp=sc['surf'];groups=np.unique(grp);Y=np.eye(len(groups))[grp];rho=sc['rho']
 W=np.stack([solve(np.eye(len(F))-rho[:,i,None]*F,Y) for i in range(3)],2)
 return W,grp,groups
def prop(W,grp,groups,err):
 z=np.stack([np.max(err[grp==g],axis=0) for g in groups])
 return np.einsum('ngc,gc->nc',W,z)
def apply_blocks(K,blocks,X):
 # exact residual sparse matrix + low rank contributions, verify stored factor matvec
 rem=K.copy();Y=np.zeros_like(X)
 for I,J,rs,cs,M,*_ in blocks:
  rem[np.ix_(I,J)]=0;rem[np.ix_(J,I)]=0
  Y[I]+=rs[:,None]*((cs@X[J])/M);Y[J]+=cs[:,None]*((rs@X[I])/M)
 return rem@X+Y
def solve_tail(sc,K0,K1,E,depth):
 F=K0/sc['A'][:,None];rho=sc['rho'];B=E.copy();term=E.copy()
 for _ in range(depth):
  term=rho*(F@term)
  if _<depth-1:B+=term
 C=exact(sc,K1,term)
 if depth==0:return C,C
 return B+C,C
def metrics(sc,K,Kc,Ks,blocks,Es,Bs,Ws,grp,groups):
 F=K/sc['A'][:,None];Fc=Kc/sc['A'][:,None];rho=sc['rho'];q=np.max(rho*F.sum(1)[:,None])
 R=[];boundsbad=0;certbad=0;corrbad=0;merr=0
 for E,B in zip(Es,Bs):
  den=np.linalg.norm(B-E);scale=np.max(B);rr=[]
  for depth in [0,1,2]:
   Y,X=solve_tail(sc,K,Kc,E,depth)
   err=error_bound(sc,blocks,X);e2=error_bound(sc,blocks,X,True)
   discrepancy=np.abs(rho*((F-Fc)@X))
   boundsbad+=np.count_nonzero(discrepancy>err+1e-10)+np.count_nonzero(discrepancy>e2+1e-10)
   trueerr=np.abs(Y-B)
   env=prop(Ws,grp,groups,err);env2=prop(Ws,grp,groups,e2)
   certbad+=np.count_nonzero(trueerr>env+1e-9)+np.count_nonzero(trueerr>env2+1e-9)
   rr.extend([np.linalg.norm(Y-B)/max(1e-12,den),np.max(trueerr)/scale,np.max(env)/scale,np.max(env2)/scale,np.max(err)/((1-q)*scale)])
  Y,_=solve_tail(sc,K,Kc,E,0)
  # one exact residual correction + compressed inverse
  r=E+rho*(F@Y)-Y;YY=Y+exact(sc,Kc,r)
  corrbad+=np.count_nonzero(YY< -1e-10)
  r2=E+rho*(F@YY)-YY
  trueerr2=np.abs(YY-B);env3=prop(Ws,grp,groups,abs(r2))
  certbad+=np.count_nonzero(trueerr2>env3+1e-9)
  sv=exact(sc,Ks,E)
  rr+=[np.linalg.norm(YY-B)/max(1e-12,den),np.max(trueerr2)/scale,np.max(env3)/scale,np.linalg.norm(sv-B)/max(1e-12,den)]
  # compressed matrix action verification
  if len(R)==0:merr=np.max(np.abs(apply_blocks(K,blocks,B)-Kc@B))
  R.append(rr)
 return np.array(R),boundsbad,certbad,corrbad,merr
def run():
 for name in ['furnished','alcove']:
  sc,K,E,B=scene_data(name);W,grp,gs=responses(sc,K);N=len(K);q=np.max(sc['rho']*(K.sum(1)/sc['A'])[:,None]);nz=np.count_nonzero(K);unique=np.count_nonzero(np.triu(K))
  print(name,'K nnz',nz,'unique',unique,'q',q,'region resolve storage',W.size,flush=True)
  for tol in [.0005,.0015,.004,.012,.04]:
   Kc,sv,sv2,blocks,stored,visits,cnz,exnz,reject=compress(sc,K,tol)
   row=np.max(abs(Kc.sum(1)-K.sum(1)));leak=np.count_nonzero((K==0)&(Kc>0))
   R,bad,cert,cb,mm=metrics(sc,K,Kc,sv2,blocks,E,B,W,grp,gs)
   print(name,'tol',tol,'blocks',len(blocks),'compressed nnz',cnz,'values/unique',stored/unique,'arith visit/nnz',visits/nz,'row drift',row,'new unsupported',leak,'SVD row max',np.max(sv.sum(1)/sc['A']),'cap mass removed',1-sv2.sum()/sv.sum(),flush=True)
   print('mean',np.round(R.mean(0),6),'max',np.round(R.max(0),6),'bad',bad,cert,cb,'matvec err',mm,flush=True)
   print('admit 2% output-bound [depth0,1,2,corr] region gamma',np.sum(R[:,[2,7,12,17]]<=.02,axis=0),'row L1 depth0,1,2',np.sum(R[:,[3,8,13]]<=.02,axis=0),flush=True)
  # direct simple 1,2,4,8 bounces baseline
  F=K/sc['A'][:,None]
  for d in [1,2,4,8]:
   er=[]
   for x,y in zip(E,B):
    z=x.copy()
    for j in range(d):z=x+sc['rho']*(F@z)
    er.append(np.linalg.norm(z-y)/np.linalg.norm(y-x))
   print(name,'truncated',d,'mean',np.mean(er),'max',max(er),flush=True)
if __name__=='__main__':run()

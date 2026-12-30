from model import *
def part(R,which):
 sel=R['bottom'] if which=='bottom' else R['escape']&(R['side']==1)
 return R['p'][sel,:2],R['w'][sel],R['order'][sel]
def moment(P,W):
 m=np.sum(W);mean=np.sum(P*W[:,None],axis=0)/max(1e-30,m);Q=P-mean
 return mean,(Q.T*W)@Q/max(1e-30,m)
def char(P,W,ks,N):
 # blocks to avoid large path-frequency array; k units rad/mm.
 return np.array([np.sum(W*np.exp(1j*(P@k)))/N for k in ks])
def run_spatial():
 for depth,c in [(.3,0),(1,1),(2,2)]:
  S=preset(depth,c)
  for mu in [.35,.7,.95]:
   A=trace(S,mu,110000,seed=201,mode='black');B=trace(S,.5,200000,seed=301,mode='bottom');C=trace(S,mu,120000,seed=401,mode='full');D=trace(S,mu,120000,seed=701,mode='full')
   P0,W0,_=part(A,'top');PT,WT,_=part(A,'bottom');PR,WR,_=part(B,'bottom');PU,WU,_=part(B,'top')
   PF,WF,OF=part(C,'top');PG,WG,OG=part(D,'top')
   bt=bottom_mass(A);br=bottom_mass(B);bu=WU.sum()/B['N']
   mt,ct=moment(PT,WT);mr,cr=moment(PR,WR);mu0,cu=moment(PU,WU)
   # Physical isotropic return/exit moments symmetrized, not arbitrary averaging of incident T.
   cr=np.eye(2)*np.trace(cr)/2;cu=np.eye(2)*np.trace(cu)/2
   ks=np.array([[k,0] for k in [0,.05,.1,.2,.4,.8,1.6,3.2,6.4,12.8]]+[[0,k] for k in [.1,.4,1.6,6.4]])
   bh=char(P0,W0,ks,A['N']);th=char(PT,WT,ks,A['N']);rh=char(PR,WR,ks,B['N']).real;uh=char(PU,WU,ks,B['N']).real
   for rho in [.15,.45,.75,.93]:
    W=WF*rho**OF;G=WG*rho**OG;truth=char(PF,W,ks,C['N']);ind=char(PG,G,ks,D['N']);pred=bh+rho*th*uh/(1-rho*rh)
    M=rho*bt*bu/(1-rho*br);mean=mt;cov=ct+cu+(rho*br/(1-rho*br))*cr
    gaussian=bh+M*np.exp(1j*(ks@mean)-.5*np.einsum('ki,ij,kj->k',ks,cov,ks))
    local=np.full_like(pred,pred[0]);low=np.linalg.norm(ks,axis=1)<=.4
    def err(P,sel):return np.linalg.norm((P-truth)[sel])/max(1e-20,np.linalg.norm(truth[sel]))
    sel=OF>0;realmean,realcov=moment(PF[sel],W[sel]);r2=np.dot(mean,mean)+np.trace(cov);realr2=np.dot(realmean,realmean)+np.trace(realcov)
    tails=[]
    for r in [.5,1,2,4,8,16]:
     w=W[sel];actual=np.sum(w*(np.linalg.norm(PF[sel],axis=1)>r))/max(1e-30,w.sum())
     tails.append((r,actual,min(1,r2/(r*r))))
    print('spatial',depth,c,mu,rho,'energy truth/factor',truth[0].real,pred[0].real,'all factor/Gauss/local/MC L2',np.round([err(x,np.ones(len(ks),bool)) for x in [pred,gaussian,local,ind]],6),'low',np.round([err(x,low) for x in [pred,gaussian,local,ind]],6),'unfinished',C['unresolved'],flush=True)
    print('moments',depth,c,mu,rho,'mean predicted/actual',mean,realmean,'variance predicted/actual',np.diag(cov),np.diag(realcov),'RMS displacement',np.sqrt(r2),np.sqrt(realr2),'tails actual/bound',[(r,round(a,4),round(b,4)) for r,a,b in tails],flush=True)
if __name__=='__main__':run_spatial()

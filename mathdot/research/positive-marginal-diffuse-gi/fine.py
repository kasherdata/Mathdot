from compression import *

def fine():
 sc=scene('furnished',step=.31);K=build(sc,13,367);E=sources(sc,'furnished');E=[E[0],E[8],E[15],E[16],E[19]];B=[exact(sc,K,e) for e in E];nz=np.count_nonzero(K);un=np.count_nonzero(np.triu(K));W,grp,gs=responses(sc,K)
 print('fine patches',len(K),'nonzeros',nz,'unique',un,'dense bytes fp32',len(K)**2*4,'symmetric sparse value bytes fp32',un*4,flush=True)
 for grouping in ['4x4','whole surface']:
  if grouping=='whole surface':sc['group']=sc['surf']
  Kc,sv,sv2,blocks,stored,visits,*_=compress(sc,K,.012)
  r=[]
  for e,z in zip(E,B):
   y,x=solve_tail(sc,K,Kc,e,2);err=error_bound(sc,blocks,x);env=prop(W,grp,gs,err)
   r.append([np.linalg.norm(y-z)/np.linalg.norm(z-e),np.max(abs(y-z))/np.max(z),np.max(env)/np.max(z)])
  print(grouping,'compressed blocks',len(blocks),'stored',stored/un,'visits',visits/nz,'values-only bytes',stored*4,'mean/max',np.mean(r,0),np.max(r,0),'cert violations',np.sum(np.array(r)[:,1]>np.array(r)[:,2]+1e-10),flush=True)
if __name__=='__main__':fine()

import numpy as np,struct
from generate import extract,unit
for k in ['carved','torus','lobes','seam']:
 P,N,F=extract('torus'if k=='seam'else k,24)
 chart=np.zeros(len(P),np.int32)
 if k=='seam':
  reg=(P[F].mean(1)[:,0]>0).astype(int);M={};a=[];n=[];c=[];G=[]
  for t,r in zip(F,reg):
   q=[]
   for v in t:
    key=(int(v),int(r))
    if key not in M:M[key]=len(a);a.append(P[v]);n.append(N[v]);c.append(r)
    q.append(M[key])
   G.append(q)
  P=np.array(a);N=np.array(n);chart=np.array(c,np.int32);F=np.array(G,int)
 UV=np.stack([P[:,0]*2.1+P[:,1]*.3,P[:,2]*2.1+P[:,1]*.2],-1);UV[:,0]+=chart*3.37
 C=.5+.27*np.stack([np.sin(22*P[:,0]+17*P[:,2]),np.cos(19*P[:,1]-7*P[:,0]),np.sin(23*P[:,2]+5*P[:,1])],-1);C[chart>0]=C[chart>0][:,::-1]*.75+.1
 A=np.concatenate([N,UV,C],1)
 P=P.astype(np.float32);A=A.astype(np.float32);F=F.astype(np.uint32)
 np.savez(k+'.npz',P=P,A=A,F=F,chart=chart)
 open(k+'.src','wb').write(struct.pack('<II',len(P),F.size)+P.tobytes()+A.tobytes()+F.tobytes())
 print(k,len(P),len(F),len(np.unique(P,axis=0)))

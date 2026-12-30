import numpy as np,json,time
from minjerk import MinJerk
from study import mesh,Ref,Chain,guard,correct,jac,cofactor_norm,error,ang,unit
def table(ch,s,h=2e-6):
 C,R,K,L=ch.data(s);Cp,Rp,Kp,Lp=ch.data(s+h);Cm,Rm,Km,Lm=ch.data(s-h)
 E=R[:,:,:2];dC=(Cp-Cm)/(2*h);dE=(Rp[:,:,:2]-Rm[:,:,:2])/(2*h);dK=(Kp-Km)/(2*h);dL=(Lp-Lm)/(2*h)
 return np.concatenate([C,E.reshape(-1,6),K,L[:,None],dC,dE.reshape(-1,6),dK,dL[:,None]],1)
def model(P,N,T):
 C=T[:,:3];E=T[:,3:9].reshape(-1,3,2);K=T[:,9:11];L=T[:,11];dC=T[:,12:15];dE=T[:,15:21].reshape(-1,3,2);dK=T[:,21:23];dL=T[:,23]
 inv=1/np.sqrt(L);q=P[:,:2]*inv[:,None];dq=q*(-.5*dL/L)[:,None]
 k=np.linalg.norm(K,axis=1);small=k<1e-9;a=K/np.maximum(k[:,None],1e-30);kdir=unit(dK);a=np.where(small[:,None],kdir,a)
 x=np.sum(a*q,axis=1);rad=1-2*k*x;assert rad.min()>0
 y=2*x/(1+np.sqrt(rad));den=1-k*y
 z=q+.5*K*y[:,None]**2
 # derivative without division by curvature magnitude: k*x'=(K'-a*k') dot q + K dot q'.
 kp=np.sum(a*dK,axis=1);kxprime=np.sum((dK-a*kp[:,None])*q,axis=1)+np.sum(K*dq,axis=1)
 diff=kp*k*.5*y*y
 dz=dq+.5*dK*y[:,None]**2+a*(y*(kxprime+diff)/den)[:,None]
 # At exactly zero curvature, derivative of correction along s is .5 K' (unit(K') dot q)^2.
 dz=np.where(small[:,None],dq+.5*dK*np.sum(kdir*q,axis=1)[:,None]**2,dz)
 R=np.eye(2,dtype=P.dtype)[None,:,:]+(k*y/den)[:,None,None]*(a[:,:,None]*a[:,None,:]);R=R*inv[:,None,None]
 Jxy=np.einsum('nij,njk->nik',E,R);Jz=dC+np.einsum('nij,nj->ni',dE,z)+np.einsum('nij,nj->ni',E,dz);J=np.concatenate([Jxy,Jz[:,:,None]],2)
 pos=C+np.einsum('nij,nj->ni',E,z);norm=cofactor_norm(J,N)
 return pos,norm,J
if __name__=='__main__':
 for k,poses in [('elbow',[(0,0),(.45,1.2),(.9,2.6),(1.35,4.5)]),('shoulder',[(0,0),(.35,.6),(.7,1.4),(1.05,2),(1.45,3)]),('twist',[(0,0),(.45,1.2),(.9,2.6),(1.35,4.5),(1.8,6.2),(2.6,7.5)])]:
  P,N,F,S=mesh(k);ss,idx=np.unique(S,return_inverse=True)
  for z,(amp,tw)in enumerate(poses):
   ch=MinJerk(Ref(k,amp,tw));G=guard([ch],np.max(np.linalg.norm(P[:,:2],axis=-1)));assert G['pass_guard']
   fn=lambda X:correct(X,*ch.data(X[:,2]+.5))[0];Q=fn(P);J=jac(fn,P);refN=cofactor_norm(J,N);T=table(ch,ss);a,b,d=model(P,N,T[idx]);f,g,h=model(P.astype(np.float32),N.astype(np.float32),T[idx].astype(np.float32))
   # same source table and represented vertices, independent numerical analytic formula versus central differences.
   print(json.dumps(dict(kind=k,pose=z,vertices=len(P),rings=len(ss),table_bytes=T.size*4,ring_index_bytes=len(P)*2,pos64_max=float(error(a,Q).max()),normal64_p95=float(np.quantile(ang(b,refN),.95)),normal64_max=float(ang(b,refN).max()),jac64_max=float(np.max(abs(d-J))),det64_maxerr=float(np.max(abs(np.linalg.det(d)-1))),pos32_max=float(error(f,Q).max()),normal32_p95=float(np.quantile(ang(g,refN),.95)),normal32_max=float(ang(g,refN).max()),det32_maxerr=float(np.max(abs(np.linalg.det(h)-1))))),flush=True)
   np.savez(f'{k}.{z}.minjerk.table.npz',P=P.astype(np.float32),N=N.astype(np.float32),T=T.astype(np.float32),I=idx.astype(np.uint16),refP=Q,refN=refN)


import numpy as np,json
from study import *
from controls import oct
def packfit(Q,rank):
 C,A,J=Q;C=C.astype(np.float32).astype(float);A=A.astype(np.float32).astype(float);A=(A+A.T)*.5
 if rank==2:
  w,V=np.linalg.eigh(J);axis=unit(V[:,0].astype(np.float32).astype(float));J=np.eye(3)-np.outer(axis,axis);A=J@A@J
 else:J=np.eye(3)
 return C,A,J
def run():
 for k in ['sphere','ellipsoid','cylinder']:
  P,F,N,G,pa=make(k);H=incidence(P,F,N);rank=2 if k=='cylinder'else 3;Q,_=fit(P[F[G==0]].reshape(-1,3),N[G==0].reshape(-1,3),rank);Q=packfit(Q,rank);C,A,J=Q
  W=np.linalg.eigvalsh(A);N16=oct(N,16);R=mesh(k,P,F,N,G,pa,H,Q,True,8,'ref')
  for variant in ['f32pos_oct16','q14pos_oct16']:
   p=P.copy()
   if variant=='q14pos_oct16':
    l=P.min(0);d=P.max(0)-l;p=l+np.round((P-l)/d*16383)/16383*d
   X=mesh(k,p,F,N16,G,pa,H,Q,True,8,'candidate');e=fields_error(R,X)
   y=p[F[G==0]].reshape(-1,3)-C;g=np.sqrt(np.maximum(0,np.einsum('ni,ij,nj->n',y,A,y)));err=float(np.max(abs(g-1)))
   print(json.dumps(dict(k=k,variant=variant,metadata_bytes=48 if rank==2 else 36,eigs=W.tolist(),source_gauge_error=err,**e)),flush=True)
if __name__=='__main__':run()

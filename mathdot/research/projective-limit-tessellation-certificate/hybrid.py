import numpy as np,json,subprocess,struct
from study import shape,cams,grid,res,bounds,normals,select,assemble
for k in ['organic','ribbed','blade','crease']:
 C,p,c,_=shape(k);U,V=C.shape[:2];cs=cams(k);L=np.array([(u,v)for u in [1,2,4,8]for v in [1,2,4,8]])
 A=np.empty((U,V,len(L),len(cs)));N=np.empty((U,V,len(L)))
 for i in range(U):
  for j in range(V):
   for q,(u,v)in enumerate(L):
    T=grid(u,v);P,Q,E=res(C[i,j],T);nb,fb=normals(C[i,j],T);N[i,j,q]=nb.max()
    for z,cam in enumerate(cs):
     a,b=bounds(P,Q,E,cam);A[i,j,q,z]=np.minimum(a,b).max()
 for z,cam in enumerate(cs):
  for budget in [16,48]:
   for method,weight in [('hybrid_screen',0),('hybrid_normal',1/3)]:
    lv=select(np.maximum(A[:,:,:,z],N*weight),L,p,U*V*budget,False);P,Nm,F,o=assemble(C,p,c,lv,cam);tag=f'{k}.{z}.{budget}.{method}';np.savez(tag+'.npz',P=P,N=Nm,F=F,lv=lv)
    print(json.dumps(dict(kind=k,frame=z,budget=budget,method=method,**o)),flush=True)


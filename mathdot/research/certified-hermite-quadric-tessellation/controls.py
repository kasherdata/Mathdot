import numpy as np,json
from study import *
from adaptive import facebound
def oct(N,bits):
 n=N/np.sum(abs(N),axis=-1,keepdims=True);p=n[...,:2].copy();m=n[...,2]<0;p[m]=(1-abs(p[m][:,::-1]))*np.where(p[m]>=0,1,-1)
 q=np.floor(np.clip((p*.5+.5)*((1<<bits)-1),0,(1<<bits)-1)).astype(int);v=q/((1<<bits)-1)*2-1;z=1-np.sum(abs(v),axis=-1)
 t=np.maximum(-z,0);v-=t[...,None]*np.sign(v);return unit(np.concatenate([v,z[...,None]],-1))
def run():
 for k in ['sphere','ellipsoid','cylinder','lobed','hidden','torus']:
  P,F,N,G,pa=make(k);H=incidence(P,F,N);rank=2 if k=='cylinder'else 3
  for variant in ['f32','oct16','oct8','q14_oct16']:
   p=P.copy();n=N.copy()
   if 'oct16'in variant:n=oct(n,16)
   if variant=='oct8':n=oct(n,8)
   if variant=='q14_oct16':
    lo=P.min(0);hi=P.max(0);d=hi-lo;p=lo+np.round((P-lo)/d*16383)/16383*d
   Q,stats=fit(p[F[G==0]].reshape(-1,3),n[G==0].reshape(-1,3),rank)
   accept=Q is not None and k in ['sphere','ellipsoid','cylinder']
   if accept:
    U=mesh(k,P,F,N,G,pa,H,Q,True,8,'ref');M=mesh(k,p,F,n,G,pa,H,Q,True,8,'candidate');e=fields_error(U,M)
   else:e={}
   print(json.dumps(dict(kind='packing',k=k,variant=variant,accepted=accept,numeric_fit=Q is not None,**stats,**e)),flush=True)
  Q,stats=fit(P[F[G==0]].reshape(-1,3),N[G==0].reshape(-1,3),rank);allow=k in ['sphere','ellipsoid','cylinder']and Q is not None
  B=mesh(k,P,F,N,G,pa,H,Q,allow,8,'ref');L=mesh(k,P,F,N,G,pa,H,Q,allow,8,'linear');Qp=mesh(k,P,F,N,G,pa,H,Q,allow,8,'phong1');delta=Qp[0]-L[0];a=float(np.clip(np.sum((B[0]-L[0])*delta)/np.sum(delta*delta),0,1))
  V=(L[0]+a*delta,L[1],L[2]);print(json.dumps(dict(kind='tuned_phong',k=k,alpha=a,**fields_error(B,V))),flush=True)
  M=weld(mesh(k,P,F,N,G,pa,H,Q,allow,1,'linear'));print(json.dumps(dict(kind='stored',k=k,vertex=len(M[0]),tri=len(M[2]),bytes_pos_oct16_index=len(M[0])*16+M[2].size*2)),flush=True)
  if k=='hidden':
   Z=mesh(k,P,F,N,G,pa,H,Q,True,8,'candidate');print(json.dumps(dict(kind='forced_hidden',**fields_error(B,Z))),flush=True)
  if k in ['sphere','ellipsoid']:
   # Plane just outside each coarse facet: actual author surface can cross despite base mesh clear.
   accepted=refused=unsafe=actual_cross=missed=0
   for i,f in enumerate(F):
    p=P[f];n0=unit(np.cross(p[1]-p[0],p[2]-p[0]));d0=np.max(p@n0);bb=facebound(p,Q)
    q=B[0][i*len(bary(8)[0]):(i+1)*len(bary(8)[0])] # reference sample positions
    for gap in [.0001,.003,.009,.02,.05,.08]:
     safe=gap>=bb['disp'];cross=np.max(q@n0)>d0+gap
     accepted+=safe;refused+=not safe;actual_cross+=cross;unsafe+=safe and cross;missed+=(not safe and not cross)
   print(json.dumps(dict(kind='contact_plane',k=k,queries=len(F)*6,guard_accept=int(accepted),guard_refuse=int(refused),actual_cross=int(actual_cross),false_accept=int(unsafe),conservative_refuse=int(missed))),flush=True)
if __name__=='__main__':run()

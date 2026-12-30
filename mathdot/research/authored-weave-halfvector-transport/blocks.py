from factor import *
def restricted(S,ids):
 return {k:(v[ids] if isinstance(v,np.ndarray) and len(v)==len(S['A']) else v) for k,v in S.items()}
def localbasis(X,w,r):
 if len(w)<=r:return np.eye(len(w))
 return lowbasis(X,w,r)
def build_blocks(E,S,th,ph,X,w,k,r,step=3):
 lab=clusters(S,k);out=[]
 for j in np.unique(lab):
  ids=np.flatnonzero(lab==j);sub=restricted(S,ids);U=localbasis(X[:,:,ids],w[ids],r);C=(X[:,:,ids]@U).reshape(len(th),len(ph),len(t_global),U.shape[1]).astype(np.float16).astype(float)
  H=htable(E,sub,U,step,diag=(U.shape[1]==1));out.append((ids,U,C,H))
 return out
def eval_blocks(E,blocks,th,ph,dat):
 vals=np.zeros((3,len(dat)));ng=0
 for j,(v,l,h,a,q,x,y,dh,F,total,*est) in enumerate(dat):
  for ids,U,C,H in blocks:
   ca=x[:,ids]@U;cb=y[:,ids]@U;M=U.T@(dh[ids,None]*U);da=lookup(C,th,ph,v);db=lookup(C,th,ph,l);MH=hlookup(H,h,U.shape[1])
   vals[0,j]+=F*np.sum(w_global*np.einsum('ki,ij,kj->k',ca,M,cb));vals[1,j]+=F*np.sum(w_global*np.einsum('ki,ij,kj->k',da,M,db));vals[2,j]+=F*np.sum(w_global*np.einsum('ki,ij,kj->k',da,MH,db))
 ng=np.count_nonzero(vals[2]<0);return np.maximum(vals,0),ng
def direct_table(E,S,Naz=16):
 theta=np.array([0.,15,30,45,60,75,85,88]);phi=np.arange(Naz)*360/Naz;D=np.array([dvec(th,p) for th in theta for p in phi]);N=len(D);V=np.stack([direction_factor(E,S,d)>0 for d in D]);A=np.stack([smith_a(E,S,d) for d in D]);w=S['A']/len(S['A'])
 R=np.zeros((N,N))
 for i in range(N):
  for j in range(i,N):
   v,l=D[i],D[j];h=unit(v+l);f=fres(E,v,l,h);val=f*np.sum(w*ndf(E,S,h)*V[i]*V[j]*2/(A[i]+A[j]))/(4*v[2]*l[2]);R[i,j]=R[j,i]=val
 return theta,phi,R.reshape(len(theta),len(phi),len(theta),len(phi)).astype(np.float16).astype(float)
def direct_lookup(T,v,l):
 th,ph,R=T;A=lookup(R,th,ph,v);return lookup(A,th,ph,l)*l[2]
def checklap(t,w):
 for a,b in [(1.,128.),(128.,2048.)]:
  x=np.geomspace(a,b,20001);p=x[:,None]*np.exp(-(x[:,None]-1)*t[None,:])*w[None,:]
  mx=np.maximum(p[:-1],p[1:]);mn=np.minimum(p[:-1],p[1:]);cl=1/t
  inside=(x[:-1,None]<=cl[None,:])&(x[1:,None]>=cl[None,:]);peak=cl*np.exp(-(cl-1)*t)*w
  mx=np.maximum(mx,np.where(inside,peak[None,:],0))
  print('laplace interval enclosure',a,b,'ratio bounds',mn.sum(1).min(),mx.sum(1).max(),'max abs error for x outside128 <= max(1/128,approx128)',max(1/128,np.sum(w*np.exp(-127*t))),flush=True)
def run():
 global t_global,w_global
 t_global,w_global=lagfit(6,128.);checklap(t_global,w_global)
 for kind in ['silk','narrow','linen']:
  E=fabric(kind);S=grid(E,64);th,ph,D,A=build_table(E,S,20);X,W=make_features(E,S,D,A,t_global);data=[];large=0;totaln=0;largeenergy=0;energy=0
  for v,l in direction_set():
   av=direction_factor(E,S,v);al=direction_factor(E,S,l);h,dh,F,a,q,x,y=exact_spec(E,S,v,l,av,al,t_global,w_global);total=render_pair(E,S,v,l,av,al).mean(0);data.append((v,l,h,a,q,x,y,dh,F,total))
   vis=(av*al)>0;ab=(smith_a(E,S,v)+smith_a(E,S,l))/2;vv=vis&(ab>128);large+=vv.sum();totaln+=vis.sum();g=S['A']*dh*vis/np.maximum(ab,1);largeenergy+=g[vv].sum();energy+=g.sum()
  ref=np.array([x[3] for x in data]);scale=np.linalg.norm(np.stack([x[-1] for x in data]),axis=1);idx=slice(None)
  def met(p):
   d=np.abs(p-ref);return np.linalg.norm(d)/np.linalg.norm(ref),np.mean(np.sqrt(3)*d/scale),np.max(np.sqrt(3)*d/scale)
  print('block baseline',kind,'out-of-domain Smith tail fraction count/energy',large/totaln,largeenergy/energy,flush=True)
  # full angular BRDF table with explicit visibility and no compressed factors, strong at coarse angular frequency.
  T=direct_table(E,S,16);p=np.array([direct_lookup(T,x[0],x[1]) for x in data]);print('direct table',kind,'bytes',T[-1].size*2,'metrics',met(p),flush=True)
  for k,r,step in [(2,2,3),(4,2,3),(4,3,3),(8,2,3),(8,3,3),(8,3,1.5)]:
   B=build_blocks(E,S,th,ph,X,W,k,r,step);q,neg=eval_blocks(E,B,th,ph,data);memH=sum(H[2].size*2 for i,U,C,H in B);memC=sum(C.size*2 for i,U,C,H in B)
   print('block',kind,k,r,step,'blocks',len(B),'total rank',sum(x[1].shape[1] for x in B),'metrics',[met(p) for p in q],'H/C bytes',memH,memC,'negative',neg,flush=True)
if __name__=='__main__':run()

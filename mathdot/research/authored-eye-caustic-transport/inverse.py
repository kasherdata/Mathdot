from model import *
def surface_diff(S,P,G):
 # dP shape n×3×2. d(normal) by radial Hessian of surface sag.
 r=np.linalg.norm(P[:,:2],axis=1);rp=np.maximum(r,1e-20);e=P[:,:2]/rp[:,None]
 z1=S.grad(r);s=np.sqrt(np.maximum(1e-30,S.R**2-(1+S.Q)*np.minimum(r,S.join)**2));z2=np.where(r<S.join,-S.R*S.R/s**3,0)
 tang=np.where(r>1e-10,z1/rp,-1/S.R);H=tang[:,None,None]*np.eye(2)+(z2-tang)[:,None,None]*e[:,:,None]*e[:,None,:];d=-H@G[:,:2,:]
 raw=np.c_[-z1[:,None]*e,np.ones(len(P))];N=unit(raw);rawdiff=np.concatenate([d,np.zeros((len(P),1,2))],1)
 Ndiff=(rawdiff-N[:,:,None]*np.sum(N[:,:,None]*rawdiff,1)[:,None,:])/np.linalg.norm(raw,axis=1)[:,None,None]
 return N,Ndiff
def snell_diff(D,dD,N,dN,n0,n1):
 co=-np.sum(D*N,1);dc=-np.sum(dD*N[:,:,None]+D[:,:,None]*dN,1);eta=n0/n1;v=np.sqrt(np.maximum(1e-30,1-eta*eta*(1-co*co)));a=eta*co-v;da=(eta-eta*eta*co/v)[:,None]*dc
 L,T,valid=snell(D,N,n0,n1)
 dL=eta*dD+N[:,:,None]*da[:,None,:]+a[:,None,None]*dN
 return L,dL,T,valid
def hit_diff(P,dP,L,dL,Q,N):
 t=np.sum((Q-P)*L,1);a=dP+t[:,None,None]*dL;den=np.sum(N*L,1);safe=np.where(abs(den)>1e-20,den,np.where(den<0,-1e-20,1e-20));dt=-np.sum(N[:,:,None]*a,1)/safe[:,None]
 return a+L[:,:,None]*dt[:,None,:]
def mapdiff(E,p,theta):
 r=np.linalg.norm(p,axis=1);N=len(p);P=np.c_[p,E.A.sag(r)];e=p/np.maximum(r,1e-20)[:,None];G=np.concatenate([np.broadcast_to(np.eye(2),(N,2,2)),(E.A.grad(r)[:,None]*e)[:,None,:]],1)
 L0=lightdirs(theta,np.zeros((N,2)),0);D=-L0;dD=np.zeros_like(G)
 n,dn=surface_diff(E.A,P,G);L,dL,T,v=snell_diff(D,dD,n,dn,1,E.n1)
 Q,ok=inter(E.B,P,L);n2=normal_at(E.B,Q);G2=hit_diff(P,G,L,dL,Q,n2);n2,dn2=surface_diff(E.B,Q,G2)
 D2,dD2,T2,v2=snell_diff(L,dL,n2,dn2,E.n1,E.n2)
 R,v3=irishit(E,Q,D2);N3=unit(np.c_[-2*E.bow/E.radius**2*R[:,:2],np.ones(N)]);J3=hit_diff(Q,G2,D2,dD2,R,N3)
 valid=v&ok&v2&v3&(r<=E.A.cap)&np.all(np.isfinite(J3),axis=(1,2))
 w=np.where(valid,np.maximum(0,np.sum(n*L0,1))*np.sqrt(1+E.A.grad(r)**2)*T*T2,0.)
 return R[:,:2],J3[:,:2,:],w,valid
def forward_seed(E,theta,n=33):
 x=np.linspace(-E.A.cap,E.A.cap,n);p=np.stack(np.meshgrid(x,x),-1).reshape(-1,2);q,J,w,v=mapdiff(E,p,theta);ok=v&(w>0)
 M=np.linalg.lstsq(np.c_[q[ok],np.ones(ok.sum())],p[ok],rcond=None)[0]
 d=np.linalg.det(J[ok]);return M,p[ok],q[ok],d
def inverse(E,theta,n=96,ss=2,steps=4,seedkind='affine'):
 X,Y=coord(E,n*ss);q=np.c_[X.ravel(),Y.ravel()];M,p0,q0,det0=forward_seed(E,theta)
 if seedkind=='affine':p=np.c_[q,np.ones(len(q))]@M
 else:
  from scipy.spatial import cKDTree
  _,idx=cKDTree(q0).query(q);p=p0[idx].copy()
 # Limit to cap, no arbitrary jump outside; invalid path not inferred as no radiance, counted as refuses.
 def clip(p):
  r=np.linalg.norm(p,axis=1);return p*np.minimum(1.,(E.A.cap-1e-7)/np.maximum(1e-20,r))[:,None]
 p=clip(p);active=np.linalg.norm(q,axis=1)<=E.radius
 for k in range(steps):
  v,J,w,ok=mapdiff(E,p,theta);det=np.linalg.det(J);res=q-v;good=active&ok&(abs(det)>.03);a=J[:,0,0];b=J[:,0,1];c=J[:,1,0];d=J[:,1,1];den=np.where(abs(det)>.03,det,1.)
  dp=np.c_[(d*res[:,0]-b*res[:,1])/den,(a*res[:,1]-c*res[:,0])/den]
  dp*=np.minimum(1.,1.5/np.maximum(1e-20,np.linalg.norm(dp,axis=1)))[:,None];p[good]+=dp[good];p=clip(p)
 v,J,w,ok=mapdiff(E,p,theta);det=np.linalg.det(J);res=np.linalg.norm(q-v,axis=1)
 ok=active&ok&(abs(det)>.03)&(res<1e-4)
 value=np.where(ok,w/np.maximum(abs(det),1e-20),0.).reshape(n*ss,n*ss);value=value.reshape(n,ss,n,ss).mean((1,3));value=gaussian_filter(value,.65,mode='constant')
 return value,(ok.sum(),active.sum(),np.count_nonzero(det0<0),len(det0),float(np.min(det0)),float(np.max(det0)))
def check_diff():
 rng=np.random.default_rng(440)
 for kind in ['standard','shallow','steep','extreme']:
  E=eye(kind);p=rng.uniform(-E.A.cap,E.A.cap,(20000,2))
  for th in [0,30,60,80]:
   q,J,w,v=mapdiff(E,p,th);e=2e-5;f=[];ok=v.copy()
   for ax in range(2):
    q1,_,_,v1=mapdiff(E,p+e*np.eye(2)[ax],th);q2,_,_,v2=mapdiff(E,p-e*np.eye(2)[ax],th);f.append((q1-q2)/(2*e));ok&=v1&v2
   fj=np.stack(f,2);er=np.max(abs(J[ok]-fj[ok]),axis=(1,2));d=np.linalg.det(J[v]);print('differential',kind,th,'n',ok.sum(),'median/p99/max',np.quantile(er,[.5,.99,1]),'det min/max',d.min(),d.max(),'negative',np.count_nonzero(d<0),flush=True)
def runinv():
 check_diff()
 for kind in ['standard','shallow','steep','extreme']:
  E=eye(kind);n=96
  for th in [0,30,60,75,85]:
   ref,flux=image(E,th,n=n,pow2=20,seed=99,soft=0.);ref2,_=image(E,th,n=n,pow2=20,seed=117,soft=0.)
   m=mask(E,n);floor=rel(ref,ref2,m)
   for seed in ['affine','grid']:
    for steps in [1,2,4]:
     a,stat=inverse(E,th,n=n,ss=2,steps=steps,seedkind=seed);print('inverse',kind,th,seed,steps,'rel',rel(a,ref,m),'floor',floor,'fluxerr',abs(a[m].sum()/ref[m].sum()-1),'stats',stat,flush=True)
if __name__=='__main__':runinv()

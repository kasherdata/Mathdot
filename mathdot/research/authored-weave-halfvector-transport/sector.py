from factor import *
def weighted_basis(X,p0,r,base):
 Z=(X*p0[None,None,:]).reshape(-1,X.shape[-1])
 # p0 includes sqrt(H metric) relative to existing area-weighted features.
 const=p0*base;b0=const/np.linalg.norm(const);Z=Z-(Z@b0)[:,None]*b0[None,:]
 rng=np.random.default_rng(311);om=rng.normal(size=(Z.shape[1],r+8));Y=Z@om;Y=Z@(Z.T@Y);Q,_=np.linalg.qr(Y,mode='reduced');_,sv,V=np.linalg.svd(Q.T@Z,full_matrices=False);U=np.c_[b0,V[:r-1].T];return np.linalg.qr(U,mode='reduced')[0]
def hsector_defs():
 # axisymmetric + plain weave supports 2D half vector. sector 3 polar bands and 8 azimuth wedges.
 return [(a,b,p,p+45) for a,b in [(0,25),(25,50),(50,90)] for p in range(0,360,45)]
def sector_id(h,defs):
 t=np.rad2deg(np.arccos(np.clip(h[2],0,1)));p=np.rad2deg(np.arctan2(h[1],h[0]))%360
 for i,(a,b,c,d) in enumerate(defs):
  if a<=t<=b and c<=p<d:return i
 return len(defs)-1
def sector_basis(E,S,X,th,ph,defs,r):
 out=[]
 for a,b,c,d in defs:
  H=np.array([dvec(t,p) for t in [a,(a+b)/2,b] for p in [c,(c+d)/2,d]])
  D=np.stack([ndf(E,S,h) for h in H]);metric=np.max(D,axis=0);metric=metric/max(metric.max(),1e-30)+.001;P=np.sqrt(metric)
  U=weighted_basis(X,P,r,np.sqrt(S['A']/len(S['A'])));C=(X*P[None,None,:])@U;C=C.reshape(len(th),len(ph),X.shape[1],r).astype(np.float16).astype(float)
  out.append((metric,P,U,C))
 return out
def runsector():
 t,w=lagfit(6,128.);defs=hsector_defs()
 for kind in ['silk','narrow']:
  E=fabric(kind);S=grid(E,64);th,ph,D,A=build_table(E,S,20);X,W=make_features(E,S,D,A,t);data=[]
  for v,l in direction_set():
   av=direction_factor(E,S,v);al=direction_factor(E,S,l);h,dh,F,a,q,x,y=exact_spec(E,S,v,l,av,al,t,w);total=render_pair(E,S,v,l,av,al).mean(0);data.append((v,l,h,a,q,x,y,dh,F,total))
  ref=np.array([x[3] for x in data]);scale=np.linalg.norm(np.stack([x[-1] for x in data]),axis=1)
  def met(p):d=abs(p-ref);return float(np.linalg.norm(d)/np.linalg.norm(ref)),float(np.mean(np.sqrt(3)*d/scale)),float(np.max(np.sqrt(3)*d/scale))
  for r in [4,8,12,16]:
   Sectors=sector_basis(E,S,X,th,ph,defs,r);p0=[];p1=[]
   for v,l,h,a,q,x,y,dh,F,total in data:
    j=sector_id(h,defs);metric,P,U,C=Sectors[j];M=U.T@((dh/metric)[:,None]*U);ca=(x*P[None,:])@U;cb=(y*P[None,:])@U;da=lookup(C,th,ph,v);db=lookup(C,th,ph,l)
    p0.append(max(0,F*np.sum(w*np.einsum('ki,ij,kj->k',ca,M,cb))));p1.append(max(0,F*np.sum(w*np.einsum('ki,ij,kj->k',da,M,db))))
   print('sector',kind,r,'sectors',len(defs),'metrics exact/dir',met(np.array(p0)),met(np.array(p1)),'direction bytes',sum(x[3].size*2 for x in Sectors),'no H LUT yet',flush=True)
if __name__=='__main__':runsector()

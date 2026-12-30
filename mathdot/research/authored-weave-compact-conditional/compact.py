# Independent follow-up to authored-weave-halfvector-transport; unchanged reference modules.
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'authored-weave-halfvector-transport'))
from full import *

def grid_axes(h=5,p=10,d=15,q=15):
 return np.r_[np.arange(0,90,h),90.],np.arange(0,360,p),np.r_[np.arange(0,90,d),90.],np.arange(0,180,q)

def batch_lookup(G,th,ph,v):
 t=np.rad2deg(np.arccos(np.clip(v[:,2],0,1)));p=np.rad2deg(np.arctan2(v[:,1],v[:,0]))%360
 i=np.clip(np.searchsorted(th,t)-1,0,len(th)-2);f=np.clip((t-th[i])/(th[i+1]-th[i]),0,1);z=p/(360/len(ph));j=np.floor(z).astype(int)%len(ph);g=z-np.floor(z)
 return (1-f[:,None])*((1-g[:,None])*G[i,j]+g[:,None]*G[i,(j+1)%len(ph)])+f[:,None]*((1-g[:,None])*G[i+1,j]+g[:,None]*G[i+1,(j+1)%len(ph)])

def angle_table(E,S,th,ph,A,axes,guard=.015):
 ht,hp,dt,dp=axes;Dtheta,Dphi=np.meshgrid(np.deg2rad(dt),np.deg2rad(dp),indexing='ij');d=Dtheta.ravel();p=Dphi.ravel();ct=np.cos(d);st=np.sin(d);cp=np.cos(p);sp=np.sin(p)
 V=(A>0).reshape(len(th),len(ph),len(S['A'])).astype(np.float32)
 area=S['A']/len(S['A']);R=np.zeros((len(ht)*len(hp),len(d)));Rest=np.zeros(R.shape+(3,));valid=np.zeros_like(R,bool);mass=np.zeros(R.shape[0]);fresnel=np.zeros(R.shape)
 n=S['N'];T0=S['T'];B0=S['B'];C=S['C']
 for i,hh in enumerate(ht):
  for j,pp in enumerate(hp):
   row=i*len(hp)+j;h=dvec(hh,pp);T,B=half_frame(h);v=ct[:,None]*h+st[:,None]*(cp[:,None]*T+sp[:,None]*B)
   l=ct[:,None]*h-st[:,None]*(cp[:,None]*T+sp[:,None]*B);ids=np.flatnonzero(np.minimum(v[:,2],l[:,2])>=guard)
   W=ndf(E,S,h)*area;mass[row]=W.sum()
   if not len(ids) or mass[row]<=0:continue
   v=v[ids];l=l[ids];vv=batch_lookup(V,th,ph,v);ll=batch_lookup(V,th,ph,l)
   nv=v@n.T;nl=l@n.T;vt=v@T0.T;vb=v@B0.T;lt=l@T0.T;lb=l@B0.T
   a=np.sqrt(1+((E.rough_t*vt)**2+(E.rough_b*vb)**2)/np.maximum(nv*nv,1e-20))
   b=np.sqrt(1+((E.rough_t*lt)**2+(E.rough_b*lb)**2)/np.maximum(nl*nl,1e-20))
   vis=vv*ll*(nv>0)*(nl>0);Bres=vis*2/(a+b)
   R[row,ids]=Bres@W/mass[row];valid[row,ids]=True
   # Match the archived spec comparator, which interpolated visibility without exact local N.v/N.l signs.
   # The strong physically positive new table adds signs, while old comparison below uses the archived implementation.
   nh=n@h;f=E.spec+(1-E.spec)*(1-ct[ids])**5;fresnel[row,ids]=f
   parea=vis*np.maximum(nv,0)*np.maximum(nl,0)*area[None,:]/(v[:,2]*l[:,2])[:,None]*(nh>0)
   m=1.3;Dc=(m+1)*np.maximum(0,1-nh*nh)**m/np.pi
   Sh=E.sheen*Dc[None,:]/(4*np.maximum(1e-6,nv+nl-nv*nl))
   Rest[row,ids]=parea@(C*(1-E.spec-E.sheen)/np.pi)+(parea*Sh)@np.sqrt(C)
 return R,Rest,valid,mass,fresnel

def mass_map(E,S,step=2):
 th=np.r_[np.arange(0,90,step),90.];ph=np.arange(0,360,2*step);area=S['A']/len(S['A'])
 M=np.array([[ndf(E,S,dvec(t,p))@area for p in ph] for t in th]);return th,ph,M.astype(np.float16).astype(float)

def positive_fit(Y,M,r,iterations=180,seed=15):
 # Masked multiplicative updates. Scale factor columns, keep nonnegative packed-half.
 rng=np.random.default_rng(seed+r);W=rng.uniform(.2,.8,(Y.shape[0],r));V=rng.uniform(.2,.8,(r,Y.shape[1]))*max(1e-9,np.mean(Y[M>0]))
 T=Y*M
 for _ in range(iterations):
  W*=((T@V.T)+1e-20)/(((W@V)*M)@V.T+1e-20)
  V*=((W.T@T)+1e-20)/(W.T@((W@V)*M)+1e-20)
  s=np.maximum(1e-20,V.max(1));W*=s[None,:];V/=s[:,None]
 return W.astype(np.float16).astype(float),V.astype(np.float16).astype(float)
def signed_fit(Y,M,r,iterations=25):
 # masked alternating low rank imputation, signed coefficients; clamp final physical residual.
 count=M.sum(1);mean=(Y*M).sum(1)/np.maximum(1,count);Z=np.where(M,Y,mean[:,None])
 for _ in range(iterations):
  U,e,V=np.linalg.svd(Z,full_matrices=False);W=U[:,:r]*np.sqrt(e[:r]);V=np.sqrt(e[:r,None])*V[:r];P=W@V;Z=np.where(M,Y,P)
 return W.astype(np.float16).astype(float),V.astype(np.float16).astype(float)
def coords(v,l):
 h=unit(v+l);T,B=half_frame(h)
 return h,np.rad2deg(np.arccos(np.clip(h[2],0,1))),np.rad2deg(np.arctan2(h[1],h[0]))%360,np.rad2deg(np.arccos(np.clip(v@h,0,1))),np.rad2deg(np.arctan2(v@B,v@T))%180

def nodes(z,arr,period=None):
 if period is None:
  i=np.clip(np.searchsorted(arr,z)-1,0,len(arr)-2);a=np.clip((z-arr[i])/(arr[i+1]-arr[i]),0,1);return [(i,1-a),(i+1,a)]
 x=z/(period/len(arr));i=int(np.floor(x))%len(arr);a=x-np.floor(x);return [(i,1-a),((i+1)%len(arr),a)]

def bilin(X,ax,ay,x,y,period):
 return sum(a*b*X[i,j] for i,a in nodes(x,ax) for j,b in nodes(y,ay,period))

def corner_guard(c,axes,threshold=.015):
 _,a,b,d,p=c;ht,hp,dt,dp=axes
 # min v.z/l.z = cos(Htheta)cos(Dtheta)-sin(Htheta)sin(Dtheta)|cos(Dphi)|, independent Hphi.
 x=max(ht[i] for i,w in nodes(a,ht));y=max(dt[i] for i,w in nodes(d,dt));z=max(abs(np.cos(np.deg2rad(dp[i]))) for i,w in nodes(p,dp,180))
 u,v=np.deg2rad([x,y]);return np.cos(u)*np.cos(v)-np.sin(u)*np.sin(v)*z>=threshold

def eval_direct(tab,axes,c,mask):
 ht,hp,dt,dp=axes;_,a,b,d,p=c;val=0.;tot=0.
 for i,x in nodes(a,ht):
  for j,y in nodes(b,hp,360):
   for k,z in nodes(d,dt):
    for l,w in nodes(p,dp,180):
     ii=i*len(hp)+j;jj=k*len(dp)+l;f=x*y*z*w
     if mask[ii,jj]:val+=f*tab[ii,jj];tot+=f
 return val/max(1e-20,tot),tot

def eval_factor(fit,axes,c,ch=1):
 ht,hp,dt,dp=axes;_,a,b,d,p=c;W,V=fit;r=W.shape[1]
 wa=bilin(W.reshape(len(ht),len(hp),r),ht,hp,a,b,360)
 vv=bilin(V.T.reshape(len(dt),len(dp),ch,r),dt,dp,d,p,180)
 return vv@wa

def subsample(R,Q,M,axes,steps):
 ht,hp,dt,dp=axes;h,p,d,q=steps
 ix=np.unique(np.r_[np.arange(0,len(ht),h),len(ht)-1]);jx=np.arange(0,len(hp),p);kx=np.unique(np.r_[np.arange(0,len(dt),d),len(dt)-1]);lx=np.arange(0,len(dp),q)
 rr=(ix[:,None]*len(hp)+jx).ravel();cc=(kx[:,None]*len(dp)+lx).ravel()
 return (ht[ix],hp[jx],dt[kx],dp[lx]),R[np.ix_(rr,cc)].astype(np.float16).astype(float),Q[rr[:,None],cc[None,:]].astype(np.float16).astype(float),M[np.ix_(rr,cc)]
def compare(kind,fast=False):
 E=fabric(kind);S=grid(E,64);th,ph,D,A=build_table(E,S,20);axes=grid_axes()
 R,Q,M,mass,F=angle_table(E,S,th,ph,A,axes);M3=np.repeat(M,3,axis=1);Q2=Q.reshape(len(Q),-1)
 MM=mass_map(E,S,2);coef={}
 for r in [2,4,8]:
  coef['positive'+str(r)]=(positive_fit(R,M,r),positive_fit(Q2,M3,r))
  if r in [4,8]:
   coef['signed'+str(r)]=(signed_fit(R,M,r),signed_fit(Q2,M3,r))
   objective=M*np.maximum(1e-5,mass[:,None]/max(1e-10,mass.max()))**1.5
   coef['weighted'+str(r)]=(positive_fit(R,objective,r),coef['positive'+str(r)][1])
 coarse={ 'direct_compact4':subsample(R,Q,M,axes,(3,3,2,2)), 'direct_compact8':subsample(R,Q,M,axes,(2,3,2,2)) }
 # Original archived direct half-angle table and rank 8/16 H-weighted Gram comparator.
 old=half_table(E,S,th,ph,A,5,10);t,w=lagfit(6,128.);X,W=make_features(E,S,D,A,t);r0=16 if kind in ['silk','narrow'] else 8
 U=lowbasis(X,W,r0);C=(X@U).reshape(len(th),len(ph),len(t),U.shape[1]).astype(np.float16).astype(float);HH=htable(E,S,U,3)
 reps=rep_cache(E,S,clusters(S,8),A,th,ph,4)
 data={k:[] for k in list(coef)+list(coarse)+['normalized_direct','old_half','old_gram','normalmap','native_macro']};refs=[];srefs=[];qs=[];guards=[];cover=[];specerrs={k:[] for k in data};Merr=[]
 Rq=R.astype(np.float16).astype(float);Qq=Q.astype(np.float16).astype(float)
 for v,l in direction_set():
  av=direction_factor(E,S,v);al=direction_factor(E,S,l);h,dd,ff,spec,q,x,y=exact_spec(E,S,v,l,av,al,t,w);total=render_pair(E,S,v,l,av,al).mean(0);refs.append(total);srefs.append(spec)
  c=coords(v,l);guard=corner_guard(c,axes);guards.append(guard);qs.append(min(v[2],l[2]));massq=lookup(MM[2],MM[0],MM[1],h);Merr.append(abs(massq-(dd*S['A']).mean())/max(1e-20,(dd*S['A']).mean()))
  base=render_pair(E,S,v,l,np.maximum(0,S['N']@v),np.maximum(0,S['N']@l)).mean(0);data['normalmap'].append(base);specerrs['normalmap'].append(ff*np.sum(dd*S['A']*((S['N']@v)>0)*((S['N']@l)>0)*2/(smith_a(E,S,v)+smith_a(E,S,l)))/len(dd))
  macro=dict(N=np.array([[0.,0,1]]),T=np.array([[1.,0,0]]),B=np.array([[0.,1,0]]))
  mac=local_brdf(E,macro['N'],macro['T'],macro['B'],np.array([np.mean(S['C'],axis=0)]),v,l)[0]*l[2];data['native_macro'].append(mac)
  specerrs['native_macro'].append(ff*ndf(E,macro,h)[0]*2/(smith_a(E,macro,v)[0]+smith_a(E,macro,l)[0]))
  rest=rest_pred(E,reps,th,ph,v,l);oldsp,support=half_lookup(old,v,l);data['old_half'].append(oldsp+rest);specerrs['old_half'].append(oldsp)
  da=lookup(C,th,ph,v);db=lookup(C,th,ph,l);hm=hlookup(HH,h,U.shape[1]);oldgram=max(0,ff*np.sum(w*np.einsum('ki,ij,kj->k',da,hm,db)));data['old_gram'].append(oldgram+rest);specerrs['old_gram'].append(oldgram)
  pr,sp=eval_direct(Rq,axes,c,M);qr,support=eval_direct(Qq,axes,c,M);cover.append(support)
  val=ff*massq*np.clip(pr,0,1);data['normalized_direct'].append(val+np.maximum(qr,0)*l[2]);specerrs['normalized_direct'].append(val)
  for key,(ax,rt,qt,mt) in coarse.items():
   p,z=eval_direct(rt,ax,c,mt);q,z=eval_direct(qt,ax,c,mt);val=ff*massq*np.clip(p,0,1);data[key].append(val+np.maximum(q,0)*l[2]);specerrs[key].append(val)
  for key,(sf,rf) in coef.items():
   val=ff*massq*np.clip(eval_factor(sf,axes,c)[0],0,1);z=np.maximum(0,eval_factor(rf,axes,c,3))*l[2]
   data[key].append(val+z);specerrs[key].append(val)
 refs=np.array(refs);srefs=np.array(srefs);guards=np.array(guards);qs=np.array(qs)
 print('material',kind,'guard',guards.sum(),'of',len(guards),'Dsum mean/max relative',np.mean(Merr),max(Merr),flush=True)
 for key,P in data.items():
  P=np.array(P);sp=np.array(specerrs[key]);er=np.linalg.norm(P-refs,axis=1)/np.maximum(1e-20,np.linalg.norm(refs,axis=1))
  def l2(A,B,m):return np.linalg.norm(A[m]-B[m])/max(1e-20,np.linalg.norm(B[m]))
  for sel,label in [(np.ones(len(qs),bool),'all'),(guards,'corner-valid'),(guards&(qs>=.25),'nongraze')]:
   if not np.any(sel):continue
   print(kind,key,label,'n',sel.sum(),'total/spec L2',l2(P,refs,sel),l2(sp,srefs,sel),'mean/max rel',np.mean(er[sel]),max(er[sel]),flush=True)
 for key,(sf,rf) in coef.items():
  print(kind,key,'packed spec/rest + Dmass bytes',2*sum(x.size for x in sf+rf)+2*MM[2].size,'terms',sf[0].shape[1]+3*rf[0].shape[1],flush=True)
 for key,(ax,rt,qt,mt) in coarse.items():print(kind,key,'bytes',2*(rt.size+qt.size+MM[2].size),flush=True)
 print(kind,'normalized dense bytes',2*(R.size+Q.size+MM[2].size),'old direct scalar bytes',2*old[4].size,'old gram r',r0,flush=True)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('kind',nargs='*',default=['silk','linen','velvet','narrow','flat']);a=p.parse_args()
 for kind in a.kind:compare(kind)

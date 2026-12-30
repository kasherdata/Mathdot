from factor import *
def half_frame(h):
 th=np.arccos(np.clip(h[2],-1,1));ph=np.arctan2(h[1],h[0]);T=np.array([np.cos(th)*np.cos(ph),np.cos(th)*np.sin(ph),-np.sin(th)]);B=np.array([-np.sin(ph),np.cos(ph),0.]);return T,B
def half_table(E,S,th,ph,A,hstep=5,pstep=10):
 Htheta=np.arange(0,90.01,hstep);Hphi=np.arange(0,360,pstep);Dtheta=np.arange(0,90.01,15);Dphi=np.arange(0,180,15);V=(A>0).reshape(len(th),len(ph),len(S['A'])).astype(float);area=S['A']/len(S['A'])
 R=np.zeros((len(Htheta),len(Hphi),len(Dtheta),len(Dphi)));valid=np.zeros_like(R,bool)
 for i,a in enumerate(Htheta):
  for j,b in enumerate(Hphi):
   h=dvec(a,b);T,B=half_frame(h);D=ndf(E,S,h);WD=D*area
   for k,t in enumerate(Dtheta):
    ct=np.cos(np.deg2rad(t));st=np.sin(np.deg2rad(t))
    for z,p in enumerate(Dphi):
     v=ct*h+st*(np.cos(np.deg2rad(p))*T+np.sin(np.deg2rad(p))*B);l=ct*h-st*(np.cos(np.deg2rad(p))*T+np.sin(np.deg2rad(p))*B)
     if min(v[2],l[2])<.015:continue
     vv=lookup(V,th,ph,v);ll=lookup(V,th,ph,l);G=2/(smith_a(E,S,v)+smith_a(E,S,l));R[i,j,k,z]=fres(E,v,l,h)*np.sum(WD*vv*ll*G)/(4*v[2]*l[2]);valid[i,j,k,z]=True
 return Htheta,Hphi,Dtheta,Dphi,R.astype(np.float16).astype(float),valid
def half_lookup(tab,v,l):
 ht,hp,dt,dp,R,M=tab;h=unit(v+l);T,B=half_frame(h);tH=np.rad2deg(np.arccos(np.clip(h[2],0,1)));pH=np.rad2deg(np.arctan2(h[1],h[0]))%360;tD=np.rad2deg(np.arccos(np.clip(v@h,0,1)));pD=np.rad2deg(np.arctan2(v@B,v@T))%180
 def nodes(z,arr,period=None):
  if period is None:
   i=np.clip(np.searchsorted(arr,z)-1,0,len(arr)-2);a=np.clip((z-arr[i])/(arr[i+1]-arr[i]),0,1);return [(i,1-a),(i+1,a)]
  p=z/(period/len(arr));i=int(np.floor(p))%len(arr);g=p-np.floor(p);return [(i,1-g),((i+1)%len(arr),g)]
 val=tot=0.
 for i,a in nodes(tH,ht):
  for j,b in nodes(pH,hp,360):
   for k,c in nodes(tD,dt):
    for q,d in nodes(pD,dp,180):
     w=a*b*c*d
     if M[i,j,k,q]:val+=w*R[i,j,k,q];tot+=w
 return val/max(tot,1e-20)*l[2],tot
def rest_brdf(E,N,T,B,C,v,l):
 h=unit(v+l);nv=N@v;nl=N@l;nh=N@h;m=1.3;Dc=(m+1)*np.maximum(0,1-nh*nh)**m/np.pi;Vc=1/(4*np.maximum(1e-6,nv+nl-nv*nl));sh=E.sheen*Dc*Vc
 return np.where(((nv>0)&(nl>0)&(nh>0))[:,None],C*(1-E.spec-E.sheen)/np.pi+sh[:,None]*np.sqrt(C),0.)
def rest_pred(E,reps,th,ph,v,l):
 result=np.zeros(3);PV=PL=0.
 for z in reps:
  a=lookup(z['LUT'],th,ph,v);b=lookup(z['LUT'],th,ph,l)
  f=rest_brdf(E,z['N'][None],z['T'][None],z['B'][None],z['C'][None],v,l)[0]
  result+=f*max(0,a[:3]@b[:3])*z['area']/max(1e-10,v[2]);PV+=z['area']*a[0];PL+=z['area']*b[0]
 return result*(v[2]/max(PV,1e-10))*(l[2]/max(PL,1e-10))
def runfull():
 t,w=lagfit(6,128.)
 for kind in ['silk','linen','velvet','narrow']:
  E=fabric(kind);S=grid(E,64);th,ph,D,A=build_table(E,S,20);X,W=make_features(E,S,D,A,t);reps=rep_cache(E,S,clusters(S,8),A,th,ph,4);U=lowbasis(X,W,16 if kind in ['silk','narrow'] else 8);C=(X@U).reshape(len(th),len(ph),len(t),U.shape[1]).astype(np.float16).astype(float);HH=htable(E,S,U,3)
  tab=half_table(E,S,th,ph,A,5,10);print('half table',kind,'valid entries',tab[-1].sum(),'total',tab[-1].size,'bytes scalar half',tab[-1].size*2,flush=True)
  r0=[];p0=[];p1=[];sp=[];sf=[];sh=[];sref=[];rf=[];ref2=[];bad=0
  for v,l in direction_set():
   av=direction_factor(E,S,v);al=direction_factor(E,S,l);h,dh,F,a,q,x,y=exact_spec(E,S,v,l,av,al,t,w);total=render_pair(E,S,v,l,av,al).mean(0)
   da=lookup(C,th,ph,v);db=lookup(C,th,ph,l);M=hlookup(HH,h,U.shape[1]);spec=max(0,F*np.sum(w*np.einsum('ki,ij,kj->k',da,M,db)))
   spec2,support=half_lookup(tab,v,l);bad+=int(support<.5)
   rest=rest_pred(E,reps,th,ph,v,l)
   r0.append(total);p0.append(spec+rest);p1.append(spec2+rest);sp.append(spec);sh.append(spec2);sref.append(a);rf.append(np.linalg.norm(rest-(total-a))/np.linalg.norm(total));ref2.append(np.linalg.norm(rest+spec-total)/np.linalg.norm(total))
  R=np.stack(r0);P=np.stack(p0);Q=np.stack(p1);print('combined',kind,'global factor total L2',np.linalg.norm(P-R)/np.linalg.norm(R),'mean/max relative per pair',np.mean(ref2),max(ref2),'rest mean err',np.mean(rf),'half table combined L2',np.linalg.norm(Q-R)/np.linalg.norm(R),'mean/max half pair',np.mean(np.linalg.norm(Q-R,axis=1)/np.linalg.norm(R,axis=1)),max(np.linalg.norm(Q-R,axis=1)/np.linalg.norm(R,axis=1)),'spec L2 factor/half',np.linalg.norm(np.array(sp)-sref)/np.linalg.norm(sref),np.linalg.norm(np.array(sh)-sref)/np.linalg.norm(sref),'half support<.5',bad,flush=True)
  # sample candidate directional integrated energy, same source angular law; no continuum claim.
  dd=qmc.Sobol(2,scramble=True,seed=381).random_base2(9);dirs=[dvec(np.rad2deg(np.arccos(z)),360*p) for z,p in dd]
  for thv in [0,60,85]:
   v=dvec(thv,0);out=np.zeros(3)
   for l in dirs:
    h=unit(v+l);da=lookup(C,th,ph,v);db=lookup(C,th,ph,l);M=hlookup(HH,h,U.shape[1]);F=fres(E,v,l,h)/(4*max(1e-20,v[2]));spec=max(0,F*np.sum(w*np.einsum('ki,ij,kj->k',da,M,db)));out+=spec+rest_pred(E,reps,th,ph,v,l)
   print('combined energy',kind,thv,out*2*np.pi/len(dirs),flush=True)
if __name__=='__main__':runfull()

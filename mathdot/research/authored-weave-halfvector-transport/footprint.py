from model import *
def footprint():
 for kind in ['silk','linen','velvet','narrow']:
  E=fabric(kind);S=grid(E,128);N=S['n']
  pairs=[(dvec(20,10),dvec(25,180)),(dvec(55,0),dvec(55,180)),(dvec(78,30),dvec(72,230))]
  for j,(v,l) in enumerate(pairs):
   val=render_pair(E,S,v,l).reshape(N,N,3);normal=render_pair(E,S,v,l,np.maximum(0,S['N']@v),np.maximum(0,S['N']@l)).reshape(N,N,3);mu=val.mean((0,1));r=val.max((0,1))-val.min((0,1));scale=np.linalg.norm(mu)
   for W in [.25,.5,1.,1.5,2.,2.25,3.,4.,5.,8.,16.]:
    k=round(W*N/2);a=uniform_filter(val,size=(k,k,1),mode='wrap');b=uniform_filter(normal,size=(k,k,1),mode='wrap')
    delta=np.linalg.norm(a-mu,axis=2);phase=float(np.sqrt(np.mean(delta*delta))/max(1e-30,scale));peak=float(delta.max()/max(scale,1e-30));base=rel2(a,b)
    rem=1-(2*np.floor((k*2/N)/2)/(k*2/N))**2;bound=rem*np.linalg.norm(r)/max(scale,1e-30)
    # phase shift by 1/16 yarn pitch, exact discrete footprint filter; variation of real physical averaged microstructure.
    mov=np.linalg.norm(a-np.roll(a,N//32,axis=1),axis=2);motion=np.sqrt(np.mean(mov*mov))/max(scale,1e-30)
    print('footprint',kind,j,W,'phase rms/max',phase,peak,'normal map error',base,'motion RMS',motion,'bound',bound,'violation',peak>bound+1e-8,flush=True)
def rel2(a,b):return np.linalg.norm(a-b)/max(1e-20,np.linalg.norm(a))
def cylgeom(E,R,s,y):
 z,N,T,B,A,cls,col,dx,dy=geom(E,s,y,True);ca=np.cos(s/R);si=np.sin(s/R);Nm=np.c_[si,np.zeros(len(s)),ca];Tm=np.c_[ca,np.zeros(len(s)),-si];Y=np.broadcast_to([0.,1.,0.],Nm.shape);P=Nm*(R+z)[:,None]+Y*y[:,None]
 g=1+z/R;n=unit(Nm-Tm*(dx/g)[:,None]-Y*dy[:,None]);t=unit(np.where((cls==1)[:,None],Y+Nm*dy[:,None],Tm*g[:,None]+Nm*dx[:,None]));b=np.cross(n,t);area=np.sqrt(g*g*(1+dy*dy)+dx*dx)
 return dict(P=P,N=n,T=t,B=b,A=area,C=col,cls=cls,Nm=Nm,Tm=Tm,z=z,s=s,y=y)
def cylvis(E,R,S,d,step=.017):
 P=S['P'];local=S['N']@d;vis=local>1e-8;maxrad=R+E.height+E.crimp;d2=d[0]**2+d[2]**2
 if d2<1e-12:return np.zeros(len(vis),bool)
 b=2*(P[:,0]*d[0]+P[:,2]*d[2]);c=P[:,0]**2+P[:,2]**2-maxrad**2;disc=b*b-4*d2*c;end=(-b+np.sqrt(np.maximum(0,disc)))/(2*d2)
 # rays entering cylinder immediately may eventually exit far side, need test interior regardless macro front.
 for t in np.arange(step,np.max(end)+step,step):
  ids=np.flatnonzero(vis&(t<end))
  if not len(ids):break
  X=P[ids]+t*d;rho=np.hypot(X[:,0],X[:,2]);hit=rho<R+geom(E,R*np.arctan2(X[:,0],X[:,2]),X[:,1])-2e-5;vis[ids[hit]]=False
 return np.maximum(0,local)*vis
def curvature():
 E=fabric('silk');plan=grid(E,64)
 for R in [4.,8.,16.,32.,64.]:
  s=(np.arange(128)+.5)*8/128-4;y=(np.arange(48)+.5)*2/48;S0,Y=np.meshgrid(s,y);S=cylgeom(E,R,S0.ravel(),Y.ravel())
  for j,(v,l) in enumerate([(dvec(20,0),dvec(30,180)),(dvec(50,10),dvec(55,190)),(dvec(70,45),dvec(70,210))]):
   av=cylvis(E,R,S,v);al=cylvis(E,R,S,l);F=local_brdf(E,S['N'],S['T'],S['B'],S['C'],v,l)
   den=np.mean(np.maximum(0,S['Nm']@v));ref=np.mean(F*(av*al*S['A'])[:,None],axis=0)/max(1e-20,den)
   # Exact local planar microgeometry integral, evaluated by true local tangent rotation, then macro projected average.
   sub=32;ss=(np.arange(sub)+.5)*8/sub-4;val=np.zeros(3);dv=0
   for x in ss:
    N=np.array([np.sin(x/R),0,np.cos(x/R)]);T=np.array([np.cos(x/R),0,-np.sin(x/R)]);B=np.array([0,1,0]);vv=np.array([v@T,v@B,v@N]);ll=np.array([l@T,l@B,l@N]);dv+=max(0,vv[2])/sub
    if vv[2]<=.01 or ll[2]<=.01:continue
    val+=render_pair(E,plan,vv,ll).mean(0)*vv[2]/sub
   val/=max(1e-20,dv);print('curvature radius/pitch',R,'pair',j,'full curved',ref,'local planar mixture',val,'relative L2',np.linalg.norm(val-ref)/np.linalg.norm(ref),flush=True)
if __name__=='__main__':
 footprint();curvature()

from seed import *
from dataclasses import replace
def inverse_lid(E,theta,az,lid,n=96,ss=2):
 X,Y=coord(E,n*ss);q0=np.c_[X.ravel(),Y.ravel()];ph=np.deg2rad(az);rot=np.array([[np.cos(ph),-np.sin(ph)],[np.sin(ph),np.cos(ph)]])
 q=q0@rot  # R(-az) for row-vector representation
 from scipy.spatial import cKDTree
 M,p0,q1,ds=forward_seed(E,theta,49);_,idx=cKDTree(q1).query(q);p=p0[idx].copy()
 active=np.linalg.norm(q,axis=1)<=E.radius
 for _ in range(4):
  v,J,w,ok=mapdiff(E,p,theta);det=np.linalg.det(J);res=q-v;good=active&ok&(det>.03);a=J[:,0,0];b=J[:,0,1];c=J[:,1,0];d=J[:,1,1];den=np.where(det>.03,det,1.)
  dp=np.c_[(d*res[:,0]-b*res[:,1])/den,(a*res[:,1]-c*res[:,0])/den];dp*=np.minimum(1.,1.5/np.maximum(1e-20,np.linalg.norm(dp,axis=1)))[:,None];p[good]+=dp[good];r=np.linalg.norm(p,axis=1);p*=np.minimum(1.,(E.A.cap-1e-6)/np.maximum(1e-20,r))[:,None]
 v,J,w,ok=mapdiff(E,p,theta);det=np.linalg.det(J);res=np.linalg.norm(q-v,axis=1);good=active&ok&(det>.03)&(res<1e-4)
 xy=p@rot.T;P=np.c_[xy,E.A.sag(np.linalg.norm(p,axis=1))];L=lightdirs(theta,np.zeros((1,2)),0.,az)[0]
 if lid is not None:
  yy=P[:,1]+L[1]*(.8-P[:,2])/max(1e-20,L[2]);good&=(yy>=lid[0])&(yy<=lid[1])&(L[2]>1e-5)
 value=np.where(good,w/np.maximum(det,1e-20),0.).reshape(n*ss,n*ss);return gaussian_filter(value.reshape(n,ss,n,ss).mean((1,3)),.65,mode='constant')
def checks():
 E=eye();n=96
 for th,az,lid in [(30,0,(-6,2.1)),(60,0,(-4,2.)),(60,45,(-4,1.)),(75,90,(-5,2.)),(85,90,(-4,0.5))]:
  true,flux=image(E,th,n=n,pow2=20,seed=47,soft=0.,lid=lid,az=az);no,_=image(E,th,n=n,pow2=20,seed=47,soft=0.,az=az);m=mask(E,n)
  inv=inverse_lid(E,th,az,lid,n=n);# cheap scalar dimming uses oracle flux, but cannot place shadows correctly.
  dim=no*true[m].sum()/max(1e-20,no[m].sum())
  print('lid',th,az,lid,'true flux',flux,'unoccluded',rel(no,true,m),'oracle scalar dim',rel(dim,true,m),'inverse',rel(inv,true,m),'flux error',abs(inv[m].sum()/max(1e-20,true[m].sum())-1),flush=True)
 for th in [0,35,70,82]:
  old,_=image(E,th,n=n,pow2=20,seed=47,soft=1.)
  for p in [1.,2.2,3.5]:
   diff=replace(E,pupil=p);new,_=image(diff,th,n=n,pow2=20,seed=47,soft=1.);m=mask(diff,n);print('pupil',th,p,'fixed iris same map error',rel(old,new,m),'visible irradiance fraction',new[m].sum()/new.sum(),flush=True)
  for dep,bow in [(E.depth+.25,E.bow+.17),(E.depth-.35,E.bow-.25)]:
   deformed=replace(E,depth=dep,bow=bow,pupil=3.);new,_=image(deformed,th,n=n,pow2=20,seed=47,soft=1.);print('shape dilation',th,dep,bow,'old atlas error',rel(old,new,mask(deformed,n)),flush=True)
 # spectral variation of small plausible synthetic n changes (not human measurement).
 for th in [30,70,82]:
  old,_=image(E,th,n=n,pow2=20,seed=47,soft=1.)
  for n1,n2 in [(1.373,1.334),(1.382,1.340),(1.42,1.32)]:
   ee=replace(E,n1=n1,n2=n2);new,_=image(ee,th,n=n,pow2=20,seed=47,soft=1.);print('spectral',th,n1,n2,'achromatic reuse L2',rel(old,new,mask(E,n)),flush=True)
if __name__=='__main__':checks()

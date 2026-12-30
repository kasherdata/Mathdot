from inverse import *
def seedmap(E,theta,n=16):
 from scipy.spatial import cKDTree
 X,Y=coord(E,n);q=np.c_[X.ravel(),Y.ravel()];M,p0,q0,d0=forward_seed(E,theta,49)
 _,idx=cKDTree(q0).query(q);p=p0[idx].copy()
 # high precision offline seed generation; retain nearest ray for invalid cells as conservative trial.
 for k in range(5):
  v,J,w,ok=mapdiff(E,p,theta);det=np.linalg.det(J);r=q-v;good=ok&(abs(det)>.02);a=J[:,0,0];b=J[:,0,1];c=J[:,1,0];d=J[:,1,1];den=np.where(abs(det)>.02,det,1.)
  dp=np.c_[(d*r[:,0]-b*r[:,1])/den,(a*r[:,1]-c*r[:,0])/den];dp*=np.minimum(1.,1.0/np.maximum(1e-20,np.linalg.norm(dp,axis=1)))[:,None]
  trial=p+np.where(good[:,None],dp,0.);rr=np.linalg.norm(trial,axis=1);trial*=np.minimum(1.,(E.A.cap-1e-6)/np.maximum(rr,1e-20))[:,None]
  vv,JJ,ww,okk=mapdiff(E,trial,theta);take=good&okk&(np.linalg.norm(q-vv,axis=1)<np.linalg.norm(r,axis=1));p[take]=trial[take]
 return p.reshape(n,n,2).astype(np.float16).astype(float)
def seed_lookup(E,pmap,xy):
 n=len(pmap);ix=(xy[:,0]/E.radius+1)*n/2-.5;iy=(xy[:,1]/E.radius+1)*n/2-.5
 return np.stack([map_coordinates(pmap[:,:,c],[iy,ix],order=1,mode='nearest') for c in range(2)],1)
def seed_inverse(E,theta,pmap,n=96,ss=2,tol=.005,steps=2,az=0.,lid=None):
 X,Y=coord(E,n*ss);ph=np.deg2rad(az);rot=np.array([[np.cos(ph),-np.sin(ph)],[np.sin(ph),np.cos(ph)]]);q=np.c_[X.ravel(),Y.ravel()]@rot;p=seed_lookup(E,pmap,q)
 def clip(p):
  r=np.linalg.norm(p,axis=1);return p*np.minimum(1.,(E.A.cap-1e-7)/np.maximum(1e-20,r))[:,None]
 p=clip(p);active=np.linalg.norm(q,axis=1)<=E.radius
 done=np.zeros(len(q),bool);used=np.zeros(len(q),int)
 for k in range(steps):
  v,J,w,ok=mapdiff(E,p,theta);det=np.linalg.det(J);res=q-v;valid=active&ok&(det>.035)&(np.linalg.norm(res,axis=1)<tol);done|=valid
  good=active&ok&(det>.035)&~done;a=J[:,0,0];b=J[:,0,1];c=J[:,1,0];d=J[:,1,1];den=np.where(det>.035,det,1.)
  dp=np.c_[(d*res[:,0]-b*res[:,1])/den,(a*res[:,1]-c*res[:,0])/den];dp*=np.minimum(1.,1.5/np.maximum(1e-20,np.linalg.norm(dp,axis=1)))[:,None];p[good]+=dp[good];p=clip(p);used[good]+=1
 v,J,w,ok=mapdiff(E,p,theta);det=np.linalg.det(J);res=np.linalg.norm(q-v,axis=1);ok=active&ok&(det>.035)&(res<tol)
 if lid is not None:
  xy=p@rot.T;P=np.c_[xy,E.A.sag(np.linalg.norm(p,axis=1))];L=lightdirs(theta,np.zeros((1,2)),0.,az)[0];yy=P[:,1]+L[1]*(.8-P[:,2])/max(1e-20,L[2]);ok&=(yy>=lid[0])&(yy<=lid[1])&(L[2]>1e-5)
 val=np.where(ok,w/np.maximum(det,1e-20),0.).reshape(n*ss,n*ss);value=gaussian_filter(val.reshape(n,ss,n,ss).mean((1,3)),.65,mode='constant')
 return value,(ok.sum(),active.sum(),np.sum(used),np.count_nonzero(used==0),np.count_nonzero(used==1),np.count_nonzero(used==2))
def run():
 for kind in ['standard','steep','shallow','extreme']:
  E=eye(kind);n=96;anchors=np.arange(0,86,10).tolist()+[85]
  for size in [16,32]:
   maps={a:seedmap(E,a,size) for a in anchors};prior=None
   for th in [5,25,45,65,75,82.5]:
    a=max(x for x in anchors if x<th);b=min(x for x in anchors if x>th);t=(th-a)/(b-a);pm=(1-t)*maps[a]+t*maps[b]
    ref,flux=image(E,th,n=n,pow2=20,seed=87,soft=0.);m=mask(E,n)
    # on the whole aperture, fail closed for positive det guard; actual folded directions still need atlas.
    _,_,_,d0=forward_seed(E,th,65)
    for steps in [1,2,3]:
     v,stat=seed_inverse(E,th,pm,n=n,ss=2,tol=.004,steps=steps);print('seedmap',kind,size,th,steps,'rel',rel(v,ref,m),'flux error',abs(v[m].sum()/ref[m].sum()-1),'detprobe min',d0.min(),'stats',stat,flush=True)


if __name__=='__main__':run()

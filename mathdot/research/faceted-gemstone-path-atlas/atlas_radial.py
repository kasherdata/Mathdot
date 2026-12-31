"""Authored convex virtual gemstone exit-path atlas; isolated CPU study.
The atlas predicts a face index, never interpolates optical radiance or accepts
an unchecked intersection. All exits and Fresnel weights recomputed per ray."""
import os,sys,time,json,math
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import numpy as np
from scipy.spatial import ConvexHull
from fractions import Fraction as Q
from PIL import Image
import gem
PI=np.pi
EPS=1e-8
CAP=48
LAM=[450,550,625]
SENSOR=np.exp(-.5*((np.array(LAM)[:,None]-gem.centers)/gem.sigma)**2);SENSOR/=SENSOR.sum(axis=0)
OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True)
N=int(sys.argv[2]) if len(sys.argv)>2 else 128
S=2
ANCHORS=[-.12,0,.12]
def vertices(cut):
 pts=[]
 for rad,z,n,phase in [(cut[0],.36,8,PI/8),(.84,.16,8,0),(1.,0.,16,0),(cut[1],-.53,8,PI/8),(.025,-.83,8,0)]:
  for i in range(n):
   a=2*PI*i/n+phase;pts.append((rad*np.cos(a),rad*np.sin(a),z))
 return np.array(pts)
def certify(cut,P):
 # Exact rational projected polygon vertices lifted onto represented candidate plane.
 # Convexity ensures the entire lifted polygon fits every other represented
 # positive halfspace with explicit strict stored margin.
 V=vertices(cut);data=[];exact_min=1.;refused=0
 for i,p in enumerate(P):
  k=int(np.argmax(abs(p[:3])));ids=[z for z in range(3) if z!=k]
  points=V[np.abs(V@p[:3]+p[3])<1e-7][:,ids]
  pts=points[ConvexHull(points).vertices]
  c=pts.mean(axis=0);pts=c+.999*(pts-c)
  margin=1.
  for u in pts:
   a=[Q(0)]*3
   for h,j in enumerate(ids):a[j]=Q(float(u[h]))
   a[k]=-(Q(float(p[3]))+sum(Q(float(p[j]))*a[j] for j in ids))/Q(float(p[k]))
   for j,r in enumerate(P):
    if j==i:continue
    y=-(sum(Q(float(r[z]))*a[z] for z in range(3))+Q(float(r[3])))
    margin=min(margin,float(y))
  if margin<=1e-8:refused+=1
  else:exact_min=min(exact_min,margin)
  edge=np.roll(pts,-1,axis=0)-pts
  # CCW oriented normalized inward edge normals, padded zero edges.
  e=np.stack([-edge[:,1],edge[:,0]],axis=1);e=gem.norm(e)
  b=-np.sum(e*pts,axis=1)
  data.append((ids,e,b,margin))
 maxe=max(len(x[1]) for x in data)
 axes=np.array([x[0] for x in data],np.int32);en=np.zeros((len(P),maxe,2));eb=np.ones((len(P),maxe))
 valid=np.zeros(len(P),bool);lens=[]
 for i,(ids,e,b,m) in enumerate(data):
  en[i,:len(e)]=e;eb[i,:len(e)]=b;valid[i]=m>1e-8;lens.append(len(e))
 return dict(axes=axes,en=en,eb=eb,valid=valid,lens=np.array(lens),maxe=maxe,exact_min=exact_min,refused=refused)
def camera(theta,size,s=1,phase=0):
 # modest moving orthographic camera, same image extent as original.
 c0=np.array([.22,-.38,1.55]);ang=theta+phase
 c=np.array([c0[0]*np.cos(ang)-c0[1]*np.sin(ang),c0[0]*np.sin(ang)+c0[1]*np.cos(ang),c0[2]+.35*np.sin(theta*2)])
 f,r,u=gem.basis(c);grid=(np.arange(size*s)+.5)/(size*s)*2.6-1.3
 x,y=np.meshgrid(grid,grid[::-1]);o=5*f+x.ravel()[:,None]*r+y.ravel()[:,None]*u;d=np.broadcast_to(-f,o.shape).copy()
 return o,d
def full(pos,dir,P):
 a=pos@P[:,:3].T+P[:,3];v=dir@P[:,:3].T
 with np.errstate(divide='ignore',invalid='ignore'):t=-a/v
 t=np.where((v>1e-10)&(t>EPS),t,np.inf);j=np.argmin(t,axis=1);u=t[np.arange(len(pos)),j]
 if not np.all(np.isfinite(u)):raise RuntimeError('lost inside ray')
 x=a+v*u[:,None];x[np.arange(len(pos)),j]=-1
 return u,j,np.max(x,axis=1)<-1e-7
def predict(pos,dir,P,cand,G,previous):
 j=np.maximum(cand,0);q=P[j];a=np.sum(pos*q[:,:3],axis=1)+q[:,3];v=np.sum(dir*q[:,:3],axis=1)
 with np.errstate(divide='ignore',invalid='ignore'):t=-a/v
 ok=(cand>=0)&previous&G['valid'][j]&(t>EPS)&(v>1e-10)&np.isfinite(t)
 # avoid NaN/infinite point arithmetic on rejected rows
 t1=np.where(ok,t,0);h=pos+t1[:,None]*dir
 chart=np.take_along_axis(h,G['axes'][j],axis=1)
 edge=np.sum(G['en'][j]*chart[:,None,:],axis=2)+G['eb'][j]
 ok &= np.min(edge,axis=1)>1e-7
 return t,j,ok
def spectral(d,t,lam):
 # moving actual analytic studio environment, independent from path atlas
 a=.9*t+.23
 q=d.copy();q[:,0]=np.cos(a)*d[:,0]-np.sin(a)*d[:,1];q[:,1]=np.sin(a)*d[:,0]+np.cos(a)*d[:,1]
 return gem.spectrum(q,int(t>0),lam)
def rays(theta,n,s,P,phase):
 o,d=camera(theta,n,s,phase);hit,t,n1=gem.intersect(o,d,P);point=o[hit]+t[hit,None]*d[hit];n1=n1[hit]
 # strict non-entry plane margin at original entry, nudge inward for the path
 vals=point@P[:,:3].T+P[:,3];j=np.argmin(np.linalg.norm(n1[:,None,:]-P[None,:,:3],axis=2),axis=1);vals[np.arange(len(point)),j]=-1
 return hit,point,d[hit],n1,np.max(vals,axis=1)<-1e-7
def octmap(P,size):
 x,y=np.meshgrid((np.arange(size)+.5)*2/size-1,(np.arange(size)+.5)*2/size-1)
 z=1-abs(x)-abs(y)
 xx=np.where(z<0,(1-abs(y))*np.sign(x),x)
 yy=np.where(z<0,(1-abs(x))*np.sign(y),y)
 d=gem.norm(np.stack([xx,yy,z],axis=-1).reshape(-1,3))
 q=np.zeros_like(d);_,j,_=full(q,d,P)
 return j.reshape(size,size).astype(np.int8)
def radial_lookup(p,table):
 s=table.shape[0];v=p/np.maximum(np.sum(abs(p),axis=1,keepdims=True),1e-30)
 x,y,z=v.T
 xx=np.where(z<0,(1-abs(y))*np.where(x<0,-1,1),x)
 yy=np.where(z<0,(1-abs(x))*np.where(y<0,-1,1),y)
 i=np.minimum(s-1,np.maximum(0,((xx+1)*.5*s).astype(np.int32)))
 j=np.minimum(s-1,np.maximum(0,((yy+1)*.5*s).astype(np.int32)))
 return table[j,i]
def ellipsoid_exit(pos,d):
 # coarse envelope, candidate only; never result.
 c=np.array([0.,0.,-.23]);scale=np.array([1.,1.,.68])
 q=(pos-c)/scale;v=d/scale
 A=np.sum(v*v,axis=1);B=np.sum(q*v,axis=1);C=np.sum(q*q,axis=1)-1
 t=(-B+np.sqrt(np.maximum(B*B-A*C,0)))/A
 return pos+np.maximum(t,0)[:,None]*d
def ring_exit(pos,d,cut):
 rings=[(-.83,.025),(-.53,cut[1]),(0.,1.),(.16,.84),(.36,cut[0])]
 t=np.full(len(pos),np.inf);z=pos[:,2];dz=d[:,2]
 with np.errstate(divide='ignore',invalid='ignore'):
  for z0,r0 in [rings[0],rings[-1]]:
   u=(z0-z)/dz;q=pos[:,:2]+u[:,None]*d[:,:2]
   ok=(u>EPS)&(np.sum(q*q,axis=1)<=r0*r0+1e-9)
   t=np.minimum(t,np.where(ok,u,np.inf))
  for (za,ra),(zb,rb) in zip(rings,rings[1:]):
   slope=(rb-ra)/(zb-za);r=ra+slope*(z-za);dr=slope*dz
   A=np.sum(d[:,:2]**2,axis=1)-dr*dr;B=2*(np.sum(pos[:,:2]*d[:,:2],axis=1)-r*dr);C=np.sum(pos[:,:2]**2,axis=1)-r*r
   disc=B*B-4*A*C;sqrt=np.sqrt(np.maximum(disc,0));Qv=-.5*(B+np.where(B>=0,1.,-1.)*sqrt)
   roots=[Qv/A,C/Qv,np.where(abs(A)<1e-10,-C/B,np.inf)]
   for u in roots:
    zz=z+u*dz
    ok=(u>EPS)&np.isfinite(u)&(disc>=0)&(zz>=za-1e-9)&(zz<=zb+1e-9)
    t=np.minimum(t,np.where(ok,u,np.inf))
 finite=np.isfinite(t)
 return np.where(finite[:,None],pos+np.where(finite,t,0)[:,None]*d,ellipsoid_exit(pos,d))
def walk(o,d,n1,prev,P,G,theta,lam,ior,cap,atlas=None,training=False):
 tr,refl,F,valid=gem.refraction(d,n1,1/gem.ior(lam,ior),1,gem.ior(lam,ior))
 if not np.all(valid):raise RuntimeError('entry')
 accum=F*spectral(refl,theta,lam)
 W=1-F;pos=o+tr*EPS*4;dir=tr;idx=np.arange(len(o));margin=prev.copy()
 receipts=[];faces=np.full((len(o),cap),-1,np.int8) if training else None
 stats=dict(full=0,accepted=0,rejected=0,steps=0,candidate_tests=0,plane_proxy=0,edge_proxy=0)
 snapshots={}
 for step in range(cap):
  if not len(idx):break
  stats['steps']+=len(idx)
  if atlas is None:
   t,j,safe=full(pos,dir,P);stats['full']+=len(idx);stats['plane_proxy']+=len(idx)*len(P)
  else:
   cand=radial_lookup(ellipsoid_exit(pos,dir) if atlas[0]=='sphere' else ring_exit(pos,dir,atlas[2]),atlas[1])
   has=cand>=0;stats['candidate_tests']+=int(has.sum())
   t,j,ok=predict(pos,dir,P,cand,G,margin)
   stats['accepted']+=int(ok.sum());stats['rejected']+=int((has&~ok).sum())
   stats['edge_proxy']+=int(G['lens'][np.maximum(cand[has],0)].sum());stats['plane_proxy']+=int(has.sum())
   q=~ok;safe=ok.copy()
   if q.any():
    t[q],j[q],safe[q]=full(pos[q],dir[q],P);stats['full']+=int(q.sum());stats['plane_proxy']+=int(q.sum())*len(P)
  if training:faces[idx,step]=j
  point=pos+t[:,None]*dir;n2=P[j,:3]
  trans,refl,R,ok=gem.refraction(dir,-n2,gem.ior(lam,ior),gem.ior(lam,ior),1)
  q=idx[ok];accum[q]+=W[q]*(1-R[ok])*spectral(trans[ok],theta,lam);W[idx]*=R
  if step+1 in (12,24,48,96):snapshots[step+1]=accum.copy()
  keep=W[idx]>1e-9;idx=idx[keep];dir=refl[keep];pos=point[keep]+dir*EPS*4;margin=safe[keep]
 if training:return faces,stats
 for k in (12,24,48,96):
  if k<=cap and k not in snapshots:snapshots[k]=accum.copy()
 return accum,stats,snapshots,W
def train(cut,ior,P,G,size,phase):
 bank=np.full((len(ANCHORS),len(LAM),size*size,CAP),-1,np.int8)
 for a,theta in enumerate(ANCHORS):
  hit,o,d,n,prev=rays(theta,size,1,P,phase)
  for l,lam in enumerate(LAM):
   f,st=walk(o,d,n,prev,P,G,theta,lam,ior,CAP,training=True);bank[a,l,hit]=f
 return bank
def lookup(bank,theta,hit,size,l):
 a=int(np.argmin(abs(np.array(ANCHORS)-theta)))
 k=np.flatnonzero(hit);y=k//(N*S);x=k%(N*S)
 i=np.minimum(size-1,(x*size)//(N*S));j=np.minimum(size-1,(y*size)//(N*S))
 return bank[a,l,j*size+i]
def display(a):
 return gem.display(a)
def images(vals,hit):
 result={}
 for k,q in vals.items():
  a=np.broadcast_to(np.array([.045,.055,.075]),(N*S*N*S,3)).copy();a[hit]=q
  result[k]=a.reshape(N,S,N,S,3).mean(axis=(1,3))
 return result
def save(im,name):Image.fromarray(np.uint8(np.clip(display(im)*255+.5,0,255))).save(OUT+'/'+name+'.png')
ALL=[]
for ci,(cut,ior,phase) in enumerate([((.52,.37),2.42,0.),((.68,.43),1.76,.57)]):
 P=gem.planes(cut);G=certify(cut,P)
 assert not G['refused']
 st=time.perf_counter();bank=octmap(P,64);training=time.perf_counter()-st
 print('cut',ci,'planes',len(P),'poly vertices margin',G['exact_min'],'train',training,flush=True)
 for frame,theta in enumerate([-.105,.065]):
  hit,o,d,n,prev=rays(theta,N,S,P,phase)
  vals={k:np.zeros((len(o),3)) for k in ['ordinary','12','24','full48','atlas48','reference96']}
  report={'cut':ci,'frame':frame,'theta':theta,'hit_subpixels':int(hit.sum()),'planes':len(P),'atlas_bytes':int(bank.nbytes),'cert_margin':G['exact_min'],'face_edge_max':G['maxe'],'training_seconds':training,'full':[],'atlas':[],'max_path_color_delta':0.,'mean_reference_tail':0.}
  if ci==1 and frame==3: # unseen lighting + direction, authored cut trained separately (not shared)
   pass
  for l,lam in enumerate(LAM):
   t=time.perf_counter();r,st,sn,w=walk(o,d,n,prev,P,G,theta,lam,ior,96);report['full'].append({'sec':time.perf_counter()-t,**st})
   # same-work exact48 baseline timing, not inferred from 96 time
   t=time.perf_counter();r48,st48,_,_=walk(o,d,n,prev,P,G,theta,lam,ior,48);fullsec=time.perf_counter()-t
   ca=('ring',bank,cut)
   t=time.perf_counter();q,sa,_,_=walk(o,d,n,prev,P,G,theta,lam,ior,48,atlas=ca);atlas_sec=time.perf_counter()-t
   report['atlas'].append({'sec':atlas_sec,'full48_sec':fullsec,'full48_stats':st48,**sa})
   t=time.perf_counter();qq,ss,_,_=walk(o,d,n,prev,P,G,theta,lam,ior,48,atlas=('sphere',bank,cut));report.setdefault('sphere',[]).append({'sec':time.perf_counter()-t,'delta':float(np.max(abs(qq-r48))),**ss})
   report['max_path_color_delta']=max(report['max_path_color_delta'],float(np.max(abs(q-r48))))
   report['mean_reference_tail']+=float(np.mean(w))*12.5/len(LAM)
   tr,refl,F,_=gem.refraction(d,n,1/gem.ior(lam,ior),1,gem.ior(lam,ior))
   vv={'ordinary':F*spectral(refl,theta,lam)+(1-F)*spectral(tr,theta,lam),'12':sn[12],'24':sn[24],'full48':r48,'atlas48':q,'reference96':r}
   for k,v in vv.items():vals[k]+=v[:,None]*SENSOR[l]
  im=images(vals,hit);ref=im['reference96'];mask=np.any(ref!=np.array([.045,.055,.075]),axis=2)
  report['metrics']={k:float(np.sqrt(np.mean((display(a[mask])-display(ref[mask]))**2))) for k,a in im.items()}
  for k,a in im.items():save(a,f'{ci}-{frame}-{k}')
  ALL.append(report);json.dump(ALL,open(OUT+'/results.json','w'),indent=2)
  print('frame',ci,frame,'delta',report['max_path_color_delta'],'accept',sum(x['accepted'] for x in report['atlas']),'steps',sum(x['steps'] for x in report['atlas']),flush=True)

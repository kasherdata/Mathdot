"""Neutral synthetic sleeve/tube articulated deformation witness.
Analytic volume-preserving Frenet reference is authored, not anatomical ground truth.
"""
import math,numpy as np
PI=math.pi
def smooth(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def config(kind):
 if kind=='elbow':return .095,.174,.186
 if kind=='shoulder':return .145,.195,.195
 raise ValueError(kind)
def rest(kind,N=121,M=64):
 w,a,b=config(kind);s=np.linspace(-a,b,N);ang=np.arange(M)*2*PI/M
 t=(s+a)/(a+b)
 if kind=='elbow':
  ry=.029+.009*np.exp(-((s+.09)/.055)**2)-.009*smooth((s+.015)/.15);rz=.024+.008*np.exp(-((s+.08)/.07)**2)-.005*smooth((s+.04)/.16)
 else:
  ry=.048+.012*np.exp(-((s+.09)/.08)**2)-.026*smooth((s+.035)/.19);rz=.039+.013*np.exp(-((s+.075)/.08)**2)-.018*smooth((s+.025)/.19)
 y=ry[:,None]*np.cos(ang);z=rz[:,None]*np.sin(ang)
 # Small symmetric-seam texture geometry; not a biological anatomy model.
 y*=1+.025*np.cos(2*ang)[None,:]*np.sin(PI*t)[:,None];z*=1+.018*np.cos(4*ang)[None,:]*np.sin(PI*t)[:,None]
 P=np.stack([np.broadcast_to(s[:,None],y.shape),y,z],axis=-1)
 return s,ang,P
def anglefield(s,w,a):
 t=np.clip((s+w)/(2*w),0,1);theta=a*smooth(t);k=np.where((t>0)&(t<1),a*6*t*(1-t)/(2*w),0)
 return theta,k
def center_reference(s,w,a):
 # High resolution independent numerical integrator of unit centerline tangent.
 x=np.linspace(-w,w,40001);th,_=anglefield(x,w,a);t=np.stack([np.cos(th),np.sin(th)],1)
 c=np.vstack([np.zeros(2),np.cumsum((t[1:]+t[:-1])*.5*np.diff(x)[:,None],axis=0)]);c[:,0]-=w
 C=np.column_stack([np.interp(s,x,c[:,i]) for i in range(2)])
 C[s<-w]=np.column_stack([s[s<-w],np.zeros(np.sum(s<-w))])
 C[s>w]=c[-1]+(s[s>w,None]-w)*[math.cos(a),math.sin(a)]
 R=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
 T=c[-1]-R@np.array([w,0])
 return C,T
def reference(P,s,w,a,uncompressed=False):
 th,k=anglefield(s,w,a);C,T=center_reference(s,w,a)
 y=P[:,:,1];disc=1-2*k[:,None]*y
 if np.min(disc)<=0:return None,T,float(np.min(disc))
 q=y if uncompressed else 2*y/(1+np.sqrt(disc))
 n=np.stack([-np.sin(th),np.cos(th)],1)
 out=P.copy();out[:,:,:2]=C[:,None,:]+n[:,None,:]*q[:,:,None]
 return out,T,float(np.min(disc))
def qmul(q,r):
 # Broadcast scalar-first quaternions.
 w=q[...,0]*r[...,0]-np.sum(q[...,1:]*r[...,1:],axis=-1)
 v=q[...,:1]*r[...,1:]+r[...,:1]*q[...,1:]+np.cross(q[...,1:],r[...,1:])
 return np.concatenate([w[...,None],v],axis=-1)
def dq_params(s,w,a,T,offset=0.):
 should=smooth((s+w)/(2*w))
 R=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
 shift=np.array([0.,offset]);T=T+(np.eye(2)-R)@shift
 q0=np.array([1.,0.,0.,0.]);q1=np.array([math.cos(a/2),0.,0.,math.sin(a/2)])
 d1=.5*qmul(np.r_[0,T,0],q1)
 q=(1-should[:,None])*q0+should[:,None]*q1;d=should[:,None]*d1
 norm=np.linalg.norm(q,axis=1);q=q/norm[:,None];d=d/norm[:,None];d-=np.sum(q*d,axis=1)[:,None]*q
 conj=q*np.array([1,-1,-1,-1]);tr=2*qmul(d,conj)[:,1:]
 ang=2*np.arctan2(q[:,3],q[:,0]);return ang,tr,should,R,T
def pose(P,s,w,a,T,mode='dqs',offset=0.):
 th,tr,weights,R,T=dq_params(s,w,a,T,offset)
 if mode=='lbs':
  q=P.copy();dest=P[:,:,:2]@R.T+T;wt=weights[:,None,None];q[:,:,:2]=(1-wt)*P[:,:,:2]+wt*dest
  return q,True,None
 n=np.stack([-np.sin(th),np.cos(th)],1);t=np.stack([np.cos(th),np.sin(th)],1)
 C=s[:,None]*t+tr[:,:2];out=P.copy();out[:,:,:2]=C[:,None,:]+n[:,None,:]*P[:,:,1,None]
 if mode=='dqs':return out,True,None
 # Endpoint-constrained authored sweep baseline/candidate, independent of reference interior.
 if mode in ['hermite3','hermite5','hermite5average']:
  w2=2*w;u0=np.clip((s+w)/w2,0,1)
  A=np.array([-w,0]);B=np.array([w,0])@R.T+T
  M0=w2*np.array([1.,0.]);M1=w2*R[:,0]
  # Coefficients from endpoint positions, tangents, and (quintic only) zero endpoint acceleration.
  if mode=='hermite3':
   co=np.array([A,M0,3*(B-A)-2*M0-M1,2*(A-B)+M0+M1])
  else:
   D=B-A-M0;E=M1-M0
   co=np.array([A,M0,[0.,0.],10*D-4*E,-15*D+7*E,6*D-3*E])
  C=sum(v[None,:]*u0[:,None]**j for j,v in enumerate(co))
  d=sum(j*v[None,:]*u0[:,None]**(j-1)/w2 for j,v in enumerate(co) if j>=1)
  dd=sum(j*(j-1)*v[None,:]*u0[:,None]**(j-2)/w2**2 for j,v in enumerate(co) if j>=2)
  left=s<-w;right=s>w
  C[left]=np.column_stack([s[left],np.zeros(left.sum())]);d[left]=[1,0];dd[left]=0
  C[right]=s[right,None]*R[:,0]+T;d[right]=R[:,0];dd[right]=0
  lam=np.linalg.norm(d,axis=1);u=d/np.maximum(lam[:,None],1e-12);nn=np.column_stack([-u[:,1],u[:,0]])
  k=(d[:,0]*dd[:,1]-d[:,1]*dd[:,0])/np.maximum(lam,1e-12)**3
  if np.any(lam<.35) or np.any(lam>2.5):return out,False,'stretch'
  y=P[:,:,1];z=P[:,:,2]
  if mode=='hermite5average':yy=y/np.sqrt(lam[:,None]);zz=z/np.sqrt(lam[:,None])
  else:
   disc=1-2*k[:,None]*y/lam[:,None]
   if np.min(disc)<.10:return out,False,float(np.min(disc))
   yy=2*y/lam[:,None]/(1+np.sqrt(disc));zz=z
  out[:,:,:2]=C[:,None,:]+nn[:,None,:]*yy[:,:,None];out[:,:,2]=zz
  return out,True,float(np.min(lam))
 # Independent candidate: extract the actual posed DQ section-axis curve,
 # align each section to its tangent rather than the blended frame, correct mean axial stretch.
 dC=np.gradient(C,s,axis=0,edge_order=2);lam=np.linalg.norm(dC,axis=1);u=dC/np.maximum(lam[:,None],1e-12);nn=np.column_stack([-u[:,1],u[:,0]])
 rot=np.unwrap(np.arctan2(u[:,1],u[:,0]));k=np.gradient(rot,s,edge_order=2)/np.maximum(lam,1e-12)
 if np.any(lam<.35) or np.any(lam>2.5):return out,False,'stretch'
 y=P[:,:,1];z=P[:,:,2]
 if mode=='average':
  yy=y/np.sqrt(lam[:,None]);zz=z/np.sqrt(lam[:,None])
 else:
  disc=1-2*k[:,None]*y/lam[:,None]
  if np.min(disc)<.18:return out,False,float(np.min(disc))
  yy=2*y/lam[:,None]/(1+np.sqrt(disc));zz=z
 out[:,:,:2]=C[:,None,:]+nn[:,None,:]*yy[:,:,None];out[:,:,2]=zz
 return out,True,float(np.min(lam))
def mesh(P):
 N,M=P.shape[:2];V=P.reshape(-1,3).tolist();F=[]
 for j in range(N-1):
  for i in range(M):
   a=j*M+i;b=j*M+(i+1)%M;c=b+M;d=a+M;F.extend([(a,b,c),(a,c,d)])
 ca=len(V);V.append(P[0].mean(0));cb=len(V);V.append(P[-1].mean(0))
 for i in range(M):
  F.append((ca,(i+1)%M,i));F.append((cb,(N-1)*M+i,(N-1)*M+(i+1)%M))
 # Check orientation; surface uses (around theta, axial), positive.
 return np.array(V),np.array(F,dtype=np.int32)
def volume(P):
 V,F=mesh(P);t=V[F];return abs(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)
def measures(P,Q,R,s,w):
 err=np.linalg.norm(Q-R,axis=-1);jo=np.abs(s)<w
 # Edge stretch vs rest (longitudinal and circumferential).
 dx=np.linalg.norm(np.diff(Q,axis=0),axis=-1)/np.maximum(1e-12,np.linalg.norm(np.diff(P,axis=0),axis=-1))
 dc=np.linalg.norm(np.roll(Q,-1,axis=1)-Q,axis=-1)/np.maximum(1e-12,np.linalg.norm(np.roll(P,-1,axis=1)-P,axis=-1))
 # signed axial orientation for side ring triangulation excludes caps; compare outward approximate reference
 V,F=mesh(Q);T=V[F[:-2*P.shape[1]]]
 C=Q.mean(1);row=np.repeat(np.arange(P.shape[0]-1),2*P.shape[1]);ct=.5*(C[row]+C[row+1]);area=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])
 flip=int(np.sum(np.einsum('ij,ij->i',area,T.mean(1)-ct)<-1e-12))
 return dict(rms_mm=float(np.sqrt(np.mean(err[jo]**2))*1000),global_rms_mm=float(np.sqrt(np.mean(err**2))*1000),max_mm=float(err.max()*1000),vol_pct=float(100*(volume(Q)/volume(P)-1)),ax05=float(np.quantile(dx,.05)),ax95=float(np.quantile(dx,.95)),circ05=float(np.quantile(dc,.05)),circ95=float(np.quantile(dc,.95)),flip_proxy=flip)
def run():
 import json
 for kind,angles in [('elbow',[30,60,90,105,120]),('shoulder',[25,50,75,90,105])]:
  s,_,P=rest(kind);w,_,_=config(kind)
  for adeg in angles:
   a=np.deg2rad(adeg);R,T,disc=reference(P,s,w,a)
   if R is None:print('REFUSE reference',kind,adeg,disc);continue
   print('REFERENCE',kind,adeg,'disc',disc,'vol_pct',100*(volume(R)/volume(P)-1))
   for off in [0.,.70*(max(P[:,:,1].ravel()) if kind=='shoulder' else max(P[:,:,1].ravel()))]:
    for mode in ['lbs','dqs','average','jacobian','hermite3','hermite5','hermite5average']:
     Q,ok,detail=pose(P,s,w,a,T,mode,off)
     print('POSE',kind,adeg,'offset_mm',round(off*1000,3),mode,ok,detail,json.dumps(measures(P,Q,R,s,w)))
if __name__=='__main__':run()

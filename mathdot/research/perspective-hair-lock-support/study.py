import numpy as np,json,subprocess,os
from scipy.interpolate import CubicHermiteSpline
PI=np.pi; FOCAL=300.; KNOT=np.linspace(0,1,9)
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
def raw_center(k,j,s,t):
 # Several original locks, authored movement grows from fixed roots; no real person/asset.
 x=(j-2)*.032;z=.22-.04*(j%2)
 if k=='curl':
  p=np.stack([x+.045*np.sin(2*PI*1.8*s+.2*j)*s,.04*np.cos(2*PI*1.8*s+.2*j)*s,z-.47*s],-1)
 elif k=='cross':
  p=np.stack([x*(1-1.75*s)+.027*np.sin(PI*s+j*.3)*s,.018*np.sin(2*PI*s+j*.5)+.011*j,z-.48*s],-1)
 else:
  p=np.stack([x+.07*np.sin(PI*s)*np.sin(.8+j*.6),.06*np.sin(2*PI*s+.5*j)*s,z-.5*s],-1)
 # root stable: optional yaw + lateral sway, fixed tip semantics are author key path
 p+=t*np.stack([.056*s*s*np.sin(2*PI*s+j*.45),.052*s*s*np.cos(PI*s+j*.31),.033*s*s*np.sin(PI*s)],-1)
 return p
def raw(k,j,s,t):
 h=1e-5;C=raw_center(k,j,s,t);T=unit(raw_center(k,j,s+h,t)-raw_center(k,j,s-h,t));U=unit(np.cross(T,[0,1,0]));V=unit(np.cross(T,U))
 r=(.015+.002*(j%2))*(.18+.82*(1-s)*(1-.25*s));r*=1+.13*np.sin(7*PI*s+.3*j)*np.sin(PI*s)
 angle=.7*s+.25*np.sin(3*PI*s)
 X=(U*np.cos(angle)[...,None]+V*np.sin(angle)[...,None])*r[...,None];Y=(-U*np.sin(angle)[...,None]+V*np.cos(angle)[...,None])*(r*(.55+.17*np.cos(2*PI*s+j)))[...,None]
 return np.stack([C,X,Y],-2)
def make(k,j,t):
 # Exact represented source: linear interpolation of two authored Hermite control sets.
 ss=np.clip(KNOT,0,1-1e-7);h=1e-6
 def q(p):
  Z=raw(k,j,ss,p);D=(raw(k,j,np.minimum(ss+h,1-1e-7),p)-raw(k,j,np.maximum(ss-h,0),p))/(np.minimum(ss+h,1-1e-7)-np.maximum(ss-h,0))[:,None,None];return Z,D
 A,B=q(0);C,D=q(1)
 return CubicHermiteSpline(KNOT,A*(1-t)+C*t,B*(1-t)+D*t,axis=0)
def camera(i,f):
 az=[-.25,1.15,2.35][i]+.23*np.sin(2*PI*f);dist=[.8,.67,.85][i]*(1+.1*np.cos(2*PI*f))
 ctr=np.array([0,0,-.01]);eye=ctr+np.array([dist*np.cos(az),dist*np.sin(az),.10+.09*np.sin(PI*f)]);Z=unit(ctr-eye);X=unit(np.cross(Z,[0,0,1]));Y=np.cross(X,Z);return eye,np.stack([X,Y,Z],1)
def proj(p,eye,B):
 q=(p-eye)@B;return FOCAL*q[...,:2]/q[...,2:]
def analytic(q,s,t):
 W=q(s);D=q(s,1);C,U,V=np.moveaxis(W,-2,0);Cc,Us,Vs=np.moveaxis(D,-2,0)
 co=np.cos(t)[...,None];si=np.sin(t)[...,None]
 P=C+U*co+V*si;Ps=Cc+Us*co+Vs*si;Pt=-U*si+V*co
 N=unit(np.cross(Pt,Ps))
 return P,N
def ring_support(q,s,eye,B):
 W=q(s);D=q(s,1);C,U,V=np.moveaxis(W,-2,0);Cc=D[:,0,:];p=(C-eye)@B;u=U@B;v=V@B;d=Cc@B
 tangent=d[:,:2]*p[:,2,None]-p[:,:2]*d[:,2,None];ts=np.linalg.norm(tangent,axis=1)
 n=unit(np.stack([-tangent[:,1],tangent[:,0]],1))
 a=np.sum(n*p[:,:2],1);b=np.sum(n*u[:,:2],1);c=np.sum(n*v[:,:2],1)
 D=p[:,2];e=u[:,2];f=v[:,2]
 # derivative numerator K cos + J sin + H.
 K=c*D-a*f;J=a*e-b*D;H=c*e-b*f
 mag=np.hypot(K,J);zmargin=D-np.hypot(e,f);ok=(ts>2e-4)&(mag>1e-9)&(np.abs(H)<mag*.98)&(zmargin>.08)
 ph=np.arctan2(J,K);A=np.arccos(np.clip(-H/np.maximum(mag,1e-30),-1,1));v0=ph-A;v1=ph+A
 def val(t):return (a+b*np.cos(t)+c*np.sin(t))/(D+e*np.cos(t)+f*np.sin(t))
 swap=val(v1)>val(v0);theta=np.where(swap,v1,v0);other=np.where(swap,v0,v1)
 theta=np.unwrap(theta);span=(other-theta)%(2*PI)
 # Strong conventional orthographic projection of ring, exact support in orthographic case.
 ortho=np.unwrap(np.arctan2(c,b))
 return theta,span,ortho,ok,(a,b,c,D,e,f),val
def adapt(q,n,eye,B):
 # Screen-space curvature equalized sampling plus exact source knots.
 s=np.linspace(0,1,513);P=proj(q(s)[:,0,:],eye,B)
 h=s[1]-s[0];acc=np.linalg.norm(np.gradient(np.gradient(P,h,axis=0),h,axis=0),axis=-1)
 # Include radius/frame variation to avoid centerline-only bias.
 for a in [0,PI/2,PI,3*PI/2]:
  p=proj(analytic(q,s,np.full_like(s,a))[0],eye,B)
  acc=np.maximum(acc,np.linalg.norm(np.gradient(np.gradient(p,h,axis=0),h,axis=0),axis=-1))
 v=np.sqrt(np.maximum(acc,1));c=np.cumsum((v[1:]+v[:-1])*.5*h);c=np.r_[0,c];c/=c[-1]
 # Keep exactly n axial sections: iterative highest integrated-cost split, mandatory knot intervals.
 result=list(KNOT)
 while len(result)<n+1:
  costs=np.diff(np.interp(result,s,c));j=np.argmax(costs);mid=(np.interp(result[j],s,c)+np.interp(result[j+1],s,c))*.5;result.insert(j+1,float(np.interp(mid,c,s)))
 return np.array(result)
def ring_angles(q,s,m,eye,B,mode):
 t,span,orth,ok,coeff,_=ring_support(q,s,eye,B)
 # For each whole strand preserve canonical root/tip rings, fade support near ends.
 # Choose winding phase representative nearest zero at the root. Large twists refuse.
 phase=t-2*PI*round(t[0]/(2*PI));ort=orth-2*PI*round(orth[0]/(2*PI))
 blend=np.minimum(np.clip(s/.09,0,1),np.clip((1-s)/.09,0,1))
 if mode=='support':
  # All or nothing fixed ring fallback on ill-conditioned sections or excessive local phase winding.
  if not ok.all() or np.max(abs(np.diff(phase)))>.8 or np.max(abs(phase))>3*PI:
   return np.broadcast_to(np.arange(m)*2*PI/m,(len(s),m)),False
  p=phase*blend;sp=PI+(span-PI)*blend
  theta=p[:,None]+np.concatenate([sp[:,None]*np.arange(m//2)/(m//2),sp[:,None]+(2*PI-sp[:,None])*np.arange(m//2)/(m//2)],1)
 elif mode=='ortho':
  if not ok.all() or np.max(abs(np.diff(ort)))>.8 or np.max(abs(ort))>3*PI:return np.broadcast_to(np.arange(m)*2*PI/m,(len(s),m)),False
  theta=ort[:,None]*blend[:,None]+np.arange(m)*2*PI/m
 else:theta=np.broadcast_to(np.arange(m)*2*PI/m,(len(s),m))
 return theta,True
def mesh(q,s,m,eye,B,mode):
 if mode=='ribbon':
  theta,span,orth,ok,*_=ring_support(q,s,eye,B);ang=np.stack([theta,theta+span],1);m=2
 else:ang,ok=ring_angles(q,s,m,eye,B,mode)
 S=np.broadcast_to(s[:,None],ang.shape);P,N=analytic(q,S,ang);F=[]
 for i in range(len(s)-1):
  for j in range(m if mode!='ribbon' else 1):
   a=i*m+j;b=i*m+(j+1)%m;c=(i+1)*m+(j+1)%m;d=(i+1)*m+j;F.extend([[a,c,b],[a,d,c]])
 P=P.reshape(-1,3);N=N.reshape(-1,3)
 if mode!='ribbon':
  # identical center cap anchors; phase fixed at endpoints. Reference ring radii exact.
  for z in [0,1]:
   off=len(P);C=q(np.array([z]))[0,0];T=unit(q(np.array([z]),1)[0,0]);P=np.vstack([P,C]);N=np.vstack([N,(-1 if z==0 else 1)*T])
   for j in range(m):
    a=j if not z else (len(s)-1)*m+j;b=(j+1)%m if not z else (len(s)-1)*m+(j+1)%m;F.append([off,a,b]if z==0 else[off,b,a])
 return P,N,np.array(F,int),bool(np.all(ok)),ang
def join(ms):
 P=[];N=[];F=[];n=0
 for p,z,f,*_ in ms:P.append(p);N.append(z);F.append(f+n);n+=len(p)
 return np.concatenate(P),np.concatenate(N),np.concatenate(F)
def cert(q,s,theta,eye,B):
 # All within authored cubic knots (adapt includes knots). Bound in per-cell local x,y.
 C=q.c;mxE=0;mxBound=0;mxScr=0;mxScBound=0;minz=1e9;viol=0
 for j in range(len(s)-1):
  a,b=s[j:j+2];h=b-a;z=q(np.array([a,b]));D=q(np.array([a,b]),1);DD=q(np.array([a,b]),2)
  # Exact cubic Hermite restricted Bezier hull; derivative hull.
  cp=np.stack([z[0],z[0]+D[0]*h/3,z[1]-D[1]*h/3,z[1]])
  d=3*np.diff(cp,axis=0);dd=2*np.diff(d,axis=0)
  # control vector sums (not universal whole-arc radius), camera position bounds
  rad=np.max(np.linalg.norm(cp[:,1:],axis=-1),axis=0).sum()
  d1=np.max(np.linalg.norm(d[:,1:],axis=-1),axis=0).sum()
  d2=np.max(np.linalg.norm(dd,axis=-1),axis=0).sum()
  centers=(cp[:,0]-eye)@B;uv=cp[:,1:]@B;zmin=np.min(centers[:,2])-np.max(abs(uv[:,:,2]),axis=0).sum()
  rho=np.max(np.linalg.norm(centers[:,:2],axis=-1))+np.max(np.linalg.norm(uv[:,:,:2],axis=-1),axis=0).sum()
  minz=min(minz,zmin);lip=FOCAL*(1/zmin+rho/zmin**2) if zmin>0 else np.inf
  row=np.c_[theta,np.asarray(theta[:,0])+2*PI];a0=row[j,:-1];a1=row[j+1,:-1];b0=row[j,1:];b1=row[j+1,1:]
  tx=np.maximum(abs(a1-a0),abs(b1-b0));ty=np.maximum(abs(b0-a0),abs(b1-a1));txy=abs((b1-a1)-(b0-a0))
  E=(d2+2*d1*tx+rad*tx*tx)/8+rad*ty*ty/8+(d1*ty+rad*tx*ty+rad*txy)/4
  # Independent dense samples per patch using bilinear theta chart, piecewise affine surface.
  for x,y in [(x,y)for x in [.15,.4,.63,.85]for y in [.12,.37,.62,.89]]:
   th=(1-x)*((1-y)*a0+y*b0)+x*((1-y)*a1+y*b1)
   V=analytic(q,np.full_like(th,a+h*x),th)[0]
   P00=analytic(q,np.full_like(th,a),a0)[0];P01=analytic(q,np.full_like(th,a),b0)[0];P10=analytic(q,np.full_like(th,b),a1)[0];P11=analytic(q,np.full_like(th,b),b1)[0]
   W=(1-y)*P00+(y-x)*P01+x*P11 if y>=x else (1-x)*P00+(x-y)*P10+y*P11
   e=np.linalg.norm(V-W,axis=-1);scr=np.linalg.norm(proj(V,eye,B)-proj(W,eye,B),axis=-1)
   mxE=max(mxE,e.max());mxBound=max(mxBound,E.max());mxScr=max(mxScr,scr.max());mxScBound=max(mxScBound,(E*lip).max());viol+=int(np.count_nonzero((e>E+1e-12)|(scr>E*lip+1e-8)))
 return dict(world_obs=mxE,world_bound=mxBound,screen_obs=mxScr,screen_bound=mxScBound,viol=int(viol),minz=minz)
def native(M,target,name):
 P,N,F=M
 with open(name+'.bin','wb')as f:np.asarray([len(P),F.size],np.uint32).tofile(f);P.astype(np.float32).tofile(f);N.astype(np.float32).tofile(f);F.astype(np.uint32).tofile(f)
 subprocess.run(['./native',name+'.bin',name+'.out',str(target)],check=True)
 with open(name+'.out','rb')as f:n,m=np.fromfile(f,np.uint32,2);p=np.fromfile(f,np.float32,3*n).reshape(-1,3);N=np.fromfile(f,np.float32,3*n).reshape(-1,3);F=np.fromfile(f,np.uint32,m).reshape(-1,3)
 return p,N,F
def main():
 for k in ['smooth','curl','cross']:
  for ci in range(3):
   for fr,t in enumerate(np.linspace(0,1,5)):
    eye,B=camera(ci,t);Q=[make(k,j,t) for j in range(5)]
    ref=join([mesh(q,np.linspace(0,1,97),32,eye,B,'uniform')for q in Q]);models=[('ref',ref)]
    for m,n in [(4,32),(6,24),(8,16)]:
     # Strong comparison all share adaptive knots including spline breakpoints.
     S=[adapt(q,n,eye,B)for q in Q]
     for method in ['uniform','ortho','support']:
      M=[mesh(q,s,m,eye,B,method)for q,s in zip(Q,S)]
      P=join(M);models.append((method+str(m),P));print(json.dumps(dict(kind='counts',k=k,view=ci,frame=fr,m=m,method=method,eligible=sum(x[3]for x in M),tris=len(P[2]),verts=len(P[0]))),flush=True)
      if fr==2 and ci==0:
       for j,(q,s,a) in enumerate(zip(Q,S,M)):
        print(json.dumps(dict(kind='cert',k=k,view=ci,frame=fr,m=m,method=method,lock=j,**cert(q,s,a[-1],eye,B))),flush=True)
     # fixed authored parametric tessellation and native attribute-aware meshes
     M=join([mesh(q,np.linspace(0,1,n+1),m,eye,B,'uniform')for q in Q]);models.append(('regular'+str(m),M))
     if m in [4,6]:
      M=native(ref,len(M[2]),f'{k}.{ci}.{fr}.{m}');models.append(('native'+str(m),M))
    # Ribbon at same triangles as 4-sided tube as upper workload comparator; exact two extrema.
    M=join([mesh(q,adapt(q,128,eye,B),2,eye,B,'ribbon')for q in Q]);models.append(('ribbon',M))
    with open(f'{k}.{ci}.{fr}.txt','w')as f:
     f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
     for label,(P,N,F) in models:f.write(f'{label} {len(P)} {len(F)}\n');np.savetxt(f,np.concatenate([P,N],1),fmt='%.10g');np.savetxt(f,F,fmt='%d')
if __name__=='__main__':main()

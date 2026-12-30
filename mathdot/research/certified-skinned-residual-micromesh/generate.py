import numpy as np,json,math,struct
N=64;B=8
u=np.arange(N+1)/N;v=u.copy();U,V=np.meshgrid(u,v,indexing='ij')
pivot=np.array([0.,0.,.30]);L=.6
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-30)
def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def directions(P):
 p=P[:-1];du=np.roll(p,-1,axis=0)-np.roll(p,1,axis=0);dv=np.gradient(p,axis=1)
 n=unit(np.cross(du,dv));t=unit(du-n*np.sum(n*du,axis=-1,keepdims=True))
 n=np.concatenate([n,n[:1]],axis=0);t=np.concatenate([t,t[:1]],axis=0)
 n=np.vstack([n.reshape(-1,3),[0,0,-1],[0,0,1]])
 t=np.vstack([t.reshape(-1,3),[1,0,0],[1,0,0]])
 return n,t
def generate(kind,seed):
 th=2*np.pi*U;z=L*V
 # tapered articulated arm/sleeve, raised muscle shape, actual high-frequency skin folds.
 r=.055*(.28+.72*np.sin(np.pi*V)**.65)*(1+.18*np.exp(-((V-.32)/.18)**2)-.13*np.exp(-((V-.68)/.18)**2))
 if kind=='wrinkle':r*=1+.09*np.cos(9*th+18*V+.2*seed)*np.exp(-((V-.5)/.19)**2)+.025*np.sin(6*th+8*V)
 if kind=='sculpt':r*=1+.12*np.exp(-((U-.25-.04*seed)/.08)**2-((V-.32)/.19)**2)-.085*np.exp(-((U-.62)/.11)**2-((V-.49)/.12)**2)+.035*np.sin(11*th+5*V)
 if kind=='rough':r*=1+.025*np.sin(21*th+29*V+seed)*np.sin(13*th-27*V)
 x=r*np.cos(th)*1.05;y=r*np.sin(th)*.9
 x+=.008*np.sin(np.pi*V)*np.cos(2*np.pi*V);y+=.004*np.sin(np.pi*V)**2
 P=np.stack([x,y,z],-1)
 # Source morph alpha1: muscle flex bulge and tiny nonseparable local corrective wrinkle.
 mr=.008*np.exp(-((V-.31)/.15)**2)*(.7+.3*np.cos(th-.4))-.003*np.exp(-((V-.52)/.08)**2)*np.cos(th)
 if kind=='wrinkle':mr+=.003*np.sin(7*th+19*V+.3*seed)*np.exp(-((V-.5)/.14)**2)
 if kind=='sculpt':mr+=.002*np.sin(5*th+9*V)*np.exp(-((V-.38)/.18)**2)
 D=np.stack([mr*np.cos(th),mr*np.sin(th),.002*np.sin(th)*np.exp(-((V-.46)/.14)**2)],-1)
 # Skin weight field: smooth two-bone normalized support, nonseparable by angle.
 shift=.018*np.cos(th+.35*seed)*np.exp(-((V-.50)/.22)**2)
 if kind=='sculpt':shift+=.009*np.sin(3*th)*np.exp(-((V-.52)/.16)**2)
 w=smooth((z-.20+shift)/.20)
 P[-1]=P[0];D[-1]=D[0];w[-1]=w[0]
 P=P.astype(np.float32).astype(float);M=(P+D).astype(np.float32).astype(float)
 n,t=directions(P);n1,t1=directions(M)
 # cap centers with exact same boundary skin weight and source morph centers.
 p0=np.mean(P[:-1,0],axis=0);p1=np.mean(P[:-1,-1],axis=0)
 m0=np.mean(M[:-1,0],axis=0);m1=np.mean(M[:-1,-1],axis=0)
 p=np.vstack([P.reshape(-1,3),p0,p1]).astype(np.float32).astype(float)
 m=np.vstack([M.reshape(-1,3),m0,m1]).astype(np.float32).astype(float)
 weight=np.r_[w.ravel(),0,1].astype(np.float32).astype(float)
 uv=np.vstack([np.stack([U,V],-1).reshape(-1,2),[.5,0],[.5,1]])
 return dict(P=p,D=m-p,N=n,T=t,N1=n1,T1=t1,W=weight,UV=uv)
def triangles(kx=None,ky=None):
 if kx is None:kx=np.arange(N+1);ky=np.arange(N+1)
 # Indices refer to original source vertex IDs; side winding Godot clockwise outward.
 tr=[]
 for i in range(len(kx)-1):
  for j in range(len(ky)-1):
   a=kx[i]*(N+1)+ky[j];b=kx[i+1]*(N+1)+ky[j];c=kx[i]*(N+1)+ky[j+1];d=kx[i+1]*(N+1)+ky[j+1]
   tr.extend([(a,d,b),(a,c,d)])
 p0=(N+1)**2;p1=p0+1
 for i in range(len(kx)-1):
  a=kx[i]*(N+1);b=kx[i+1]*(N+1)
  tr.extend([(p0,a,b),(p1,b+N,a+N)])
 return np.array(tr)
F=triangles()
def rotation(bend,twist):
 b=np.radians(bend);t=np.radians(twist)
 A=np.array([[np.cos(b),0,np.sin(b)],[0,1,0],[-np.sin(b),0,np.cos(b)]])
 Z=np.array([[np.cos(t),-np.sin(t),0],[np.sin(t),np.cos(t),0],[0,0,1]])
 return A@Z
# Authored allowed bend 0..110deg, twist ±60deg, morph alpha0..1.
# Test poses include extremes and interior, not a continuous normal guarantee.
POSES=[(0,0,0),(45,0,0),(90,0,1),(110,0,1),(0,60,0),(0,-60,1),(75,45,.5),(110,60,1),(110,-60,.5),(25,-30,.3)]
def skin(data,pose):
 bend,twist,a=pose;A=rotation(bend,twist);q=data['P']+a*data['D'];w=data['W'][:,None]
 p=q+( (q-pivot)@A.T+pivot-q)*w
 n=unit((1-a)*data['N']+a*data['N1']);t=unit((1-a)*data['T']+a*data['T1'])
 n=unit((1-w)*n+w*(n@A.T));t=(1-w)*t+w*(t@A.T);t=unit(t-n*np.sum(n*t,axis=1,keepdims=True))
 return p,n,t
def facen(P,tri=F):
 q=np.cross(P[tri[:,2]]-P[tri[:,0]],P[tri[:,1]]-P[tri[:,0]])
 return unit(q),np.linalg.norm(q,axis=1)
def angles(a,b):return np.degrees(np.arctan2(np.linalg.norm(np.cross(a,b),axis=-1),np.sum(a*b,axis=-1)))
def quant(x,bits):
 x=np.array(x);lo=x.min(axis=0).astype(np.float32);sc=(x.max(axis=0)-lo).astype(np.float32);sc=np.where(sc==0,1.,sc).astype(np.float32)
 q=np.clip(np.rint((x-lo)/sc*((1<<bits)-1)),0,(1<<bits)-1).astype(np.int64)
 d=(lo+q.astype(np.float32)/np.float32((1<<bits)-1)*sc).astype(float)
 return q,d,lo,sc
def octencode(n):
 a=n/np.maximum(np.sum(np.abs(n),axis=1,keepdims=True),1e-30);xy=a[:,:2].copy();m=a[:,2]<0
 xy[m]=(1-np.abs(xy[m,::-1]))*np.where(xy[m]>=0,1,-1)
 q=np.rint(np.clip((xy*.5+.5)*65535,0,65535)).astype(np.int64)
 uv=q.astype(np.float32)/np.float32(65535)*2-1;z=1-np.abs(uv).sum(1);t=np.clip(-z,0,1);uv=uv-np.where(uv>=0,1,-1)*t[:,None]
 return q,unit(np.column_stack([uv,z]))
if __name__=='__main__':
 for kind in ['smooth','wrinkle','sculpt','rough']:
  for seed in range(2):
   d=generate(kind,seed)
   out={k:v.tolist() for k,v in d.items()};out.update(kind=kind,seed=seed,indices=F.ravel().tolist())
   print(json.dumps(out))

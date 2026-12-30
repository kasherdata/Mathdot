import numpy as np
def write(path,p,n,uv,t):
 with open(path,'wb') as f:
  np.array([len(p),len(t)],np.int32).tofile(f);p.astype(np.float32).tofile(f);n.astype(np.float32).tofile(f);uv.astype(np.float32).tofile(f);t.astype(np.int32).tofile(f)
def read(path):
 b=open(path,'rb').read();nv,nt=np.frombuffer(b,np.int32,2);o=8
 p=np.frombuffer(b,np.float32,nv*3,o).reshape(-1,3);o+=nv*12;n=np.frombuffer(b,np.float32,nv*3,o).reshape(-1,3);o+=nv*12
 uv=np.frombuffer(b,np.float32,nv*2,o).reshape(-1,2);o+=nv*8;return p,n,uv,np.frombuffer(b,np.int32,nt*3,o).reshape(-1,3)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def grid(n): x=np.arange(n+1)/n;return np.meshgrid(x,x,indexing='ij')
def flute(X,k=5): return .025*np.exp(-((np.mod(k*X,1)-.5)/.17)**2)
def heights():
 X,Y=grid(64);out={'fluted_panel':(64,flute(X)+.002*Y)}
 X,Y=grid(128)
 # round grooves that stop before the ends, as on a real pilaster
 u=(np.mod(6*X,1)-.5)/6; dy=np.maximum(np.abs(Y-.5)-.36,0); r=np.hypot(u,dy); R=.066
 out['flutes_with_round_ends']=(128,-.045*np.sqrt(np.maximum(1-(r/R)**2,0)))
 saw=lambda y,k:np.mod(k*y,1)
 out['roof_straight_rows']=(128,.035*np.abs(np.cos(np.pi*8*X))+.02*(1-saw(Y*.9999,4)))
 c=np.floor(Y*.9999*5); v=saw(Y*.9999,5); a=np.mod(6*X+.5*np.mod(c,2),1)-.5; w=.46-.12*v
 out['roof_staggered_tiles']=(128,.05*np.sqrt(np.maximum(1-(a/w)**2,0))+.02*(1-v))
 c=np.floor(Y*.9999*8); bx=np.mod(4*X+.5*np.mod(c,2),1); by=np.mod(8*Y*.9999,1)
 d=np.minimum(np.minimum(bx,1-bx)/4,np.minimum(by,1-by)/8)
 out['bricks']=(128,.015*ss(.004,.016,d))
 x=X-.5;y=Y-.5;r=np.hypot(x,y);t=np.arctan2(y,x)
 petal=lambda k,ph,r0,s:np.maximum(1-((r-r0*(.75+.25*np.cos(k*t+ph)))/s)**2,0)
 out['carved_rosette']=(128,.03*np.sqrt(petal(8,0,.34,.06))+.03*np.sqrt(petal(8,np.pi,.2,.05))+.04*np.sqrt(np.maximum(1-(r/.08)**2,0)))
 out['stairs']=(128,.6*np.floor(X*.9999*8)/8)
 return out
def hf_mesh(h,n,kx=None,ky=None,Z=None):
 # normals always from the dense original
 gx,gy=np.gradient(h,1/n);nn=np.stack([-gx,-gy,np.ones_like(h)],-1);nn/=np.linalg.norm(nn,axis=-1,keepdims=True)
 kx=np.arange(n+1) if kx is None else kx;ky=np.arange(n+1) if ky is None else ky
 Z=h[np.ix_(kx,ky)] if Z is None else Z
 A,B=np.meshgrid(kx/n,ky/n,indexing='ij');p=np.stack([A,B,Z],-1).reshape(-1,3)
 return p,nn[np.ix_(kx,ky)].reshape(-1,3),np.stack([A,B],-1).reshape(-1,2),tri(len(kx),len(ky))
def tri(nx,ny):
 i,j=np.meshgrid(np.arange(nx-1),np.arange(ny-1),indexing='ij');a=(i*ny+j).ravel();b=a+ny;c=a+1;d=b+1
 return np.stack([np.stack([a,b,d],1),np.stack([a,d,c],1)],1).reshape(-1,3)
def column(stopped,nu=192,nv=96):
 u=np.arange(nu+1)/nu;v=np.arange(nv+1)/nv;U,V=np.meshgrid(u,v,indexing='ij')
 g=.018*np.sqrt(np.maximum(1-((np.mod(16*U,1)-.5)/.42)**2,0))
 if stopped: g=g*np.sqrt(np.clip(1-(np.maximum(np.abs(V-.5)-.40,0)/.05)**2,0,1))
 R=.16*(1-.16*V**2)
 r=(1-g/.16)*R; a=2*np.pi*U
 return np.stack([r*np.cos(a),r*np.sin(a),V*1.2],-1)
def chart_mesh(P,ku=None,kv=None):
 nu,nv=P.shape[0]-1,P.shape[1]-1
 du=(np.roll(P[:-1],-1,0)-np.roll(P[:-1],1,0));du=np.concatenate([du,du[:1]],0);dv=np.gradient(P,axis=1)
 n=np.cross(du,dv);n/=np.linalg.norm(n,axis=-1,keepdims=True)
 ku=np.arange(nu+1) if ku is None else ku;kv=np.arange(nv+1) if kv is None else kv
 U,V=np.meshgrid(ku/nu,kv/nv,indexing='ij');s=np.ix_(ku,kv)
 return P[s].reshape(-1,3),n[s].reshape(-1,3),np.stack([U,V],-1).reshape(-1,2),tri(len(ku),len(kv))
def jali(k=4,na=48,nr=4,th=.05):
 ps=[];ns=[];uvs=[];ts=[];o=0
 def add(P,n):
  nonlocal o
  a,b=P.shape[:2];ps.append(P.reshape(-1,3));ns.append(np.broadcast_to(n,P.shape).reshape(-1,3));uvs.append(P[...,:2].reshape(-1,2));t=tri(a,b)
  q=P.reshape(-1,3);f=np.cross(q[t[:,1]]-q[t[:,0]],q[t[:,2]]-q[t[:,0]]).sum(0) if n.ndim==1 else None
  flip=(f@n<0) if n.ndim==1 else (np.einsum('ij,ij->i',np.cross(q[t[:,1]]-q[t[:,0]],q[t[:,2]]-q[t[:,0]]),ns[-1][t[:,0]]).sum()<0)
  ts.append((t[:,::-1] if flip else t)+o);o+=len(q)
 a=np.arange(na+1)/na*2*np.pi;c=np.stack([np.cos(a),np.sin(a)],-1);sq=c/np.abs(c).max(-1,keepdims=True)*.5
 star=(.36+.06*np.cos(8*a))[:,None]*c
 for i in range(k):
  for j in range(k):
   m=np.array([i+.5,j+.5]);s=np.arange(nr+1)/nr
   q=(star[:,None]*(1-s[None,:,None])+sq[:,None]*s[None,:,None]+m)/k
   for z,nz in((th/2,1),(-th/2,-1)): add(np.concatenate([q,np.full(q.shape[:2]+(1,),z)],-1),np.array([0,0,nz],float))
   e=(star+m)/k;tan=np.roll(star[:-1],-1,0)-np.roll(star[:-1],1,0);tan=np.concatenate([tan,tan[:1]]);nn=np.stack([-tan[:,1],tan[:,0]],-1);nn/=np.linalg.norm(nn,axis=-1,keepdims=True)
   W=np.stack([np.concatenate([e,np.full((na+1,1),z)],-1) for z in np.linspace(-th/2,th/2,nr+1)],1)
   add(W,np.repeat(np.concatenate([nn,np.zeros((na+1,1))],-1)[:,None],nr+1,1))
 return np.concatenate(ps),np.concatenate(ns),np.concatenate(uvs),np.concatenate(ts)

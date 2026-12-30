import numpy as np,math,struct,json
from collections import defaultdict
from scipy.spatial import cKDTree
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-30)
def field(kind,x,y,z):
 if kind=='carved':
  # closed eroded almond-shaped carved ornament with through-hole and mixed nonseparable detail.
  f=(np.sqrt((x/.43)**2+(y/.36)**2+(z/.53)**2)-1)*.36
  f+=.022*np.sin(19*x+8*z)*np.cos(16*y-7*z)+.013*np.cos(29*z+11*x)*np.sin(11*y)
  hole=np.sqrt((x-.02)**2+(z-.03)**2)-.12
  f=np.maximum(f,-hole)
 elif kind=='torus':
  r=np.sqrt(x*x+y*y);th=np.arctan2(y,x)
  f=np.sqrt((r-.31-.025*np.cos(7*th))**2+(z-.055*np.sin(3*th))**2)-.14
  f+=.012*np.sin(24*th+19*z)*np.cos(16*z)
 elif kind=='lobes':
  def ell(a,b,c,dx,dy,dz):return (np.sqrt(((x-dx)/a)**2+((y-dy)/b)**2+((z-dz)/c)**2)-1)*min(a,b,c)
  a=ell(.35,.29,.35,-.15,0,-.1);b=ell(.3,.25,.4,.18,.04,.12);c=ell(.23,.35,.26,.04,-.15,.22)
  # polynomial smooth union
  def sm(a,b,k):h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
  f=sm(sm(a,b,.12),c,.1)+.014*np.sin(21*x+8*y)*np.sin(18*z-4*y)
  f=np.maximum(f,-(np.sqrt((y+.03)**2+(z-.08)**2)-.085))
 else:raise ValueError
 return f
def extract(kind,N=34):
 lo=-.68;hi=.68;q=np.linspace(lo,hi,N+1);X,Y,Z=np.meshgrid(q,q,q,indexing='ij')
 pos=np.stack([X,Y,Z],-1).reshape(-1,3);val=field(kind,X,Y,Z).ravel()+1.7e-8
 assert np.all(field(kind,X[[0,-1]],Y[[0,-1]],Z[[0,-1]])>0)
 g=np.arange((N+1)**3).reshape(N+1,N+1,N+1)
 # consistent six-tet decomposition around 000->111.
 v=np.stack([g[:-1,:-1,:-1],g[1:,:-1,:-1],g[:-1,1:,:-1],g[1:,1:,:-1],g[:-1,:-1,1:],g[1:,:-1,1:],g[:-1,1:,1:],g[1:,1:,1:]],-1).reshape(-1,8)
 vv=val[v];mask=(vv.min(1)<0)&(vv.max(1)>0);cubes=v[mask]
 tets=[[0,1,3,7],[0,3,2,7],[0,2,6,7],[0,6,4,7],[0,4,5,7],[0,5,1,7]]
 P=[];F=[];edge={}
 def pt(a,b):
  key=(min(a,b),max(a,b))
  if key not in edge:
   w=val[a]/(val[a]-val[b]);p=pos[a]*(1-w)+pos[b]*w
   edge[key]=len(P);P.append(p)
  return edge[key]
 for cube in cubes:
  for tet in tets:
   a=cube[tet];ins=[int(i)for i in a if val[i]<0];outs=[int(i)for i in a if val[i]>0]
   if len(ins)==0 or len(outs)==0:continue
   outv=pos[outs].mean(0)-pos[ins].mean(0)
   if len(ins)==1:tri=[[pt(ins[0],j)for j in outs]]
   elif len(outs)==1:tri=[[pt(i,outs[0])for i in ins]]
   else:
    i,j=ins;k,l=outs;aa,bb,cc,dd=pt(i,k),pt(i,l),pt(j,k),pt(j,l)
    tri=[[aa,bb,dd],[aa,dd,cc]]
   for t in tri:
    p0,p1,p2=[P[i]for i in t]
    if np.dot(np.cross(p2-p0,p1-p0),outv)<0:t=t[::-1]
    F.append(t)
 P=np.asarray(P,np.float32).astype(float);F=np.asarray(F,int)
 # exact closed manifold edge multiplicity and valid outward winding; extremely tiny facets kept, geometry proof may refuse.
 E=defaultdict(list)
 for i,t in enumerate(F):
  for a,b in zip(t,np.roll(t,-1)):E[tuple(sorted([int(a),int(b)]))].append((int(a),int(b)))
 assert all(len(x)==2 and x[0]==x[1][::-1] for x in E.values())
 X=P[F];cross=np.cross(X[:,2]-X[:,0],X[:,1]-X[:,0])
 assert np.all(np.linalg.norm(cross,axis=1)>1e-15)
 n=np.zeros_like(P)
 for i in range(3):np.add.at(n,F[:,i],cross)
 return P,unit(n),F
if __name__=='__main__':
 for kind in ['carved','torus','lobes']:
  P,n,F=extract(kind,34)
  np.savez(kind+'.npz',P=P,N=n,F=F)
  open(kind+'.src','wb').write(struct.pack('<II',len(P),F.size)+P.astype('<f4').tobytes()+n.astype('<f4').tobytes()+F.astype('<u4').tobytes())
  print(kind,len(P),len(F))


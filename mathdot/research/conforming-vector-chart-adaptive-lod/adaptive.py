import numpy as np,json,sys,os,heapq
from scipy.spatial import Delaunay
from study import *
from render import native,camera,transform
from collections import defaultdict,Counter
N=128;M=129
uv=np.indices((M,M)).reshape(2,-1).T
def cross2(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def orient(f):
 v=uv[f];bad=cross2(v[:,1]-v[:,0],v[:,2]-v[:,0])<0
 f=f.copy();f[bad]=f[bad][:,[0,2,1]];return f
def norm(P,F):
 x=P[F];A=np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]);n=np.zeros_like(P)
 for j in range(3):np.add.at(n,F[:,j],A)
 return unit(n),unit(A)
def angles(a,b):return np.degrees(np.arccos(np.clip(np.sum(a*b,axis=-1),-1,1)))
def chart_check(F):
 a=uv[F];det=cross2(a[:,1]-a[:,0],a[:,2]-a[:,0]);edges=Counter();signed=Counter()
 for t in F:
  for i,j in zip(t,np.roll(t,-1)):
   e=tuple(sorted([int(i),int(j)]));edges[e]+=1;signed[e]+=1 if i<j else -1
 fail=0;bound=0
 for (i,j),n in edges.items():
  if n==2:fail+=signed[i,j]!=0
  elif n==1:
   a,b=uv[i],uv[j]
   fail+=not any(a[k]==b[k] and a[k] in [0,N] for k in [0,1]);bound+=int(np.abs(a-b).sum())
  else:fail+=1
 return dict(chart_valid=bool(np.all(det>0)and det.sum()==2*N*N and fail==0 and bound==4*N),nonpositive=int((det<=0).sum()),doubled_area=int(det.sum()),edges_bad=int(fail),boundary_length=bound)
class Tiles:
 def __init__(self,P,F):
  self.P=P.reshape(M,M,3);self.norm=norm(P,F)[1].reshape(N,N,2,3);self.cache={}
 def score(self,t):
  if t in self.cache:return self.cache[t]
  i,j,a,b=t;U,V=np.meshgrid(np.arange(i,a+1),np.arange(j,b+1),indexing='ij')
  x=(U-i)/(a-i);y=(V-j)/(b-j)
  p=self.P[i,j];q=self.P[a,j];r=self.P[a,b];s=self.P[i,b]
  low=p+x[...,None]*(q-p)+y[...,None]*(r-q)
  high=p+x[...,None]*(r-s)+y[...,None]*(s-p)
  v=np.where((x>=y)[...,None],low,high);err=np.linalg.norm(v-self.P[i:a+1,j:b+1],axis=-1)
  f0=unit(np.cross(q-p,r-p));f1=unit(np.cross(r-p,s-p))
  cx=(np.arange(i,a)[:,None]-i+2/3)/(a-i);cy=(np.arange(j,b)[None,:]-j+1/3)/(b-j)
  b0=cx>=cy;cx=(np.arange(i,a)[:,None]-i+1/3)/(a-i);cy=(np.arange(j,b)[None,:]-j+2/3)/(b-j)
  b1=cx>=cy;nn=self.norm[i:a,j:b]
  E0=angles(nn[:,:,0],np.where(b0[...,None],f0,f1));E1=angles(nn[:,:,1],np.where(b1[...,None],f0,f1))
  value=max(float(err.max())/.0005,float(max(E0.max(),E1.max()))/10);mean=float(np.mean(err**2)/.0005**2+np.mean(E0**2+E1**2)/200)
  self.cache[t]=(value,mean);return self.cache[t]
 def kids(self,t,kind):
  i,j,a,b=t;h=(a+i)//2;v=(b+j)//2
  if a-i==1 and b-j==1:return []
  if kind=='quad' and a-i>1 and b-j>1:return [(i,j,h,v),(i,v,h,b),(h,j,a,v),(h,v,a,b)]
  candidates=[]
  if a-i>1:candidates.append([(i,j,h,b),(h,j,a,b)])
  if b-j>1:candidates.append([(i,j,a,v),(i,v,a,b)])
  if kind=='isotropic':return candidates[0]if a-i>=b-j and a-i>1 else candidates[-1]
  return min(candidates,key=lambda z:(max(self.score(t)[0]for t in z),sum(self.score(t)[1]for t in z)))
 def build(self,kind,limits):
  start=(0,0,N,N);H=[(-self.score(start)[0],start)];leaf={start};out={}
  for target in limits:
   while H and len(leaf)<target:
    _,t=heapq.heappop(H);K=self.kids(t,kind)
    if not K:continue
    leaf.remove(t);leaf.update(K)
    for x in K:heapq.heappush(H,(-self.score(x)[0],x))
   out[target]=triangulate_tiles(leaf)
  return out
def triangulate_tiles(leaf):
 # Every rectangle contributes all four corner coordinates. Shared boundary lines use
 # the single canonical union of these coordinates; no hanging vertex is ignored.
 linesx=defaultdict(set);linesy=defaultdict(set)
 for i,j,a,b in leaf:
  for x,y in [(i,j),(a,j),(a,b),(i,b)]:linesx[x].add(y);linesy[y].add(x)
 F=[]
 for i,j,a,b in sorted(leaf):
  pts={(i,k)for k in linesx[i]if j<=k<=b}|{(a,k)for k in linesx[a]if j<=k<=b}|{(k,j)for k in linesy[j]if i<=k<=a}|{(k,b)for k in linesy[b]if i<=k<=a}
  if a-i>1 and b-j>1:pts.add(((i+a)//2,(j+b)//2))
  pts=np.asarray(sorted(pts),int);idx=pts[:,0]*M+pts[:,1]
  if len(pts)==4:
   q=[i*M+j,a*M+j,a*M+b,i*M+b];F.extend([[q[0],q[1],q[2]],[q[0],q[2],q[3]]])
  else:
   D=Delaunay(pts);assert len(np.unique(D.simplices))==len(pts)
   F.extend(idx[D.simplices])
 F=orient(np.asarray(F,int));assert chart_check(F)['chart_valid'];return F
def uniform(target,P):
 # strongest uniform anisotropic grid: choose directional counts nearest equal budget
 # in a small aspect sweep, evaluate source vertex interpolation error.
 opts=[]
 for nx in range(2,N+1):
  ny=min(N,max(2,int(target/(2*nx))))
  if 2*nx*ny>target:continue
  if 2*nx*ny>=.95*target:opts.append((nx,ny))
 # rank by max directional curvature weighted count, then actual interpolation of best few
 X=P.reshape(M,M,3);du=float(np.max(np.linalg.norm(np.diff(X,n=2,axis=0),axis=-1)));dv=float(np.max(np.linalg.norm(np.diff(X,n=2,axis=1),axis=-1)))
 nx,ny=min(opts,key=lambda z:du/(z[0]**2)+dv/(z[1]**2))
 xs=np.rint(np.linspace(0,N,nx+1)).astype(int);ys=np.rint(np.linspace(0,N,ny+1)).astype(int)
 F=[]
 for i,a in zip(xs,xs[1:]):
  for j,b in zip(ys,ys[1:]):
   q=[i*M+j,a*M+j,a*M+b,i*M+b];F.extend([[q[0],q[1],q[2]],[q[0],q[2],q[3]]])
 return np.asarray(F)
def delaunay(P,F,targets,metric=None):
 ns,_=norm(P,F);k=np.array(metric if metric is not None else [1.,1.]);coords=uv*k
 chosen={0,N,N*M,N*M+N};out={}
 for target in targets:
  while True:
   ids=np.array(sorted(chosen));tr=Delaunay(coords[ids]);fac=orient(ids[tr.simplices])
   if len(fac)>=target-3:break
   s=tr.find_simplex(coords);assert s.min()>=0
   delta=coords-tr.transform[s,2];bc=np.einsum('nij,nj->ni',tr.transform[s,:2],delta);bc=np.c_[bc,1-bc.sum(1)]
   orig=ids[tr.simplices[s]];pred=np.einsum('ni,nij->nj',bc,P[orig])
   err=np.linalg.norm(pred-P,axis=1);t=P[orig];n=unit(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]));flip=np.sum(n*ns,axis=1)<0;n[flip]*=-1
   a=angles(n,ns);score=err/.0005+a/10;score[ids]=-1
   # Insert one best location per current triangle; add up to 64 before retriangulating.
   order=np.argsort(score)[::-1];new=[];used=set()
   for x in order:
    if score[x]<0:break
    if s[x] in used:continue
    used.add(s[x]);new.append(int(x))
    if len(new)>=min(64,max(1,(target-len(fac))//2)):break
   if not new:break
   chosen.update(new)
  out[target]=fac
 return out
def compact(P,F,n=None):
 ids,inv=np.unique(F,return_inverse=True);T=inv.reshape(F.shape)
 p=P[ids];nn=norm(p,T)[0] if n is None else n[ids]
 return p,nn,T
def native_mode(P,nn,F,target,lock,tag):
 import subprocess
 with open(tag+'.bin','wb')as f:np.asarray([len(P),F.size],np.uint32).tofile(f);P.astype(np.float32).tofile(f);nn.astype(np.float32).tofile(f);F.astype(np.uint32).tofile(f)
 subprocess.run(['./native',tag+'.bin',tag+'.out',str(target),'lock'if lock else 'free'],check=True)
 with open(tag+'.out','rb')as f:n,m=np.fromfile(f,np.uint32,2);p=np.fromfile(f,np.float32,3*n).reshape(-1,3);nn=np.fromfile(f,np.float32,3*n).reshape(-1,3);ff=np.fromfile(f,np.uint32,m).reshape(-1,3)
 return p,nn,ff
def run(k,od):
 u,v,B,D,P,F,ob=source(k);P=P.reshape(-1,3);nn,_=norm(P,F);T=Tiles(P,F);limits=[128,256,512,1024,2048]
 adaptive=T.build('anisotropic',limits);quad=T.build('quad',limits)
 targets=[len(adaptive[i])for i in limits];print(json.dumps(dict(kind=k,targets=targets)),flush=True)
 de=delaunay(P,F,targets)
 # Actual original positions, normals, topology. All alternatives same original mesh and views.
 for l,target in zip(limits,targets):
  models={'ref':(P,nn,F)}
  def add(name,ff):
   chk=chart_check(ff);assert chk['chart_valid'];models[name]=compact(P,ff,nn)
   print(json.dumps(dict(kind=k,budget=target,method=name,triangles=len(ff),**chk)),flush=True)
   np.savez(f'{od}/{k}.{target}.{name}.chart.npz',F=ff)
  add('adaptive',adaptive[l]);add('quad',quad[l]);add('uniform',uniform(target,P));add('delaunay',de[target])
  # q adaptive quad may differ materially in count; separate equal triangle native/uniform/Delaunay controls.
  for lock in [False,True]:
   name='native_lock'if lock else 'native_free';m=native_mode(P,nn,F,target,lock,f'{od}/{k}.{target}.{name}')
   models[name]=m
   from scipy.spatial import cKDTree
   dist,ids=cKDTree(P).query(m[0]);assert max(dist)<1e-6
   ff=ids[m[2]];chk=chart_check(ff)
   print(json.dumps(dict(kind=k,budget=target,method=name,triangles=len(ff),**chk)),flush=True)
   np.savez(f'{od}/{k}.{target}.{name}.chart.npz',F=ff)
  for lab,A in models.items():np.savez(f'{od}/{k}.{target}.{lab}.mesh.npz',P=A[0],N=A[1],F=A[2])
  # Four view families and three moving poses. Native and candidate use true selected author normals as strong matching baseline.
  for ci in range(4):
   for fr,t in enumerate(np.linspace(0,1,3)):
    eye,Z=camera(t,ci)
    with open(f'{od}/{k}.{target}.{ci}.{fr}.txt','w')as f:
     f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,Z.ravel()))+'\n')
     for lab,A in models.items():
      p,n,T0=transform(A,t);f.write(f'{lab} {len(p)} {len(T0)}\n');np.savetxt(f,np.c_[p,n],fmt='%.10g');np.savetxt(f,T0[:,[0,2,1]],fmt='%d')
if __name__=='__main__':
 od=sys.argv[1];os.makedirs(od,exist_ok=True)
 for k in ('ornate','ornate_chip','constant'):run(k,od)

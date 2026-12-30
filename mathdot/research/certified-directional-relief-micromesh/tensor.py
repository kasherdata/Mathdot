from probe import *
def dp_dir(h):
 n=h.shape[0];C=np.zeros((n,n))
 for a in range(n-1):
  for b in range(a+1,n):
   k=np.arange(b-a+1)[:,None]/(b-a)
   C[a,b]=np.max(np.abs(h[a:b+1]-(h[a]*(1-k)+h[b]*k)))
 D=np.full((n,n),np.inf);prev=np.full((n,n),-1,int);D[0,0]=0
 for k in range(1,n):
  for b in range(k,n):
   a=np.arange(k-1,b);vs=np.maximum(D[k-1,a],C[a,b]);u=np.argmin(vs);D[k,b]=vs[u];prev[k,b]=a[u]
 ans={}
 for k in range(1,n):
  j=n-1;knots=[j]
  for l in range(k,0,-1):
   j=prev[l,j];knots.append(int(j))
  ans[k]=(np.array(knots[::-1]),D[k,n-1])
 return ans
def choose(h,budget,dir_mode):
 if dir_mode: dx=dp_dir(h);dy=dp_dir(h.T)
 else:
  g,q=profiles(h);dx=dp(g);dy=dp(q)
 pairs=[]
 for nx,(kx,e1) in dx.items():
  for ny,(ky,e2) in dy.items():
   if 2*nx*ny<=budget:pairs.append((e1+e2,2*nx*ny,kx,ky))
 return sorted(pairs,key=lambda a:(a[0],a[1]))
def cert(h,kx,ky,rg,nref):
 # Exact-arithmetic geometric proof, floating implementation measured tolerance: at candidate triangle and reference triangulation overlay vertices.
 maxerr=0.;maxangle=0.
 for ax,bx in zip(kx[:-1],kx[1:]):
  for ay,by in zip(ky[:-1],ky[1:]):
   dx=bx-ax;dy=by-ay;A=h[ax,ay];B=h[bx,ay];C=h[ax,by];D=h[bx,by]
   xx,yy=np.meshgrid(np.arange(ax,bx+1),np.arange(ay,by+1),indexing='ij');u=(xx-ax)/dx;v=(yy-ay)/dy
   pred=np.where(u>=v,A+(B-A)*u+(D-B)*v,A+(D-C)*u+(C-A)*v)
   maxerr=max(maxerr,float(np.max(np.abs(h[ax:bx+1,ay:by+1]-pred))))
   ts=list(np.arange(1,dx)/dx)+list(np.arange(1,dy)/dy)
   # candidate segment intersects source diagonal x-y = integer, but if parallel no new crossings.
   if dx!=dy:
    a=ax-ay;b=bx-by
    ts.extend((np.arange(min(a,b)+1,max(a,b))-a)/(b-a))
   ts=np.array(ts)
   if len(ts):
    p=np.stack([(ax+dx*ts)/N,(ay+dy*ts)/N],1)
    maxerr=max(maxerr,float(np.max(np.abs(ref_eval(h,p)-(A+(D-A)*ts)))))
   # Fine source triangles whose interior overlaps each half. Signed test on integer vertex coords.
   xx=xx[:-1,:-1];yy=yy[:-1,:-1];s=(xx-ax)*dy-(yy-ay)*dx
   sA=s;sB=s+dy;sC=s-dx;sD=s+dy-dx
   pos=np.stack([np.maximum.reduce([sA,sB,sD])>0,np.maximum.reduce([sA,sD,sC])>0],2)
   neg=np.stack([np.minimum.reduce([sA,sB,sD])<0,np.minimum.reduce([sA,sD,sC])<0],2)
   nr=nref.reshape(N,N,2,3)[ax:bx,ay:by]
   cs=[normal(np.array([[(B-A)*N/dx,(D-B)*N/dy]]))[0],normal(np.array([[(D-C)*N/dx,(C-A)*N/dy]]))[0]]
   for mask,c in zip([pos,neg],cs):
    m=nr[mask]
    if len(m):
     angle=np.degrees(np.arctan2(np.linalg.norm(np.cross(m,c),axis=1),m@c))
     maxangle=max(maxangle,float(angle.max()))
 return maxerr,maxangle
def build(h,budget,hr,rg,nref,dir_mode):
 # Use best 4 directional DP upper-bound candidates, choose actual exact overlay max-height. Authoring cost explicit.
 pairs=choose(h,budget,dir_mode)[:4]
 best=min([(cert(h,kx,ky,rg,nref),t,kx,ky) for e,t,kx,ky in pairs],key=lambda a:(a[0][0],a[1]))
 (eb,nb),t,kx,ky=best
 pv=np.stack(np.meshgrid(kx/N,ky/N,indexing='ij'),-1).reshape(-1,2);nx=len(kx);ny=len(ky)
 tri=[]
 for i in range(nx-1):
  for j in range(ny-1):
   a=i*ny+j;b=(i+1)*ny+j;c=a+1;d=b+1
   tri.extend([(a,b,d),(a,d,c)])
 out=triang_metrics(h,np.array(tri),pv,hr,rg,nref)
 # Dense-grid witness must not exceed cert. Exact normal cert includes actual overlapping facets.
 assert out['maxh']<=eb+1e-10 and out['maxnormal']<=nb+1e-8,(out,eb,nb)
 out.update(exact_height_bound=eb,exact_normal_bound=nb,knots=[nx,ny]);return out
if __name__=='__main__':
 for case,seed,h in cases():
  hr=ref_eval(h,highp);rg=grad_src(h).reshape(-1,2);nref=normal(rg)
  for budget in [128,512]:
   add=addon(h,budget,hr,rg,nref)
   direct=build(h,budget,hr,rg,nref,False)
   directional=build(h,budget,hr,rg,nref,True)
   print(json.dumps(dict(case=case,seed=seed,budget=budget,add=add,direct=direct,directional=directional)),flush=True)


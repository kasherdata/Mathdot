from routes import *

def adj(shape):
 N,b,tri,m,area=shape
 # adjacency via shared exact vertices of triangles from hull; duplicated coplanar triangles same face
 ed={};out=[set() for _ in N]
 for k,t in enumerate(tri):
  for u,v in [(0,1),(1,2),(2,0)]:
   key=tuple(sorted((tuple(t[u]),tuple(t[v]))))
   if key in ed:
    j=ed[key];i=m[k]
    if i!=j:out[i].add(j);out[j].add(i)
   else:ed[key]=m[k]
 return [np.array(sorted(q),int) for q in out]

def trace32(N0,b0,neighbors,x,f,U,W,s,n,seq=None):
 # represented normalized plane coefficients (physical asset coordinates assumed small)
 N=N0.astype(np.float32);b=b0.astype(np.float32);scale=np.sqrt(np.sum(N*N,axis=1,dtype=np.float32));N=N/scale[:,None];b=b/scale
 def dot(x,y):return np.sum(x*y,dtype=np.float32)
 def unit(x):return x/np.sqrt(dot(x,x))
 p=x.astype(np.float32);U32=unit(U.astype(np.float32));W32=unit(W.astype(np.float32));s=np.float32(s);n=np.float32(n);ss=s/n
 d=unit(np.sqrt(np.maximum(np.float32(0),np.float32(1)-ss*ss))*U32+ss*W32)
 prev=f;path=[];L=np.float32(0);active=seq is not None;refuse=False
 for j in range(MAX):
  hit=None
  if active and j<len(seq):
   i=seq[j];h=b[i]-dot(N[i],p);v=dot(N[i],d)
   if v>1e-6 and h>=0 and i!=prev:
    tau=h/v;pt=p+tau*d;nb=neighbors[i]
    if tau>2e-5 and np.all(b[nb]-N[nb]@pt>2e-4):hit=(i,tau,pt)
  if hit is None:
   active=False;h=b-N@p;v=N@d;valid=(v>1e-6)&(h>=-2e-5);valid[prev]=False
   tt=np.divide(h,v,out=np.full(len(N),np.inf,dtype=np.float32),where=valid);i=int(np.argmin(tt));tau=tt[i]
   if not np.isfinite(tau) or tau<=2e-5:return tuple(path),False,float(L),None,True
   if np.partition(tt,1)[1]-tau<=2e-4:return tuple(path),False,float(L),None,True
   hit=(i,tau,p+tau*d)
  i,tau,p=hit;L+=tau;path.append(i)
  if np.max(N@p-b)>2e-4:return tuple(path),False,float(L),None,True
  cc=dot(N[i],d);k=np.float32(1)-n*n*(np.float32(1)-cc*cc)
  if abs(k)<=2e-4:return tuple(path),False,float(L),None,True
  if k>0:
   out=unit(n*(d-cc*N[i])+np.sqrt(k)*N[i]);return tuple(path),True,float(L),out.astype(float),False
  d=unit(d-np.float32(2)*cc*N[i]);prev=i
 return tuple(path),False,float(L),None,False
for family in ['ordinary','edge-stress']:
 counts=np.zeros(8,dtype=int);maxang=0;maxL=0;worstref=0
 for name,sh in SHAPES.items():
  N,b,tri,m,area=sh;neigh=adj(sh)
  for mn,mat in MATS.items():
   ns=mat(LAM)
   for i in range(50):
    if family=='ordinary':x,f,U,W,s=entry(sh)
    else:
     j=rng.choice(len(tri),p=area);f=m[j];w=rng.dirichlet(np.ones(3)*.06);x=w@tri[j];U=-N[f];v=rng.normal(size=3);W=norm(v-U*(v@U));s=np.sin(rng.uniform(0,np.deg2rad(89.8)))
    mid=trace32(N,b,neigh,x,f,U,W,s,ns[len(ns)//2]);seq=mid[0] if not mid[-1] else None
    for n in ns:
     r=trace32(N,b,neigh,x,f,U,W,s,n,seq);z=trace32(N,b,neigh,x,f,U,W,s,n);y=trace(N,b,x,f,U,W,s,n)
     counts[0]+=1
     if r[-1] or z[-1]:counts[1]+=1
     else:
      counts[2]+=1
      if r[:2]!=z[:2]:counts[3]+=1
      if r[3] is not None and z[3] is not None:maxang=max(maxang,np.linalg.norm(r[3]-z[3]))
      maxL=max(maxL,abs(r[2]-z[2]))
      if r[:2]!=y[:2]:counts[4]+=1
      elif r[1] and y[1]:worstref=max(worstref,np.rad2deg(2*np.arcsin(min(1,np.linalg.norm(r[3]-y[4])/2))))
     if r[-1]!=z[-1]:counts[5]+=1
 print(family,'counts total,refuse,accepted,route_diff_f32,route_diff_f64,refusal_diff',counts[:6],'max F32 samepath dir',maxang,'length',maxL,'max F64 dir deg',worstref)

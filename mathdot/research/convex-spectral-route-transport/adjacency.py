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
def reuse(N,b,neighbors,x,f,U,W,s,n,seq):
 d=d0(n,U,W,s);p=x.copy();prev=f;L=0.;path=[];active=True;edgework=0;scanwork=0;candidate=0;good=0;fail=0
 for j in range(MAX):
  hit=None
  if active and j<len(seq):
   i=seq[j];candidate+=1;den=N[i]@d;h=b[i]-N[i]@p
   if den>1e-10 and h>=0 and i!=prev:
    dt=h/den;pt=p+dt*d
    nb=neighbors[i];edgework+=len(nb)
    if dt>1e-10 and np.all(N[nb]@pt < b[nb]-1e-9):
     hit=(i,dt,pt);good+=1
   if hit is None:fail+=1
  if hit is None:
   active=False;scanwork+=len(N);h=b-N@p;v=N@d;valid=(v>1e-11)&(h>=-1e-10);valid[prev]=False
   tt=np.divide(h,v,out=np.full(len(N),np.inf),where=valid);i=int(np.argmin(tt));dt=tt[i]
   if not np.isfinite(dt) or dt<=1e-10:return tuple(path),False,L,None,None,edgework,scanwork,candidate,good,fail
   hit=(i,dt,p+dt*d)
  i,dt,p=hit;L+=dt;path.append(i);o=leave(d,N[i],n)
  if o:return tuple(path),True,L,p,o[0],edgework,scanwork,candidate,good,fail
  d=norm(d-2*(d@N[i])*N[i]);prev=i
 return tuple(path),False,L,p,None,edgework,scanwork,candidate,good,fail
all=[]
for name,sh in SHAPES.items():
 N,b,*_=sh;adjacent=adj(sh)
 print(name,'faces',len(N),'adjacent histogram',np.unique([len(q) for q in adjacent],return_counts=True))
 for mn,mat in MATS.items():
  ns=mat(LAM);basework=scanwork=edgework=attempt=ok=fail=bad=0;maxerr=0
  for i in range(120):
   x,f,U,W,s=entry(sh);base=[trace(N,b,x,f,U,W,s,n) for n in ns];basework+=len(N)*sum(len(r[0]) for r in base)
   mid=len(ns)//2;seq=base[mid][0];scanwork+=len(N)*len(seq)
   for j,n in enumerate(ns):
    if j==mid:continue
    r=reuse(N,b,adjacent,x,f,U,W,s,n,seq);z=base[j]
    edgework+=r[5];scanwork+=r[6];attempt+=r[7];ok+=r[8];fail+=r[9]
    if r[:2]!=z[:2] or abs(r[2]-z[2])>1e-8 or (r[4] is None)!=(z[4] is None):bad+=1
    if r[4] is not None and z[4] is not None:maxerr=max(maxerr,np.linalg.norm(r[4]-z[4]))
  print(name,mn,'scan ratio',scanwork/basework,'incl candidate+edge visits',(scanwork+edgework+attempt)/basework,'candidates',attempt,'accepted',ok,'fallback',fail,'bad',bad,'maxdir',maxerr)
  all.append([basework,scanwork,edgework,attempt,ok,fail,bad])
print('TOTAL',np.sum(all,axis=0))

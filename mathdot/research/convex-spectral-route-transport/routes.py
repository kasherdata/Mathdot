import numpy as np
from scipy.spatial import ConvexHull
from itertools import product
rng=np.random.default_rng(8261)
LAM=np.linspace(.4,.7,15)
def sell(l,B,C):
 l=np.asarray(l);x=l[...,None]**2
 return np.sqrt(1+(np.asarray(B)*x/(x-np.asarray(C))).sum(-1))
def bk7(l):return sell(l,[1.03961212,.231792344,1.01046945],[.00600069867,.0200179144,103.560653])
def sf11(l):return sell(l,[1.737596950,.313747346,1.898781010],[.013188707,.0623068142,155.23629])
def synthetic(l):return 2.32+.032/np.asarray(l)**2
MATS={'BK7':bk7,'SF11':sf11,'high-index synthetic':synthetic}
def shape(points):
 h=ConvexHull(points);eq=h.equations;N=eq[:,:3];b=-eq[:,3]
 ids=[];m=[]
 for j in range(len(eq)):
  i=next((i for i,k in enumerate(ids) if np.max(np.abs(eq[j]-eq[k]))<1e-10),None)
  if i is None:i=len(ids);ids.append(j)
  m.append(i)
 tri=points[h.simplices];area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
 return N[ids],b[ids],tri,np.array(m),area/area.sum()
def rings(n,rows):
 return np.array([[r*np.cos(2*np.pi*i/n+shift),r*np.sin(2*np.pi*i/n+shift),z] for r,z,shift in rows for i in range(n)])
SHAPES={
 'slab':shape(np.array(list(product([-1,1],[-.75,.75],[-.25,.25])))),
 'prism':shape(np.array([[x,y,z] for y in [-.8,.8] for x,z in [(-1,-.55),(1,-.55),(.08,.92)]])),
 'octa':shape(np.r_[np.eye(3),-np.eye(3)]),
 'cutgem':shape(rings(8,[(.53,.55,0),(1,0,np.pi/8),(.63,-.36,0),(.06,-.85,0)])),
 'faceted':shape(rings(12,[(.32,.75,np.pi/12),(.75,.45,0),(1,0,np.pi/12),(.68,-.40,0),(.10,-.90,np.pi/12)]))
}
def norm(x):return x/np.linalg.norm(x)
def entry(shape):
 N,b,tri,m,area=shape;j=rng.choice(len(tri),p=area);f=m[j];w=rng.dirichlet(np.ones(3));x=w@tri[j];U=-N[f]
 v=rng.normal(size=3);W=norm(v-U*(v@U));s=np.sin(rng.uniform(0,np.deg2rad(82)))
 return x,f,U,W,s
def d0(n,U,W,s):
 e=s/n
 return np.sqrt(max(0,1-e*e))*U+e*W
def fresnel(n1,n2,ci,ct):
 # physical dielectric power reflectance, unpolarized
 rs=(n1*ci-n2*ct)/(n1*ci+n2*ct)
 rp=(n2*ci-n1*ct)/(n2*ci+n1*ct)
 return .5*(rs*rs+rp*rp)
def leave(d,N,n):
 c=np.clip(d@N,0,1);k=1-n*n*(1-c*c)
 if k<=0:return None
 ct=np.sqrt(k);o=n*(d-c*N)+ct*N
 return norm(o),1-fresnel(n,1,c,ct)
MAX=12
def trace(N,b,x,f,U,W,s,n):
 d=d0(n,U,W,s);p=x.copy();prev=f;L=0;seq=[];strict=True
 entry_c=np.sqrt(1-s*s);entry_t=np.sqrt(1-(s/n)**2);Te=1-fresnel(1,n,entry_c,entry_t)
 for j in range(MAX):
  h=b-N@p;v=N@d;valid=(v>1e-11)&(h>=-1e-10);valid[prev]=False
  tau=np.divide(h,v,out=np.full(len(N),np.inf),where=valid)
  ii=int(np.argmin(tau));dt=tau[ii]
  if not np.isfinite(dt) or dt<=1e-10:return tuple(seq),False,L,None,None,0,False
  if np.partition(tau,1)[1]-dt<1e-8:strict=False
  p=p+dt*d;L+=dt;seq.append(ii)
  c=d@N[ii];k=1-n*n*(1-c*c)
  if abs(k)<1e-8:strict=False
  o=leave(d,N[ii],n)
  if o:return tuple(seq),True,L,p,o[0],Te*o[1],strict
  d=norm(d-2*c*N[ii]);prev=ii
 return tuple(seq),False,L,p,None,0,strict
def prepare(N,b,x,f,U,W,s,ns,r0,r1):
 # endpoint traces both must have identical route + status and be away from numerical ties
 if r0[0]!=r1[0] or r0[1]!=r1[1] or not (r0[-1] and r1[-1]):return None,'route'
 seq=r0[0];finished=r0[1]
 if not seq:return None,'route'
 if not finished and len(seq)!=MAX:return None,'incomplete'
 ds=np.array([d0(n,U,W,s) for n in ns]);q=np.eye(3);p=np.zeros(3);prevh=None;prevN=None
 ys=np.sort([s/np.sqrt(n*n-s*s) for n in ns])
 records=[]
 for j,k in enumerate(seq):
  normals=N@q.T;bs=b+normals@p;hh=bs-normals@x
  h=hh[k];v=normals[k];d=ds@v
  if h<=1e-9 or np.any(d<=1e-9):return None,'geometry'
  # verify each endpoint crossing lies strictly inside the chosen face polygon;
  # signs linear in direction (cross multiply positive denominator)
  cell=hh[None,:]*d[:,None]-h*(ds@normals.T);cell[:,k]=np.inf
  if np.any(cell<=1e-9):return None,'geometry'
  if prevh is not None:
   order=h*(ds@prevN)-prevh*d
   if np.any(order<=1e-9):return None,'geometry'
  # TIR criterion: concave quadratic in y; max check for transmitted last face
  A=v@W;B=v@U
  tir=not(finished and j==len(seq)-1)
  if s<1e-9:
   P=1-(B*B)-1/(ns*ns)
   if tir and np.min(P)<=1e-9:return None,'tir'
   if not tir and np.max(P)>=-1e-9:return None,'tir'
  else:
   # scale polynomial by s² to avoid 1/s²
   a=s*s*(1-A*A)-1;b1=-2*s*s*A*B;c=s*s*(1-B*B)
   P=lambda y:(a*y+b1)*y+c
   if tir and min(P(ys[0]),P(ys[1]))<=1e-10:return None,'tir'
   if not tir:
    y=np.clip(-b1/(2*a),ys[0],ys[1])
    if P(y)>=-1e-10:return None,'tir'
  records.append((q.copy(),p.copy(),h,v.copy(),k))
  prevh=h;prevN=v
  # reflect physical object into next unfolded cell
  S=np.eye(3)-2*np.outer(N[k],N[k]);p=p+q@(2*b[k]*N[k]);q=q@S
 return records,'ok'
def evaluate(records,finished,N,x,U,W,s,n):
 q,p,h,v,k=records[-1];d=d0(n,U,W,s);tau=h/(v@d)
 if not finished:return tau,q.T@(x+tau*d-p),None,0
 dd=q.T@d;pt=q.T@(x+tau*d-p);o=leave(dd,N[k],n)
 if o is None:return tau,pt,None,0
 Te=1-fresnel(1,n,np.sqrt(1-s*s),np.sqrt(1-(s/n)**2))
 return tau,pt,o[0],Te*o[1]
def test():
 overall=[]
 for name,sh in SHAPES.items():
  N,b,*_=sh
  for mn,mat in MATS.items():
   ns=mat(LAM);counts={};bad=0;pathbad=0;maxlen=0;maxpt=0;maxang=0;maxenergy=0;scans0=scans1=0;win=0;ad=0;truncated=0;endmatch=0;endunsafe=0;mono_path=0;mono_ang=[];mono_len=[]
   for i in range(160):
    x,f,U,W,s=entry(sh);rr=[trace(N,b,x,f,U,W,s,n) for n in ns]
    scans0+=len(N)*sum(len(r[0]) for r in rr)
    r0,r1=rr[0],rr[-1]
    same=r0[0]==r1[0] and r0[1]==r1[1]
    if same:
     endmatch+=1
     if any(r[0]!=r0[0] or r[1]!=r0[1] for r in rr):endunsafe+=1
    rec,why=prepare(N,b,x,f,U,W,s,np.array([ns[0],ns[-1]]),r0,r1)
    counts[why]=counts.get(why,0)+1
    if rec is None:scans1+=len(N)*sum(len(r[0]) for r in rr)
    else:
     ad+=1
     # two full endpoint traversals, shared one polytope-inequality scan per segment
     scans1+=len(N)*(2*len(r0[0])+len(r0[0]))
     if not r0[1]:truncated+=1
     for n,r in zip(ns,rr):
      if r[0]!=r0[0] or r[1]!=r0[1]:pathbad+=1;continue
      L,p,d,e=evaluate(rec,r0[1],N,x,U,W,s,n)
      maxlen=max(maxlen,abs(L-r[2]));maxpt=max(maxpt,np.linalg.norm(p-r[3]))
      if d is not None:
       maxang=max(maxang,np.rad2deg(2*np.arcsin(min(1,np.linalg.norm(d-r[4])/2))))
       maxenergy=max(maxenergy,abs(e-r[5]))
      if abs(L-r[2])>1e-8 or np.linalg.norm(p-r[3])>1e-8 or (d is None)!=(r[4] is None):bad+=1
    m=rr[len(rr)//2]
    for r in rr:
     if r[0]!=m[0] or r[1]!=m[1]:mono_path+=1
     if r[1] and m[1]:
      mono_ang.append(np.rad2deg(2*np.arcsin(min(1,np.linalg.norm(r[4]-m[4])/2))));mono_len.append(abs(r[2]-m[2]))
   print(name,len(N),mn,'counts',counts,'same-endpoints',endmatch,'unsafe endpoints',endunsafe,'accepted truncated',truncated,'errors',pathbad,bad,'length',maxlen,'pos',maxpt,'angle',maxang,'energy',maxenergy,'face-work ratio',scans1/max(1,scans0),'mono path mismatch',mono_path,'mono angle mean,max',np.mean(mono_ang) if mono_ang else 0,max(mono_ang,default=0),'mono length max',max(mono_len,default=0))
   overall.append([ad,counts.get('route',0),counts.get('geometry',0),counts.get('tir',0),pathbad,bad,truncated,scans0,scans1,endmatch,endunsafe,mono_path])
 print('TOTAL',np.sum(overall,axis=0))
if __name__=='__main__':test()

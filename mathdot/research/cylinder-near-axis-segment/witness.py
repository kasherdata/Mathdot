import math, collections, numpy as np
from fractions import Fraction as Q
F=np.float32
EPS=F(1e-5)
np.seterr(all='ignore')
def dot(a,b):return F(F(F(a[0]*b[0])+F(a[1]*b[1]))+F(a[2]*b[2]))
def norm(a):
 l=F(np.sqrt(dot(a,a)));return a/l if l!=0 else np.zeros(3,dtype=F)
def cross(a,b):return np.array([F(a[1]*b[2]-a[2]*b[1]),F(a[2]*b[0]-a[0]*b[2]),F(a[0]*b[1]-a[1]*b[0])],dtype=F)
def legacy(a,b,h,r,k):
 rel=b-a; ll=F(np.sqrt(dot(rel,rel)))
 if ll<EPS:return None,False
 z=np.zeros(3,dtype=F);z[k]=1
 crs=cross(rel/ll,z);crsl=F(np.sqrt(dot(crs,crs)))
 near=bool(crsl<EPS)
 if near:
  ax=np.zeros(3,dtype=F);ax[(k+1)%3]=1
 else:ax=crs/crsl
 d=dot(ax,a)
 if d>=r:return None,near
 w2=F(F(r*r)-F(d*d))
 if w2<EPS:return None,near
 w=F(np.sqrt(w2));hh=F(h*.5);side=norm(cross(ax,z))
 u=[dot(side,a),a[k]];v=[dot(side,b),b[k]]
 lo=F(0);hi=F(1);feature=-1
 for i,s in enumerate([w,hh]):
  aa=u[i];bb=v[i];length=F(bb-aa)
  if aa<bb:
   if aa>s or bb<-s:return None,near
   l=F((-s-aa)/length) if aa<-s else F(0)
   hh1=F((s-aa)/length) if bb>s else F(1)
  else:
   if bb>s or aa<-s:return None,near
   l=F((s-aa)/length) if aa>s else F(0)
   hh1=F((-s-aa)/length) if bb<-s else F(1)
  if l>lo:lo=l;feature=i
  if hh1<hi:hi=hh1
  if hi<lo:return None,near
 p=a+rel*lo
 n=p.copy()
 if feature==0:n[k]=0
 else:
  for i in range(3):
   if i!=k:n[i]=0
 return (p,norm(n),float(lo),feature),near
def reorder(a,b,k):
 ix=[i for i in range(3) if i!=k]+[k]
 return [float(a[i]) for i in ix],[float(b[i]) for i in ix],ix
def exact(a,b,h,r,k):
 a,b,_=reorder(a,b,k);a,b=[list(map(Q,v)) for v in [a,b]];h=Q(float(h))/2;r=Q(float(r))
 dx,dy,dz=[y-x for x,y in zip(a,b)];x,y,z=a
 aa=dx*dx+dy*dy
 cr=x*dy-y*dx
 if aa==0:return None,None
 chord=r*r-cr*cr/aa
 if chord<Q(float(EPS)):return False,float(chord)
 if dz==0:
  if abs(z)>h:return False,float(chord)
  lo,hi=Q(0),Q(1)
 else:
  lo,hi=sorted([(-h-z)/dz,(h-z)/dz]);lo=max(lo,Q(0));hi=min(hi,Q(1))
 if lo>hi:return False,float(chord)
 bb=x*dx+y*dy;cc=x*x+y*y-r*r
 t=max(lo,min(hi,-bb/aa));return (aa*t*t+2*bb*t+cc<=0),float(chord)
def combine(a,b,h,r,k,mode):
 a,b,ix=reorder(a,b,k);dx,dy,dz=[y-x for x,y in zip(a,b)];x,y,z=a
 hh=float(h)/2;rad=float(r);aa=dx*dx+dy*dy
 if aa==0:return None,'unsupported'
 cc=x*x+y*y-rad*rad
 if mode=='quadratic':
  bb=x*dx+y*dy;cr=x*dy-y*dx;disc=rad*rad*aa-cr*cr;w2=disc/aa
  if w2<float(EPS):return None,'decided'
  root=math.sqrt(max(0.,disc));q=-bb-math.copysign(root,bb)
  if q==0:return None,'uncertain'
  rt=sorted([q/aa,cc/q])
 else:
  s=math.hypot(dx,dy);cx,cy=dx/s,dy/s
  u=x*cx+y*cy;v=x*(-cy)+y*cx
  w2=rad*rad-v*v
  # Conservative *empirical* refusal around cutoff; not a formal interval proof.
  tol=128*2**-52*max(1.,rad*rad,v*v,x*x+y*y)
  if abs(w2-float(EPS))<=tol:return None,'uncertain'
  if w2<float(EPS):return None,'decided'
  w=math.sqrt(w2)
  if u>=0:rt=[(-w-u)/s,-cc/(s*(w+u))]
  else:rt=[cc/(s*(w-u)),(w-u)/s]
 if dz==0:
  if abs(z)>hh:return None,'decided'
  zt=[-math.inf,math.inf]
 else:zt=sorted([(-hh-z)/dz,(hh-z)/dz])
 lo=max(0.,rt[0],zt[0]);hi=min(1.,rt[1],zt[1])
 if mode!='quadratic':
  # Refuse near overlap decision / feature ties instead of asserting exact source parity.
  eqtol=256*2**-52*max(1.,abs(lo),abs(hi))
  if abs(hi-lo)<=eqtol:return None,'uncertain'
  if lo>0 and abs(rt[0]-zt[0])<=eqtol:return None,'uncertain'
 if lo>hi:return None,'decided'
 # Same source radial-first strict tie ordering, preserve inside-return t0.
 feature=0 if rt[0]>=zt[0] and rt[0]>0 else 1 if zt[0]>0 else -1
 p=np.array([a[i]+(b[i]-a[i])*lo for i in range(3)],dtype=F)
 n=p.copy()
 if feature==0:n[2]=0
 else:n[0]=n[1]=0
 n=norm(n)
 out=np.zeros(3,dtype=F);nn=out.copy()
 for i,j in enumerate(ix):out[j]=p[i];nn[j]=n[i]
 return (out,nn,lo,feature),'decided'
def risk(a,b,h,r,k,near):
 return near and all(np.isfinite(v).all() for v in [a,b,h,r]) and max(abs(float(v)) for v in list(a)+list(b))<=1e6 and .01<=float(r)<=1000 and .01<=float(h)<=1000 and any(a[i]!=b[i] for i in range(3) if i!=k)
rng=np.random.default_rng(12840); stats=collections.Counter();maxerr=0.;worst=None;max_surface_residual=0.;max_normal_residual=0.
for family,N in [('ordinary',8000),('parallel',4000),('near',12000),('threshold',3000),('small_chord',2500),('inside',1500)]:
 for i in range(N):
  k=i%3;h=F(10**rng.uniform(-1,1));r=F(10**rng.uniform(-1,1));ang=rng.uniform(0,2*math.pi)
  if family=='ordinary':
   ar=rng.uniform(-2,2,3)*float(r);br=rng.uniform(-2,2,3)*float(r)
  else:
   L=10**rng.uniform(1,5)
   if family=='threshold':s=L*float(EPS)*rng.uniform(.98,1.02)
   elif family=='parallel':s=0
   else:s=L*10**rng.uniform(-8,-5.05)
   mid=float(r)*rng.uniform(.97,1.03)*np.array([math.cos(ang),math.sin(ang)])
   if family=='small_chord':
    # transverse line with distance near the historical w^2 cutoff.
    s=max(s,1e-6);u=np.array([math.cos(ang),math.sin(ang)])
    v=np.array([-u[1],u[0]])
    mid=v*math.sqrt(max(0.,float(r)**2-float(EPS)*rng.uniform(.99999,1.00001)))
   else:u=np.array([math.cos(ang+.7),math.sin(ang+.7)])
   ar=np.r_[mid-u*s*.5,-L*.5];br=np.r_[mid+u*s*.5,L*.5]
   if family=='inside':ar[2]=0;ar[:2]*=.25
  ix=[j for j in range(3) if j!=k]+[k]
  a=np.zeros(3,dtype=F);b=a.copy()
  for j,m in enumerate(ix):a[m]=ar[j];b[m]=br[j]
  for rev in [False,True]:
   if rev:a,b=b,a
   old,near=legacy(a,b,h,r,k)
   key=lambda m:stats.update([(family,m)])
   key('queries')
   if not risk(a,b,h,r,k,near):key('unchanged');continue
   key('eligible')
   exact_hit,chord=exact(a,b,h,r,k)
   direct,status=combine(a,b,h,r,k,'quadratic')
   new,state=combine(a,b,h,r,k,'chart')
   if bool(old)!=exact_hit:key('old_false_positive' if old else 'old_false_negative')
   if bool(direct)!=exact_hit:key('quadratic_wrong')
   if state!='decided':key('refused');continue
   key('accepted')
   if bool(new)!=exact_hit:key('CANDIDATE_WRONG')
   key('accepted_hit' if new else 'accepted_miss')
   if new:
    p,n,t,feature=new
    if feature==0:
     rr=sum(float(p[j])**2 for j in range(3) if j!=k)
     max_surface_residual=max(max_surface_residual,abs(math.sqrt(rr)-float(r))/max(1.,float(r)))
    elif feature==1:
     max_surface_residual=max(max_surface_residual,abs(abs(float(p[k]))-float(h)/2)/max(1.,float(h)))
    if feature>=0:max_normal_residual=max(max_normal_residual,abs(math.sqrt(sum(float(v)**2 for v in n))-1.))
   if new and direct:
    err=float(np.max(np.abs(new[0].astype(float)-direct[0].astype(float))))/max(1.,float(r),float(h))
    if err>maxerr:maxerr=err;worst=(family,a.tolist(),b.tolist(),err)
    if new[3]!=direct[3]:key('feature_mismatch')
for k,v in sorted(stats.items()):print(*k,v)
print('max candidate-vs-strong-F64-point error',maxerr,worst)
print('max normalized source surface residual',max_surface_residual,'max normal unit residual',max_normal_residual)
assert not any(k[-1]=='CANDIDATE_WRONG' for k in stats)
cases=[
 ('exact_cap_side_tie',[1+2**-20,0,-2],[1-3*2**-20,0,2]),
 ('exact_endpoint_entry',[1+2**-20,0,-2],[1,0,0]),
 ('exact_radial_tangent',[1,-2**-20,-2],[1,2**-20,2]),
 ('short_false_positive',[.79999,.6,-5],[.80003,.6,5]),
 ('short_false_negative',[.80002,.6,-5],[.79994,.6,5]),
 ('short_side_entry',[.80002,.6,-5],[.79998,.6,5]),
 ('just_below_chord_cutoff',[math.sqrt(1-float(EPS)*.99),-1e-6,-2],[math.sqrt(1-float(EPS)*.99),1e-6,2]),
 ('just_above_chord_cutoff',[math.sqrt(1-float(EPS)*1.01),-1e-6,-2],[math.sqrt(1-float(EPS)*1.01),1e-6,2])
]
for name,a,b in cases:
 a=np.array(a,dtype=F);b=np.array(b,dtype=F)
 old,near=legacy(a,b,F(2),F(1),2);truth,chord=exact(a,b,F(2),F(1),2)
 new,state=combine(a,b,F(2),F(1),2,'chart')
 print('explicit',name,'near',near,'exact_hit',truth,'chord',chord,'old',bool(old),'candidate',state,bool(new),'feature',new[3] if new else None)
 if state=='decided':assert bool(new)==truth


import numpy as np,sys,glob,json,math
from fractions import Fraction as Q
from functools import lru_cache
from adaptive import *
# Exact integer parameter overlay. Fine edges lie on u=int, v=int or u-v=int.
def tri_det(t):return int(cross2(t[1]-t[0],t[2]-t[0]))
def cr(a,b):return int(a[0])*int(b[1])-int(a[1])*int(b[0])
def weights(t,p):
 a,b,c=t;return (cr(b-p,c-p),cr(c-p,a-p),cr(a-p,b-p))
def edge_cuts(a,b):
 ts=set((Q(0),Q(1)));A=(int(a[0]),int(a[1]),int(a[0]-a[1]));B=(int(b[0]),int(b[1]),int(b[0]-b[1]))
 for u,v in zip(A,B):
  if u!=v:
   for k in range(min(u,v)+1,max(u,v)):ts.add(Q(k-u,v-u))
 return ts
def src_float(P,x,y):
 i=min(N-1,max(0,int(math.floor(x))));j=min(N-1,max(0,int(math.floor(y))));a=x-i;b=y-j
 p=P[i*M+j];q=P[(i+1)*M+j];r=P[(i+1)*M+j+1];s=P[i*M+j+1]
 if a>=b:return p*(1-a)+q*(a-b)+r*b
 return p*(1-b)+r*a+s*(b-a)
def overlaps(t,triangles):
 # Strict SAT overlap along all six exact integer edge normal axes.
 OK=np.ones(len(triangles),bool)
 for j in range(3):
  a=t[j];b=t[(j+1)%3];OK &= np.max(cross2(b-a,triangles-a),axis=1)>0
  a=triangles[:,j];b=triangles[:,(j+1)%3];OK &= np.max(cross2((b-a)[:,None,:],t[None,:,:]-a[:,None,:]),axis=1)>0
 return OK
def candidate_triangles(t,F0):
 lo=t.min(0);hi=t.max(0);i,j=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1]),indexing='ij')
 idx=(i*N+j).ravel()*2;idx=np.c_[idx,idx+1].ravel();return idx[overlaps(t,uv[F0[idx]])]
def measure(P,F,F0,k):
 n0=norm(P,F0)[1];nf=norm(P,F)[1];maxp=0;maxn=0;count=0;overlap_count=0;mu=100
 for ind,ff in enumerate(F):
  t=uv[ff];det=tri_det(t)
  if det<=0:return dict(valid=False)
  a,b,c=t;xyz=P[ff];lo=t.min(0);hi=t.max(0)
  u,v=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1),indexing='ij');p=np.stack([u,v],-1).reshape(-1,2)
  w=np.stack([cross2(b-p,c-p),cross2(c-p,a-p),cross2(a-p,b-p)],-1);ok=(w>=0).all(1);v0=w[ok]/det@xyz;v1=P[p[ok,0]*M+p[ok,1]]
  maxp=max(maxp,float(np.linalg.norm(v0-v1,axis=1).max(initial=0)));count+=len(v0)
  for j in range(3):
   a=t[j];b=t[(j+1)%3];X=xyz[j];Y=xyz[(j+1)%3]
   for q in edge_cuts(a,b):
    x,y=np.array(a,float)+float(q)*(b-a);err=np.linalg.norm(X+float(q)*(Y-X)-src_float(P,x,y));maxp=max(maxp,float(err));count+=1
  ix=candidate_triangles(t,F0);overlap_count+=len(ix);maxn=max(maxn,float(angles(n0[ix],nf[ind]).max(initial=0)))
  # Symmetric projected Jacobian in physical source parameter coords.
  z=xyz[:,:2]-xyz[:,2,None]*k;D=np.stack(((t[1]-t[0])*[W/N,H/N],(t[2]-t[0])*[W/N,H/N]),1)
  J=np.stack([z[1]-z[0],z[2]-z[0]],1)@np.linalg.inv(D);mu=min(mu,float(np.linalg.eigvalsh((J+J.T)*.5)[0]))
 return dict(valid=True,max_position_m=maxp,max_face_normal_deg=maxn,overlay_points=count,overlay_triangle_pairs=overlap_count,projected_mu=mu)
def ints(P):
 vals=[float(x).as_integer_ratio()for x in P.ravel()];K=max(d.bit_length()-1 for _,d in vals)
 return [[n<<(K-(d.bit_length()-1))for n,d in vals[i:i+3]]for i in range(0,len(vals),3)],1<<K
def sq(v):return sum(x*x for x in v)
def cv(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def subv(a,b):return [x-y for x,y in zip(a,b)]
def mulsum(w,x):return [sum(w[i]*x[i][j]for i in range(len(w)))for j in range(3)]
def csq(deg):
 # exact upper cosine^2 bound by lower pi and alternating even partial through x^8.
 pi0=Q(314159265358979323846264338327950,10**32);x=Q(deg)*pi0/180
 c=sum(((-1)**j*x**(2*j)/math.factorial(2*j)for j in range(5)),Q(0))
 return c*c
def src_int(X,x,y,d):
 i=min(N-1,max(0,x//d));j=min(N-1,max(0,y//d));a=x-i*d;b=y-j*d
 p=X[i*M+j];q=X[(i+1)*M+j];r=X[(i+1)*M+j+1];s=X[i*M+j+1]
 return mulsum([d-a,a-b,b],[p,q,r])if a>=b else mulsum([d-b,a,b-a],[p,r,s])
def exact(P,F,F0,k,eps,ang,mu=Q(1,16)):
 X,S=ints(P);E=Q(eps);C=csq(ang);K=[Q(float(x))for x in k];N0=[]
 for f in F0:
  a,b,c=[X[q]for q in f];N0.append(cv(subv(b,a),subv(c,a)))
 failp=failn=failmu=pc=nc=0
 def okp(a,b,d):
  return sq(subv(a,b))*E.denominator**2<=E.numerator**2*(d*S)**2
 for f in F:
  t=uv[f];det=tri_det(t);a,b,c=t;xs=[X[q]for q in f]
  if det<=0:return dict(certified=False,reason='orientation')
  lo=t.min(0);hi=t.max(0)
  for i in range(lo[0],hi[0]+1):
   for j in range(lo[1],hi[1]+1):
    w=weights(t,np.array([i,j]))
    if min(w)<0:continue
    p=mulsum(w,xs);q=[x*det for x in X[i*M+j]];pc+=1;failp+=not okp(p,q,det)
  for j in range(3):
   a=t[j];b=t[(j+1)%3]
   for q in edge_cuts(a,b):
    n,d=q.numerator,q.denominator;x=int(a[0])*d+n*int(b[0]-a[0]);y=int(a[1])*d+n*int(b[1]-a[1])
    p=mulsum([d-n,n],[xs[j],xs[(j+1)%3]]);r=src_int(X,x,y,d);pc+=1;failp+=not okp(p,r,d)
  nc0=cv(subv(xs[1],xs[0]),subv(xs[2],xs[0]));sn=sq(nc0)
  for ix in candidate_triangles(t,F0):
   nf=N0[ix];dot=sum(a*b for a,b in zip(nc0,nf));nc+=1;failn+=not(dot>0 and dot*dot*C.denominator>=sn*sq(nf)*C.numerator)
  # Exact projected J from integer parameter coordinates, world W/H exact binary64.
  z=[[Q(x[0],S)-K[0]*Q(x[2],S),Q(x[1],S)-K[1]*Q(x[2],S)]for x in xs]
  du1=int(t[1,0]-t[0,0]);dv1=int(t[1,1]-t[0,1]);du2=int(t[2,0]-t[0,0]);dv2=int(t[2,1]-t[0,1])
  j00=((z[1][0]-z[0][0])*dv2-(z[2][0]-z[0][0])*dv1)*N/(det*Q(W))
  j01=(-(z[1][0]-z[0][0])*du2+(z[2][0]-z[0][0])*du1)*N/(det*Q(H))
  j10=((z[1][1]-z[0][1])*dv2-(z[2][1]-z[0][1])*dv1)*N/(det*Q(W))
  j11=(-(z[1][1]-z[0][1])*du2+(z[2][1]-z[0][1])*du1)*N/(det*Q(H))
  A=j00-mu;D=j11-mu;B=(j01+j10)/2;failmu+=not(A>0 and D>0 and A*D>B*B)
 return dict(certified=not(failp or failn or failmu),position_fail=failp,normal_fail=failn,projection_fail=failmu,exact_points=pc,exact_normal_pairs=nc,eps=str(E),angle_deg=ang,mu=str(mu))
def run(root):
 rows=[]
 for k in ['ornate','ornate_chip','constant']:
  u,v,B,D,P,F0,ob=source(k);P=P.reshape(-1,3)
  for f in sorted(glob.glob(root+'/'+k+'.*.chart.npz')):
   ff=np.load(f)['F'];_,budget,method,*_=os.path.basename(f).split('.');C=chart_check(ff)
   if not C['chart_valid']:
    print(json.dumps(dict(kind=k,budget=int(budget),method=method,**C)),flush=True);continue
   a=measure(P,ff,F0,ob);row=dict(kind=k,budget=int(budget),method=method,triangles=len(ff),**C,**a);rows.append((row,ff))
   print(json.dumps(row),flush=True)
  # Exact independent selected strict/loose candidate from every family, plus strongest native/delaunay if eligible.
  rr=[(r,f)for r,f in rows if r['kind']==k]
  for eps,ang in [('0.00008',2),('0.0002',5),('0.0005',10),('0.001',20)]:
   for group in ['adaptive','delaunay','native_free','uniform']:
    eligible=[(r,f)for r,f in rr if r['method']==group and r['max_position_m']<=float(eps) and r['max_face_normal_deg']<=ang and r['projected_mu']>.0625]
    if not eligible:print(json.dumps(dict(kind=k,method='exact_refusal',group=group,eps=eps,ang=ang)),flush=True);continue
    row,ff=min(eligible,key=lambda z:z[0]['triangles']);E=exact(P,ff,F0,ob,eps,ang)
    print(json.dumps(dict(kind=k,method='exact_candidate',group=group,budget=row['budget'],triangles=len(ff),**E)),flush=True)
if __name__=='__main__':run(sys.argv[1])

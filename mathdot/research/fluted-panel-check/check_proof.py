# independent exact check (fractions, polygon clipping) of Dot's certificate on random rough and random knots
import numpy as np, sys
sys.path.insert(0,'dot8')
from fractions import Fraction as F
from probe import N,grad_src,normal
from pack import cert_packed
rng=np.random.default_rng(int(sys.argv[1])); 
def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
def clip(poly,t):
 for i in range(3):
  a,b=t[i],t[(i+1)%3]; out=[]
  for k in range(len(poly)):
   p,q=poly[k],poly[(k+1)%len(poly)]; sp,sq=cross(a,b,p),cross(a,b,q)
   if sp>=0: out.append(p)
   if (sp>0 and sq<0) or (sp<0 and sq>0):
    s=sp/(sp-sq); out.append((p[0]+s*(q[0]-p[0]),p[1]+s*(q[1]-p[1])))
  poly=out
  if not poly: return []
 return poly
def area(p): return sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))
def plane(t,z):
 d=cross(t[0],t[1],t[2]); 
 gx=((z[1]-z[0])*(t[2][1]-t[0][1])-(z[2]-z[0])*(t[1][1]-t[0][1]))/d
 gy=((z[2]-z[0])*(t[1][0]-t[0][0])-(z[1]-z[0])*(t[2][0]-t[0][0]))/d
 return gx,gy,z[0]-gx*t[0][0]-gy*t[0][1]
def tris(xs,ys,Z):
 for i in range(len(xs)-1):
  for j in range(len(ys)-1):
   A=(F(int(xs[i])),F(int(ys[j])));B=(F(int(xs[i+1])),A[1]);C=(A[0],F(int(ys[j+1])));D=(B[0],C[1])
   z=[F(float(v)) for v in (Z[i,j],Z[i+1,j],Z[i,j+1],Z[i+1,j+1])]
   yield [A,B,D],plane([A,B,D],[z[0],z[1],z[3]])
   yield [A,D,C],plane([A,D,C],[z[0],z[3],z[2]])
worst=0;worstn=0;under=0;n=int(sys.argv[2])
for it in range(n):
 amp=10.**rng.integers(-4,1)
 h=rng.standard_normal((N+1,N+1))*amp
 if it%3==0: h=np.outer(rng.standard_normal(N+1),np.ones(N+1))*amp+rng.standard_normal(N+1)*amp
 def kn():
  k=rng.integers(0,N); return np.array([0,*sorted(rng.choice(np.arange(1,N),k,replace=False)),N])
 kx,ky=kn(),kn(); Z=h[np.ix_(kx,ky)]+rng.standard_normal((len(kx),len(ky)))*amp*rng.choice([0,.01,1])
 e,a=cert_packed(h,kx,ky,Z,normal(grad_src(h).reshape(-1,2)))
 ex=F(0);an=0
 fine=list(tris(range(N+1),range(N+1),h))
 for t,p in tris(kx,ky,Z):
  for t2,p2 in fine:
   if max(v[0] for v in t2)<=min(v[0] for v in t) or min(v[0] for v in t2)>=max(v[0] for v in t) or max(v[1] for v in t2)<=min(v[1] for v in t) or min(v[1] for v in t2)>=max(v[1] for v in t): continue
   c=clip(t2,t)
   if len(c)<3 or area(c)==0: continue
   for v in c: ex=max(ex,abs((p[0]-p2[0])*v[0]+(p[1]-p2[1])*v[1]+p[2]-p2[2]))
   n1=np.array([-float(p[0])*N,-float(p[1])*N,1]);n2=np.array([-float(p2[0])*N,-float(p2[1])*N,1])
   an=max(an,np.degrees(np.arctan2(np.linalg.norm(np.cross(n1,n2)),n1@n2)))
 r=abs(float(ex)-e)/max(float(ex),1e-30); worst=max(worst,r); worstn=max(worstn,abs(an-a)); under+= (e<float(ex)*(1-1e-9)) or (a<an-1e-6)
print('cases',n,'cert too small:',under,'worst rel height diff',worst,'worst angle diff deg',worstn)

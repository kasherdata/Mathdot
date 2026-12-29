import math,numpy as np
def clip(poly,a,b,c):
 out=[]
 if not poly:return out
 p=poly[-1];f=a*p[0]+b*p[1]+c
 for q in poly:
  g=a*q[0]+b*q[1]+c
  if (f>=0)!=(g>=0):
   t=f/(f-g);out.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
  if g>=0:out.append(q)
  p,f=q,g
 return out
def oct(p):
 x,y=p;z=1-abs(x)-abs(y);t=max(-z,0)
 x-=math.copysign(t,x);y-=math.copysign(t,y)
 l=math.sqrt(x*x+y*y+z*z)
 return x/l,y/l,z/l
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def tri(a,b,c):
 det=a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0])
 return 2*math.atan2(abs(det),1+dot(a,b)+dot(b,c)+dot(c,a))
def canonical_area(poly):
 ans=0.
 for sx in (-1,1):
  for sy in (-1,1):
   q=clip(clip(poly,sx,0,0),0,sy,0)
   for t in (-1,1):
    p=clip(q,-t*sx,-t*sy,t)
    if len(p)<3:continue
    v=[oct(x) for x in p]
    ans+=sum(tri(v[0],v[k],v[k+1]) for k in range(1,len(v)-1))
 return ans
def exact_area(u0,u1,v0,v1,b):
 x0,x1=(u0-.5)*2/b,(u1-.5)*2/b;y0,y1=(v0-.5)*2/b,(v1-.5)*2/b
 # This padding geometry only folds once (b>=.5).
 if min(x0,y0)<-2 or max(x1,y1)>2:raise ValueError('unsupported padding')
 xs=[x0]+[q for q in [-1,1] if x0<q<x1]+[x1]
 ys=[y0]+[q for q in [-1,1] if y0<q<y1]+[y1]
 ans=0.
 for a,c in zip(xs,xs[1:]):
  mx=(a+c)/2;fx=abs(mx)>1
  for d,e in zip(ys,ys[1:]):
   my=(d+e)/2;fy=abs(my)>1
   p=[]
   for x,y in [(a,d),(c,d),(c,e),(a,e)]:
    if fx:x=2*math.copysign(1,mx)-x
    if fy:y=2*math.copysign(1,my)-y
    if fy:x=-x
    if fx:y=-y
    p.append((x,y))
   ans+=canonical_area(p)
 return ans
def grid(n,b):return np.array([[exact_area(x/n,(x+1)/n,y/n,(y+1)/n,b) for x in range(n)] for y in range(n)])
if __name__=='__main__':
 for n,b in [(80,.8),(40,.8),(20,.8),(10,.8),(5,.8),(2,.8),(16,.5),(40,5/6)]:
  a=grid(n,b);exact=exact_area(.5-b/2,.5+b/2,.5-b/2,.5+b/2,b)
  half=grid(n*2,b).reshape(n,2,n,2).sum(axis=(1,3))
  print(n,b,'sphere',exact,'area additive max',np.max(abs(a-half)),'min',a.min(),'max',a.max())

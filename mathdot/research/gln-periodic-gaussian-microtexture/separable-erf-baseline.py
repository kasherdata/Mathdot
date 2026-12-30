import math,json,random
P=math.pi
def sinc(x): return math.sin(x)/x if x else 1.
def tail(a,N,w):
 z=N+1-.5-w/2
 return 2*math.sqrt(a)*math.exp(-P*a*z*z)/(-math.expm1(-P*a*(2*z+1)))
def erfDiff(a,b):
 if a>=0:return math.erfc(a)-math.erfc(b)
 if b<=0:return math.erfc(-b)-math.erfc(-a)
 return math.erf(b)-math.erf(a)
def direct(a,x,w,N):
 x=x-round(x);root=math.sqrt(P*a)
 return sum(erfDiff(root*(x+j-w/2),root*(x+j+w/2)) for j in range(-N,N+1))/(2*w)
def fourier(a,x,w,K=300):
 return 1+sum(2*math.exp(-P*k*k/a)*math.cos(2*P*k*x)*sinc(P*k*w) for k in range(1,K+1))
def peak(a):return fourier(a,0,0)
random.seed(1234);out=[]
for a in [40,400]:
 for wx,wy in [(.003,.003),(.006,.08),(.08,.006)]:
  p=peak(a);tol=1e-6;target=tol*p/3
  nx=next(n for n in range(100) if tail(a,n,wx)<=target)
  ny=next(n for n in range(100) if tail(a,n,wy)<=target)
  mx=0
  for i in range(256):
   x=(i-8)/1500 if i<16 else random.random()-.5
   y=(i-8)/1900 if i<16 else random.random()-.5
   ref=fourier(a,x,wx)*fourier(a,y,wy)/(p*p)
   got=direct(a,x,wx,nx)*direct(a,y,wy,ny)/(p*p)
   mx=max(mx,abs(ref-got))
  out.append(dict(a=a,wx=wx,wy=wy,nx=nx,ny=ny,erfCalls=2*(2*nx+1+2*ny+1),maxObserved=mx,normalizedErrorBound=(tail(a,nx,wx)*p+tail(a,ny,wy)*p+tail(a,nx,wx)*tail(a,ny,wy))/(p*p)))
print(json.dumps(out,indent=2))

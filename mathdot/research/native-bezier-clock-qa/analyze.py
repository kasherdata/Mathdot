import json,math,struct
from decimal import Decimal as D,getcontext
from fractions import Fraction as F
from collections import defaultdict,Counter
from pathlib import Path
getcontext().prec=75

def f32(x):return struct.unpack('<f',struct.pack('<f',float(x)))[0]
def controls(row):
 k0,k1=row['keys'];d=f32(k1[0]-k0[0]);x=[0.,f32(k0[3][0]),f32(d+k1[2][0]),d];y=[f32(k0[1]),f32(k0[1]+k0[3][1]),f32(k1[1]+k1[2][1]),f32(k1[1])];return x,y

def derivative_min(x):
 # Exact dyadic quadratic x'(u)/3: Bernstein coefficient adjacent differences.
 a,b,c=(F(x[i+1])-F(x[i]) for i in range(3));A=a-2*b+c;B=2*(b-a);C=a;z=[a,c]
 if A>0:
  t=-B/(2*A)
  if 0<t<1:z.append(A*t*t+B*t+C)
 return 3*min(z)

def cubic(p,u):
 v=1-u;return p[0]*v*v*v+3*p[1]*v*v*u+3*p[2]*v*u*u+p[3]*u*u*u

def exact_root(x,y,t):
 xd=list(map(D.from_float,x));yd=list(map(D.from_float,y));td=D.from_float(t)
 if td<=xd[0]:return float(yd[0]),0.
 if td>=xd[3]:return float(yd[3]),1.
 lo=D(0);hi=D(1)
 for _ in range(180):
  u=(lo+hi)/2;p=cubic(xd,u)
  if p<td:lo=u
  else:hi=u
 u=(lo+hi)/2;return float(cubic(yd,u)),float(u)

def ten(x,y,t):
 xd=list(map(D.from_float,x));yd=list(map(D.from_float,y));td=D.from_float(t)
 if td<=xd[0]:return float(yd[0])
 if td>=xd[3]:return float(yd[3])
 lo=D(0);hi=D(1)
 for _ in range(10):
  m=(lo+hi)/2
  if cubic(xd,m)<td:lo=m
  else:hi=m
 xl=cubic(xd,lo);xh=cubic(xd,hi);c=(td-xl)/(xh-xl);return float(cubic(yd,lo)+(cubic(yd,hi)-cubic(yd,lo))*c)

def adaptive(x,y,t,tol=1e-6):
 # Exact monotone sign guard and double independent bisection; derivative magnitude upper bound on output error.
 if derivative_min(x)<0:return None,0
 if t<=0:return y[0],0
 if t>=x[-1]:return y[-1],0
 lo=0.;hi=1.;L=max(abs(3*(y[i+1]-y[i])) for i in range(3));n=0
 while (hi-lo)*L>tol and n<64:
  mid=(lo+hi)/2
  # near stationary, avoid cancellation by compare to midpoint-shifted exact polynomial
  # using Decimal reference for diagnostic, not a runtime performance claim.
  p=cubic(list(map(D.from_float,x)),D.from_float(mid))
  if p<D.from_float(t):lo=mid
  else:hi=mid
  n+=1
 return cubic(y,(lo+hi)/2),n

R=json.load(open('native.json'));assert len(R)==144;stats=defaultdict(lambda:Counter());MX=defaultdict(lambda:dict(native=0.,ten=0.,adaptive=0.,native_ten=0.,non_endpoint_native=0.,endpoint_native=0.));examples=[];report=[]
for r in R:
 x,y=controls(r);mono=derivative_min(x);cat=r['family'];st=stats[cat];m=MX[cat]
 if mono<0:st['refused_clips']+=1;st['refused_samples']+=len(r['samples']);assert cat=='nonmonotone';continue
 st['accepted_clips']+=1
 for s in r['samples']:
  t=s['time']-r['keys'][0][0]
  # At exact animation keys API should return exact endpoint (duration float rounding notwithstanding).
  if s['time']==r['keys'][1][0]:t=x[-1]
  ref,u=exact_root(x,y,t);old10=ten(x,y,t);cand,n=adaptive(x,y,t);assert cand is not None and abs(cand-ref)<1e-6+1e-12
  st['samples']+=1;st['nonfinite']+=not s['finite'];a=s['value'];assert s['finite'];e=abs(a-ref);e10=abs(old10-ref);extra=abs(a-old10);eC=abs(cand-ref)
  m['native']=max(m['native'],e);m['ten']=max(m['ten'],e10);m['adaptive']=max(m['adaptive'],eC);m['native_ten']=max(m['native_ten'],extra)
  ep=s['u_time']<.0001 or s['u_time']>.9999;z='endpoint_native' if ep else 'non_endpoint_native';m[z]=max(m[z],e)
  st['native_gt_1e-3']+=e>.001;st['ten_gt_1e-3']+=e10>.001;st['native_ten_gt_1e-3']+=extra>.001;st['adaptive_steps']+=n
  if e>.001:examples.append((e,cat,r['shape'],r['start'],r['span'],s['u_time'],a,ref,old10))
  report.append({'family':cat,'shape':r['shape'],'start':r['start'],'span':r['span'],'u_time':s['u_time'],'actual':a,'ref':ref,'ten':old10,'candidate':cand,'iterations':n,'min_derivative':float(mono)})
for cat in stats:print(cat,dict(stats[cat]),MX[cat])
for x in sorted(examples,reverse=True)[:18]:print('example',x)
print('PASS actual no nonfinite, refused nonmonotone, independent adaptive bounded value oracle')
Path('results.json').write_text(json.dumps({'counts':{k:dict(v) for k,v in stats.items()},'max':dict(MX),'rows':report},separators=(',',':')))

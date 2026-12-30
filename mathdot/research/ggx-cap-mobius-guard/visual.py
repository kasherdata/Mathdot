import numpy as np
from scipy.special import roots_legendre
from scipy.integrate import quad
rng=np.random.default_rng(518)
# t=1-cos light angle, in [0,1] at normal view. u GGX half-vector CDF transformation.
def tfrom(u,a):
 return 2*a*a*u/(1-(1-a*a)*u)
def ufrom(t,a):
 return t/(2*a*a+(1-a*a)*t)
def vf(q,a,kind):
 if kind=='hammon':return .5/(a+(2-a)*q)
 return .5/(q+np.sqrt(a*a+(1-a*a)*q*q))
def F(q,f0):
 h=np.sqrt(np.maximum(0,(1+q)/2))
 return f0+(1-f0)*(1-h)**5
def k(t,a,f0,kind):
 q=np.maximum(0,1-t);D=a*a/(np.pi*(a*a+(1-a*a)*t/2)**2)
 return D*vf(q,a,kind)*F(q,f0)*q
def w(u,a,f0,kind):
 q=np.maximum(0,1-tfrom(u,a));return (2/np.pi)*vf(q,a,kind)*F(q,f0)*q
def integrate(u0,u1,a,f0,kind):
 return quad(lambda u:w(u,a,f0,kind),u0,u1,epsabs=1e-13,epsrel=2e-11,limit=100)[0]
# references: split ring at visibility boundaries and use GL nodes in u coordinates
def ring(t,rv,d):
 q=1-t;si=np.sin(d);cv=np.cos(rv);cd=np.cos(d)
 if abs(si)<1e-12:return (q*cd>=cv).astype(float)
 den=si*np.sqrt(np.maximum(0,t*(2-t)))
 v=np.divide(cv-cd*q,den,out=np.where(cv-cd*q>=0,np.inf,-np.inf),where=den>0)
 return np.arccos(np.clip(v,-1,1))/np.pi
def breaks(rv,d,max_t):
 # all ring-cap transition roots up to pi, clipped
 ang=[abs(d-rv),d+rv,2*np.pi-d-rv]
 ts=[1-np.cos(x) for x in ang if 0<x<np.pi]
 return [0]+sorted(set(x for x in ts if x<max_t and x>0))+[max_t]
nodes_cache={n:roots_legendre(n) for n in [64,128,512]}
def ref(a,f0,kind,rv,d,Z,n=128):
 z,v=nodes_cache[n];s=0
 bt=breaks(rv,d,1.)
 for l,h in zip(bt[:-1],bt[1:]):
  lo=ufrom(l,a);hi=ufrom(h,a);u=lo+(hi-lo)*(z+1)/2
  s+=(hi-lo)/2*(v@(w(u,a,f0,kind)*ring(tfrom(u,a),rv,d)))
 return s/Z
def cap(rv,d,rmax,n=64):
 if rmax<=0:return (d<=rv)*1.
 tmax=1-np.cos(rmax);bt=breaks(rv,d,tmax);z,v=nodes_cache[n];s=0
 for l,h in zip(bt[:-1],bt[1:]):
  t=l+(h-l)*(z+1)/2;s+=(h-l)/2*(v@ring(t,rv,d))
 return s/tmax
def native(rv,d,rs):
 cv=np.cos(rv);cs=np.cos(rs);f=(1-max(cv,cs))/(1-cs)
 if d<=abs(rv-rs):return f
 if d>=rv+rs:return 0.
 u=(rv+rs-d)/(2*min(rv,rs));return f*u*u*(3-2*u)
def partition(a,f0,kind,Z,n):
 # greedily insert t at endpoint tangent-envelope intersection.
 ts=[0.,1.];cs=[0.,1.]
 def bound(i):
  l,h=ts[i:i+2];cl,ch=cs[i:i+2];width=h-l;s=(ch-cl)/width
  A=k(l,a,f0,kind)/Z;B=k(h,a,f0,kind)/Z
  if A<=B+1e-15:return 0.,(l+h)/2
  L=max(0,A-s);R=max(0,s-B);return width*L*R/(A-B),l+width*R/(A-B)
 for _ in range(n-1):
  bs=[bound(i) for i in range(len(ts)-1)];i=int(np.argmax([x[0] for x in bs]));q=bs[i][1]
  if not ts[i]<q<ts[i+1]:q=(ts[i]+ts[i+1])/2
  u=ufrom(q,a);v=integrate(0,u,a,f0,kind)/Z
  ts.insert(i+1,q);cs.insert(i+1,v)
 b=max(bound(i)[0] for i in range(len(ts)-1))
 t=np.array(ts);s=np.diff(cs)/np.diff(t);W=t[1:]*(s-np.r_[s[1:],0])
 return t[1:],W,b

def mobcap(a,rv,d,dt=np.float64):
 a=dt(a);c=dt(np.cos(d));cv=dt(np.cos(rv));one=dt(1);aa=dt(a*a)
 z=dt((c-cv)+aa*(c+cv));rhs=dt((cv-c)+aa*(c+cv))
 x=dt(dt(2)*a*np.sqrt(max(dt(0),(one-c)*(one+c)),dtype=dt));W=np.hypot(z,x,dtype=dt)
 # stable tiny tail: normalized identity avoids overflow; a>0
 h=dt(dt(2)*aa*max(dt(0),(one-cv)*(one+cv))/dt(W*(W+abs(rhs))))
 return float(h if rhs>=0 else one-h)
def pfull_ref(a,rv,d):
 z,v=nodes_cache[512];s=0
 # t runs to 2, sphere full; integrate uniformly u
 bt=breaks(rv,d,2.)
 for l,h in zip(bt[:-1],bt[1:]):
  lo=ufrom(l,a);hi=ufrom(h,a);u=lo+(hi-lo)*(z+1)/2
  s+=(hi-lo)/2*(v@ring(tfrom(u,a),rv,d))
 return s

import io,base64
from PIL import Image,ImageDraw
W=300;H=230;img=Image.new('RGB',(W*3,H),(255,255,255));dr=ImageDraw.Draw(img);rv=np.deg2rad(45)
names=[('Full GGX quad',(0,0,0)),('No-fit pivot',(24,100,171)),('Native heuristic',(217,72,1)),('Uniform exact cap',(43,138,62))]
for k,r in enumerate([.08,.25,.6]):
 a=r*r;Z=integrate(0,ufrom(1,a),a,.04,'smith');off=np.linspace(-12,12,181) if r<.4 else np.linspace(-40,40,181);d=rv+np.deg2rad(off);rs=np.arccos(np.exp(-np.log(10)*r*r))
 vals=[[ref(a,.04,'smith',rv,x,Z,512) for x in d],[mobcap(a,rv,x) for x in d],[native(rv,x,rs) for x in d],[cap(rv,x,rs) for x in d]]
 x0=k*W+38;x1=(k+1)*W-12;y0=30;y1=163
 for j in range(5):
  y=int(y1-(y1-y0)*j/4);dr.line((x0,y,x1,y),fill=(225,225,225));dr.text((k*W+4,y-5),str(j/4),fill=(80,80,80))
 dr.line((x0,y1,x1,y1),fill=(100,100,100));dr.line((x0,y0,x0,y1),fill=(100,100,100))
 for (name,col),v in zip(names,vals):
  points=[(float(x),float(y)) for x,y in zip(np.linspace(x0,x1,len(v)),y1-np.asarray(v)*(y1-y0))];dr.line(points,fill=col,width=2)
 dr.text((x0,6),'Roughness '+str(r),fill=(0,0,0))
 dr.text((x0,y1+4),str(round(off[0])),fill=(80,80,80));dr.text((int((x0+x1)/2)-3,y1+4),'0',fill=(80,80,80));dr.text((x1-18,y1+4),str(round(off[-1])),fill=(80,80,80))
 dr.text((x0,y1+18),'signed cap edge angle (deg)',fill=(70,70,70))
for j,(name,col) in enumerate(names):
 x=16+j*220;dr.line((x,213,x+15,213),fill=col,width=3);dr.text((x+19,207),name,fill=col)
b=io.BytesIO();img.save(b,format='PNG',optimize=True);print(base64.b64encode(b.getvalue()).decode())

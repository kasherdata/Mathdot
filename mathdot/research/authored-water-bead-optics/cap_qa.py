"""Spherical cap shape / tessellation calculations, not GPU or fluid simulation."""
import numpy as np,math
PI=math.pi;W=.032;L=.052;rng=np.random.default_rng(741)
def width(y):
 t=y/L+.5
 return W*.5*max(0.,math.sin(PI*t))**.85*(1+.04*math.sin(17*t))
def z(x,y):
 return .0018*(x/(W*.5))**2+.0008*(y/(L*.5))**2+.00036*math.exp(-(x/.0015)**2)
def droplets():
 items=[]
 for k in range(6000):
  y=rng.uniform(-.022,.022);x=rng.uniform(-.0145,.0145)
  r=float(np.clip(np.exp(rng.normal(math.log(.00060),.64)),.00025,.00165))
  if k<20:r=max(r,.0011)
  if abs(x)+r*1.18>width(y) or abs(x)<.00085+r or abs(y)+r>L*.46:continue
  if any((x-a)**2+(y-b)**2<(1.20*(r+c))**2 for a,b,c,_ in items):continue
  th=float(rng.uniform(62,85))*PI/180;items.append((x,y,r,th))
  if len(items)==54:break
 return items
items=droplets()
def bounds(N,J):
 errors=[];bds=[];angles=[]
 for x,y,r,t in items:
  R=r/math.sin(t);ss=np.arange(J+1)*t/J
  # Every triangle's largest central separation is bounded by a radial+azimuthal diagonal.
  delta=max(math.acos(max(-1,min(1,math.cos(a)*math.cos(b)+math.sin(a)*math.sin(b)*math.cos(2*PI/N)))) for a,b in zip(ss[:-1],ss[1:]))
  delta=max(delta,t/J)
  # |sum w v|² >= R²(1-2/3*(1-cos delta)) for any triangle weights
  B=R*(1-math.sqrt(1-(2/3)*(1-math.cos(delta))))
  # Sample independent actual chord face barycentric grid (not a GPU raster oracle).
  worst=0
  for a,b in zip(ss[:-1],ss[1:]):
   def V(theta,phi):return np.array([math.sin(theta)*math.cos(phi),math.sin(theta)*math.sin(phi),math.cos(theta)])
   Va=V(a,0);Vb=V(b,0);Vc=V(b,2*PI/N);Vd=V(a,2*PI/N)
   for T in [(Va,Vb,Vc),(Va,Vc,Vd)]:
    for i in range(11):
     for j in range(11-i):
      q=(T[0]*i+T[1]*j+T[2]*(10-i-j))/10
      worst=max(worst,R*(1-np.linalg.norm(q)))
  errors.append(worst);bds.append(B);angles.append(delta)
 print('TESSELLATION',N,J,'max radial sampled um',max(errors)*1e6,'certificate um',max(bds)*1e6,'max angle deg',max(angles)*180/PI,'violations',sum(a>b+1e-12 for a,b in zip(errors,bds)))
print('capillary length mm',1000*math.sqrt(.072/(998*9.81)))
Rs=[r/math.sin(t) for x,y,r,t in items]
Bos=[998*9.81*R*R/.072 for R in Rs]
print('Bond numbers range',min(Bos),max(Bos),'Bo <=.1 count',sum(b<=.1 for b in Bos),'of',len(Bos))
vol=[PI*(R*(1-math.cos(t)))**2*(3*R-R*(1-math.cos(t)))/3 for (x,y,r,t),R in zip(items,Rs)]
print('vol microliter range',min(vol)*1e9,max(vol)*1e9,'total',sum(vol)*1e9)
gaps=[]
for x,y,r,t in items:
 d=1e-6;zx=(z(x+d,y)-z(x-d,y))/(2*d);zy=(z(x,y+d)-z(x,y-d))/(2*d)
 ph=np.arange(256)*2*PI/256;dx=r*np.cos(ph);dy=r*np.sin(ph)
 gaps.append(max(abs(z(x+u,y+v)-z(x,y)-zx*u-zy*v) for u,v in zip(dx,dy)))
print('Leaf tangent plane rim deviation max um',max(gaps)*1e6,'median um',np.median(gaps)*1e6,'nominal inset35um; projection approx')
for n,j in [(48,16),(24,8),(12,4)]:bounds(n,j)

neg=[];pos=[]
for x,y,r,t in items:
 d=1e-6;zx=(z(x+d,y)-z(x-d,y))/(2*d);zy=(z(x,y+d)-z(x,y-d))/(2*d)
 ph=np.arange(256)*2*PI/256;dx=r*np.cos(ph);dy=r*np.sin(ph)
 dev=[z(x+u,y+v)-z(x,y)-zx*u-zy*v for u,v in zip(dx,dy)]
 neg.append(min(dev));pos.append(max(dev))
print('RIM negative min um',min(neg)*1e6,'positive max um',max(pos)*1e6,'below inset',sum(a<-.000035 for a in neg),'positive > .035',sum(a>.000035 for a in pos))

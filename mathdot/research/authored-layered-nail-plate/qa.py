"""Calculated local authored curved dielectric plate parallax.
2D smooth ellipse cross-section, vertical authored thickness, known pigment base.
Not anatomical or measured nail optics, not GPU or full layered transport.
"""
import numpy as np,math
RX=.0073;RZ=.0056;ETA=1/1.50
rng=np.random.default_rng(9224)
def ray(x,h,angle):
 z=RZ*math.sqrt(1-(x/RX)**2);P=np.array([x,z+h])
 N=np.array([x/RX**2,z/RZ**2]);N/=np.linalg.norm(N);T=np.array([N[1],-N[0]])
 si=ETA*math.sin(angle);co=math.sqrt(1-si*si);D=-co*N+si*T
 A=np.dot(D/np.array([RX,RZ]),D/np.array([RX,RZ]))
 B=np.dot(P/np.array([RX,RZ]),D/np.array([RX,RZ]))
 C=np.dot(P/np.array([RX,RZ]),P/np.array([RX,RZ]))-1
 det=B*B-A*C
 if det<=0:return None
 # For near surface C>0,B<0, stable first positive root C/(-B+sqrt(det)).
 a=C/(-B+math.sqrt(det))
 if not a>0:return None
 H=P+a*D
 if H[1]<=0 or abs(H[0])>.00605:return None
 # Plane through inner base under outer position, same analytic local normal.
 tplan=h*N[1]/co;Q=P+tplan*D
 return H[0],Q[0],a,tplan
def run():
 metrics={}
 for n in range(16000):
  x=rng.uniform(-.0060,.0060);h=rng.uniform(.00036,.000535);angle=rng.uniform(-85,85)*math.pi/180
  row=ray(x,h,angle);k='central' if abs(x)<.0045 else 'edge';a='0-50' if abs(angle)<50*math.pi/180 else '50-85';key=(k,a)
  metrics.setdefault(key,[]).append((x,h,angle,row))
 for k,rows in metrics.items():
  good=[(x,h,a,q) for x,h,a,q in rows if q is not None]
  e0=np.array([abs(q[0]-x) for x,h,a,q in good]);ep=np.array([abs(q[0]-q[1]) for _,_,_,q in good]);path=np.array([q[2] for _,_,_,q in good])
  print('PARALLAX',k,'accept',len(good),'of',len(rows),'zero error um mean/p95/max',*(np.array([e0.mean(),np.quantile(e0,.95),e0.max()])*1e6),'local plane um mean/p95/max',*(np.array([ep.mean(),np.quantile(ep,.95),ep.max()])*1e6),'actual path mm range',path.min()*1e3,path.max()*1e3)
  print('PIXELS at macro 29mm/320 mean error',e0.mean()/.000090625,ep.mean()/.000090625)
 # Positive ray root and base equation check for random known points, and singular edge refusal.
 good=[q for rows in metrics.values() for _,_,_,q in rows if q is not None]
 for h in [.00036,.000535]:
  for a in [0,60,80]:
   q=ray(0.,h,a*math.pi/180);print('CENTER',h*1e3,a,'intersection x mm',q[0]*1e3,'plane x mm',q[1]*1e3)
if __name__=='__main__':run()

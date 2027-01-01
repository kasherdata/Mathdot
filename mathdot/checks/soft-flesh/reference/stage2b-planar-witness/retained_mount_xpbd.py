"""Generic linear retained-mount control; not a pad or engine solver."""
import numpy as np
from math import sin,cos
C=[(.005,.0001,(0,0)),(.010,.0002,(.025,0)),(.020,.0004,(-.015,.022)),(.012,.0002,(.014,-.02))]
def pose(t):
 a=.4*sin(1.3*t);T=np.array([[cos(a),0],[0,1],[-sin(a),0]])
 return np.array([.012*sin(2*t),.006*sin(1.7*t),.003*sin(2.2*t)]),T,np.array([sin(a),0,cos(a)])
def run(N,method,travel=.08,edge=np.inf,C=C):
 h=1/N; rows=[]
 for m,A,r in C:
  k=1200*A;c=18*A;r=np.array(r);u=np.array([.002,-.001]);o,T,n=pose(0);x=o+T@(r+u);v=np.zeros(3);gap=peak=res=0.
  if np.max(np.abs(r+u))>edge or np.linalg.norm(u)>travel: return ('refused-initial',0.,r+u)
  for j in range(1,N+1):
   t=j*h;o,T,n=pose(t);a=o+T@r;g=np.array([.25*cos(3*t),-.17*sin(2.4*t),-.6]);z=T.T@(x+h*v+h*h*g-a);old=u
   if method=='direct':u=(m*z+h*c*old)/(m+h*c+h*h*k)
   else:
    ke=k+c/h;target=(c/h)/ke*old;w=1/m;alpha=1/(ke*h*h);u=z-w*(z-target)/(w+alpha)
   if np.linalg.norm(u)>travel or np.max(np.abs(r+u))>edge:return ('refused',t,r+u)
   xn=a+T@u;v=(xn-x)/h;x=xn;gap=max(gap,abs(n@(x-a)));peak=max(peak,np.linalg.norm(u));res=max(res,np.max(np.abs(m*(u-z)/(h*h)+c*(u-old)/h+k*u)))
  rows.append((u,x,gap,peak,res))
 return rows
if __name__=='__main__':
 import json
 ref=run(960,'direct');out=[]
 for n in (20,30,60,120):
  a,b=run(n,'xpbd'),run(n,'direct')
  out.append(dict(n=n,final_max_direct_delta=float(max(np.linalg.norm(x[0]-y[0]) for x,y in zip(a,b))),normal_gap=float(max(x[2] for x in a)),peak_travel=float(max(x[3] for x in a)),force_residual=float(max(x[4] for x in a)),final_rms_vs_960=float(np.sqrt(np.mean([np.linalg.norm(x[0]-y[0])**2 for x,y in zip(a,ref)])))))
 travel=[run(60,'xpbd',travel=.004,C=[row]) for row in C]
 travel=min([x for x in travel if isinstance(x,tuple)],key=lambda x:x[1])
 edge=run(120,'xpbd',edge=.03,C=[(.020,.0004,(.025,0))])
 area=[run(120,'xpbd',C=[(m,A,(.025,0))])[0] for m,A in [(.020,.0004),(.010,.0002),(.005,.0001)]]
 print(json.dumps(dict(rows=out,travel_refusal=[travel[0],travel[1],travel[2].tolist()],edge_refusal=[edge[0],edge[1],edge[2].tolist()],area_u=[x[0].tolist() for x in area],area_peak=[float(x[3]) for x in area]),indent=2))

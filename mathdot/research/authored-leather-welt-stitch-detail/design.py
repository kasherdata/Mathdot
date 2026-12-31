"""Independent authored leather satchel flap seam paths and corresponding stitch supports."""
import math,numpy as np
PI=math.pi;SX=.264;SY=.135
def sm(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def panel(u,v):
 q=2*u-1;w=.132*(.985-.065*sm((v-.70)/.3))
 x=q*w;y=.086-.135*v+.009*(abs(q)**6)*sm((v-.64)/.36)
 z=.044+.0085*(1-q*q)+.006*np.sin(PI*v)-.0018*sm((v-.82)/.18)
 # mild leather bulge and broad authored seam compression in the base geometry, common all modes
 z+=.00065*np.sin(PI*u)*np.sin(4*PI*v+.5)*np.exp(-((v-.8)/.25)**2)
 return np.array([x,y,z])
def normal(u,v):
 h=1e-5;a=panel(u+h,v)-panel(u-h,v);b=panel(u,v+h)-panel(u,v-h);n=np.cross(b,a);return n/np.linalg.norm(n)
def polygon_path(au,av,ru,rv):
 pts=[]
 # Clockwise UV corners, same source for raster and physical paths.
 for cx,cy,a0 in [(1-au-ru,av+rv,-PI/2),(1-au-ru,1-av-rv,0),(au+ru,1-av-rv,PI/2),(au+ru,av+rv,PI)]:
  for a in np.linspace(a0,a0+PI/2,48):pts.append(np.array([cx+ru*math.cos(a),cy+rv*math.sin(a)]))
 # sample straight segments between arc endpoints with uniform UV spacing
 out=[]
 for a,b in zip(pts,pts[1:]+[pts[0]]):
  n=max(1,int(np.linalg.norm((b-a)*[SX,SY])/.0012))
  for k in range(n):out.append(a+(b-a)*k/n)
 return np.array(out)
def arclength(points):
 p=np.array([panel(*uv) for uv in points]);closed=np.vstack([p,p[0]]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(closed,axis=0),axis=1))]
 return s
def at(points,s,d):
 d=d%s[-1];i=min(len(points)-1,np.searchsorted(s,d,side='right')-1);t=(d-s[i])/(s[i+1]-s[i]);return points[i]*(1-t)+points[(i+1)%len(points)]*t
def setup():
 rng=np.random.default_rng(4462)
 welt=polygon_path(.012,.020,.055,.100);seam=polygon_path(.036,.055,.057,.105);aw=arclength(welt);a=arclength(seam)
 pitch=.0049;N=int(round(a[-1]/pitch));pitch=a[-1]/N
 stitches=[]
 for k in range(N):
  center=(k+.5)*pitch+rng.uniform(-.00019,.00019)
  length=rng.uniform(.0029,.00345)
  uv=np.array([at(seam,a,center+(t-.5)*length) for t in np.linspace(0,1,10)])
  # Saddle-stitch slant across seam with small repeatable lateral component.
  d=uv[-1]-uv[0];p=d*np.array([SX,SY]);n=np.array([-p[1],p[0]])/np.linalg.norm(p)
  for i,t in enumerate(np.linspace(0,1,10)):uv[i]+=n*(t-.5)*.00069/np.array([SX,SY])
  rad=rng.uniform(.00034,.00046)
  lift=np.array([-.00013+.00120*math.sin(PI*t)**.88 for t in np.linspace(0,1,10)])
  stitches.append((uv,rad,lift))
 return welt,seam,stitches,aw[-1],a[-1],pitch
if __name__=='__main__':
 w,s,t,l1,l2,p=setup();print('WELT length m',l1,'STITCH length m',l2,'count',len(t),'pitch mm',1000*p,'radius mm',min(v[1] for v in t)*1000,max(v[1] for v in t)*1000)

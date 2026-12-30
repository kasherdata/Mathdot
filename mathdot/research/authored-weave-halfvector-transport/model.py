
import numpy as np
from scipy.stats import qmc
from scipy.cluster.vq import kmeans2
from scipy.optimize import nnls
from scipy.ndimage import map_coordinates,uniform_filter
from PIL import Image,ImageDraw
import io,base64,time
from dataclasses import dataclass
@dataclass
class Weave:
 height:float;crimp:float;width:float;rough_t:float;rough_b:float;spec:float;sheen:float;diffuse:tuple;other:tuple;type:str='plain'
def fabric(kind):
 if kind=='silk':return Weave(.22,.135,.48,.11,.25,.075,.03,(.24,.045,.11),(.035,.14,.23),'plain')
 if kind=='linen':return Weave(.15,.075,.46,.32,.48,.045,.09,(.28,.20,.11),(.36,.29,.19),'plain')
 if kind=='velvet':return Weave(.13,.065,.49,.52,.64,.03,.32,(.20,.025,.055),(.17,.018,.045),'plain')
 if kind=='flat':return Weave(.0,.0,.48,.32,.32,.045,.0,(.21,.2,.18),(.21,.2,.18),'plain')
 if kind=='narrow':return Weave(.26,.16,.45,.035,.12,.095,.02,(.18,.025,.085),(.025,.09,.18),'plain')
 raise ValueError(kind)
def unit(x):return x/np.maximum(1e-30,np.linalg.norm(x,axis=-1,keepdims=True))
def geom(E,x,y,all=False):
 # Smooth polynomial rounded yarn profile and alternating crimp; top opaque envelope, not true overlapping volumes.
 iy=np.floor(y+.5);ix=np.floor(x+.5);u=(y-iy)/E.width;v=(x-ix)/E.width
 av=E.height+E.crimp*np.cos(np.pi*(x-iy));bv=E.height-E.crimp*np.cos(np.pi*(y-ix))
 a=np.maximum(0,1-u*u);b=np.maximum(0,1-v*v);zw=av*a*a;zf=bv*b*b
 z=np.maximum(zw,zf)
 if not all:return z
 cls=np.where(zw>=zf,0,1);cls=np.where(z>1e-14,cls,2)
 dxw=-E.crimp*np.pi*np.sin(np.pi*(x-iy))*a*a;dyw=av*(-4*u*a)/E.width
 dxf=bv*(-4*v*b)/E.width;dyf=E.crimp*np.pi*np.sin(np.pi*(y-ix))*b*b
 dx=np.where(cls==0,dxw,np.where(cls==1,dxf,0));dy=np.where(cls==0,dyw,np.where(cls==1,dyf,0))
 N=unit(np.stack([-dx,-dy,np.ones_like(z)],-1))
 T=unit(np.stack([np.where(cls==1,0.,1.),np.where(cls==1,1.,0.),np.where(cls==1,dy,dx)],-1));B=np.cross(N,T)
 area=np.sqrt(1+dx*dx+dy*dy)
 cols=np.array([E.diffuse,E.other,np.array(E.diffuse)*.35]);C=cols[cls]
 return z,N,T,B,area,cls,C,dx,dy
def grid(E,n=64,shift=(0,0)):
 x=(np.arange(n)+.5)*2/n+shift[0];y=(np.arange(n)+.5)*2/n+shift[1];X,Y=np.meshgrid(x,y)
 z,N,T,B,A,c,C,dx,dy=geom(E,X.ravel(),Y.ravel(),True)
 return dict(x=X.ravel(),y=Y.ravel(),z=z,N=N,T=T,B=B,A=A,cls=c,C=C,dx=dx,dy=dy,n=n)
def dvec(theta,phi):
 t=np.deg2rad(theta);p=np.deg2rad(phi);return np.array([np.sin(t)*np.cos(p),np.sin(t)*np.sin(p),np.cos(t)])
def visibility(E,S,d,step=.012):
 # ray from actual height surface points; positive relief bias only to avoid numerical self hit.
 if d[2]<=0:return np.zeros(len(S['z']),bool)
 c=S['N']@d;vis=c>1e-8;r=np.linalg.norm(d[:2])
 if r<1e-12:return vis
 vx,vy=d[:2]/r;tan=d[2]/r;maxheight=E.height+E.crimp;maxs=maxheight/max(1e-12,tan)
 # At a high positive slope or high angle, limit to distance where ray is above all possible height.
 for s in np.arange(step,maxs+step,step):
  ids=np.flatnonzero(vis&(S['z']+s*tan<maxheight))
  if not len(ids):break
  hit=geom(E,S['x'][ids]+vx*s,S['y'][ids]+vy*s)>S['z'][ids]+s*tan+2e-5
  vis[ids[hit]]=False
 return vis
def local_brdf(E,N,T,B,C,v,l):
 h=unit(v+l);nv=N@v;nl=N@l;nh=N@h;vt=T@v;vb=B@v;lt=T@l;lb=B@l;ht=T@h;hb=B@h
 at,ab=E.rough_t,E.rough_b;valid=(nv>0)&(nl>0)&(nh>0)
 # standard anisotropic GGX D and height-correlated Smith.
 den=(ht/at)**2+(hb/ab)**2+nh*nh;D=1/(np.pi*at*ab*np.maximum(1e-20,den**2))
 lv=np.sqrt(1+((at*vt)**2+(ab*vb)**2)/np.maximum(1e-20,nv*nv));ll=np.sqrt(1+((at*lt)**2+(ab*lb)**2)/np.maximum(1e-20,nl*nl));G=2/(lv+ll)
 F=E.spec+(1-E.spec)*(1-max(0,np.dot(v,h)))**5
 spec=np.where(valid,D*G*F/(4*np.maximum(1e-10,nv*nl)),0.)
 # positive synthetic Charlie-like fuzz tier used only as local material shape.
 m=1.3;Dc=(m+1)*np.maximum(0,1-nh*nh)**m/np.pi;Vc=1/(4*np.maximum(1e-6,nv+nl-nv*nl));sh=np.where(valid,E.sheen*Dc*Vc,0.)
 return np.where(valid[:,None],C*(1-E.spec-E.sheen)[:,None]/np.pi if False else C*(1-E.spec-E.sheen)/np.pi+spec[:,None]+sh[:,None]*np.sqrt(C),0.)
def direction_factor(E,S,d,vis=None):
 v=visibility(E,S,d) if vis is None else vis;return v*np.maximum(0,S['N']@d)
def render_pair(E,S,v,l,av=None,al=None):
 av=direction_factor(E,S,v) if av is None else av;al=direction_factor(E,S,l) if al is None else al
 F=local_brdf(E,S['N'],S['T'],S['B'],S['C'],v,l)
 # outgoing radiance per macro projected tile area, divide by v_z (not l_z). Local single-reflection only.
 return F*(av*al*S['A']/max(1e-10,v[2]))[:,None]
def direction_set():
 rng=np.random.default_rng(129);U=qmc.Sobol(4,scramble=True,seed=21).random_base2(7);pairs=[]
 for i,u in enumerate(U):
  # mix broad and grazing, matched/near specular and arbitrary azimuth/view.
  thv=np.rad2deg(np.arccos(.09+.91*u[0]));thl=np.rad2deg(np.arccos(.09+.91*u[2]));p=360*u[1];q=360*u[3]
  if i%3==0:thl=np.clip(thv+20*(u[2]-.5),0,85);q=p+180+35*(u[3]-.5)
  if i%4==0:thv=75+10*u[0]
  pairs.append((dvec(thv,p),dvec(thl,q)))
 return pairs
def run():
 for kind in ['silk','linen','velvet','flat','narrow']:
  E=fabric(kind);S=grid(E,80)
  errs=[];rat=[]
  for i,(v,l) in enumerate(direction_set()[:32]):
   av=direction_factor(E,S,v);al=direction_factor(E,S,l);r=render_pair(E,S,v,l,av,al).mean(0)
   b=render_pair(E,S,v,l,np.maximum(0,S['N']@v),np.maximum(0,S['N']@l)).mean(0)
   if i<8:
    a2=direction_factor(E,S,v,visibility(E,S,v,.006));b2=direction_factor(E,S,l,visibility(E,S,l,.006));r2=render_pair(E,S,v,l,a2,b2).mean(0);errs.append(np.linalg.norm(r-r2)/max(1e-20,np.linalg.norm(r2)))
   rat.append(np.linalg.norm(b-r)/max(1e-20,np.linalg.norm(r)))
  print('geometry',kind,'visibility-step compare mean,max',np.mean(errs),max(errs),'normal-map omission mean,max',np.mean(rat),max(rat),'surface area ratio',S['A'].mean(),flush=True)
if __name__=='__main__':run()

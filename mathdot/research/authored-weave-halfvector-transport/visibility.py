from model import *
def branch_geom(E,x,y,vx,vy):
 iy=np.floor(y+.5);ix=np.floor(x+.5);u=(y-iy)/E.width;v=(x-ix)/E.width
 av=E.height+E.crimp*np.cos(np.pi*(x-iy));bv=E.height-E.crimp*np.cos(np.pi*(y-ix));a=np.maximum(0,1-u*u);b=np.maximum(0,1-v*v)
 zw=av*a*a;zf=bv*b*b
 dxw=-E.crimp*np.pi*np.sin(np.pi*(x-iy))*a*a;dyw=av*(-4*u*a)/E.width;dxf=bv*(-4*v*b)/E.width;dyf=E.crimp*np.pi*np.sin(np.pi*(y-ix))*b*b
 return np.stack([zw,zf],1),np.stack([dxw*vx+dyw*vy,dxf*vx+dyf*vy],1)
def cert_visibility(E,S,d,step=.06,maxdepth=20):
 if d[2]<=0:return np.zeros(len(S['z']),int),0
 c=S['N']@d;vis=np.where(c>1e-8,1,0);r=np.linalg.norm(d[:2])
 if r<1e-12:return vis,0
 vx,vy=d[:2]/r;tan=d[2]/r;H=E.height+E.crimp;smax=H/max(1e-20,tan);M=E.crimp*np.pi**2+E.crimp*np.pi*(8/(3*np.sqrt(3)*E.width))+H*8/E.width**2
 bias=2e-5;count=0
 def interval(a,b,ids,depth):
  nonlocal count
  if not len(ids):return
  count+=len(ids);delta=b-a;z0,g0=branch_geom(E,S['x'][ids]+a*vx,S['y'][ids]+a*vy,vx,vy);z1,g1=branch_geom(E,S['x'][ids]+b*vx,S['y'][ids]+b*vy,vx,vy)
  A=S['z'][ids,None]+bias+a*tan-z0;B=S['z'][ids,None]+bias+b*tan-z1
  blocked=np.any(np.minimum(A,B)<-1e-11,1);vis[ids[blocked]]=0
  # Taylor bound each branch on the closed interval from either endpoint.
  low0=np.minimum(A,A+(tan-g0)*delta-.5*M*delta*delta)
  low1=np.minimum(B,B-(tan-g1)*delta-.5*M*delta*delta)
  safe=np.all(np.maximum(low0,low1)>1e-11,1);todo=ids[~(safe|blocked)]
  if not len(todo):return
  if depth>=maxdepth:
   vis[todo]=-1;return
  m=(a+b)/2;interval(a,m,todo,depth+1);interval(m,b,todo[vis[todo]==1],depth+1)
 for a in np.arange(0,smax,step):
  ids=np.flatnonzero((vis==1)&(S['z']+a*tan+bias<H))
  if not len(ids):break
  interval(a,min(a+step,smax),ids,0)
 return vis,count
def check():
 for k in ['silk','linen','velvet','narrow','flat']:
  E=fabric(k);S=grid(E,48);U=qmc.Sobol(2,scramble=True,seed=993).random_base2(5);tot=wrong=unknown=0;ratio=[];proj=[]
  for u in U:
   d=dvec(3+84*u[0],360*u[1]);ref,ct=cert_visibility(E,S,d);b=visibility(E,S,d,.012)
   tot+=len(b);wrong+=np.count_nonzero((ref>=0)&(b!=(ref>0)));unknown+=np.count_nonzero(ref<0);ratio.append(ct/len(b));proj.append(abs(np.mean((ref>0)*np.maximum(0,S['N']@d)*S['A'])-d[2])/d[2])
  print('cert visibility',k,'rays',tot,'known mismatch sampled',wrong,'unresolved',unknown,'interval work average/max',np.mean(ratio),max(ratio),'projected area ratio err',np.mean(proj),max(proj),flush=True)
if __name__=='__main__':check()

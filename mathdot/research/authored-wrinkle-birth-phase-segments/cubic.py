import numpy as np,json
from study import *
def interp(C,k,n,query,s,v,mode):
 a=query*(n-1);j=min(n-2,int(a));u=a-j;h=1/(n-1);t0=j*h;t1=(j+1)*h;r=source_fun(C,k)
 p0=r(s,v,t0);p1=r(s,v,t1)
 if mode=='linear':return (1-u)*p0+u*p1
 # Optimistic exact key derivative (finite difference of full author field, including unknown extra).
 eps=1e-6;d0=(r(s,v,t0+eps)-r(s,v,t0-eps))/(2*eps);d1=(r(s,v,t1+eps)-r(s,v,t1-eps))/(2*eps)
 return (2*u**3-3*u*u+1)*p0+(u**3-2*u*u+u)*h*d0+(-2*u**3+3*u*u)*p1+(u**3-u*u)*h*d1
def run(families=None):
 s,v,F=mesh(97,64);held=(np.arange(16)+.43)/16
 for k in (families or ['handoff','pulse_reset','local_overlap','stationary_birth','unsupported']):
  macro='twist'if k=='pulse_reset'else'bend';C=banks(k);r=source_fun(C,k)
  for t in held:
   P,N=sample(s,v,t,macro,r);models=[('ref',P,N)]
   for n in [9,17]:
    fun=lambda s,v,t:interp(C,k,n,t,s,v,'cubic')
    X,Y=sample(s,v,t,macro,fun);print(json.dumps(dict(k=k,t=t,method='cubic'+str(n),**errors(P,N,X,Y),min_gap=float(np.min(R+fun(s,v,t)-BODY)))),flush=True)
    if t in held[::5]and k!='unsupported':models.append(('cubic'+str(n),X,Y))
   if t in held[::5]and k!='unsupported':
    Q=C.astype(np.float16).astype(float);X,Y=sample(s,v,t,macro,source_fun(Q,k,'registered'));models.append(('registered',X,Y))
    # separate raster output names so prior main rows are unchanged
    P=models[0][1];ctr=P.reshape(-1,3).mean(0)
    for i,a in enumerate([0,.95,1.85]):
     eye=ctr+np.array([.95*np.cos(a),.95*np.sin(a),.18]);Z=unit(ctr-eye);X=unit(np.cross(Z,[0,0,1]));Y=np.cross(X,Z);B=np.stack([X,Y,Z],1)
     with open(f'{k}.{t:.4f}.{i}.cubic.txt','w')as f:
      f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
      for lab,Q,N in models:
       f.write(f'{lab} {s.size} {len(F)}\n');np.savetxt(f,np.concatenate([Q.reshape(-1,3),N.reshape(-1,3)],1),fmt='%.10g');np.savetxt(f,F,fmt='%d')
def temporal():
 rng=np.random.default_rng(655);s=rng.uniform(0,1,4096);v=rng.uniform(0,2*PI,4096)
 events={'handoff':[.22,.68,.25,.5,.75],'pulse_reset':[.12,.34,.5,.65,.87,.25,.75],'local_overlap':[.04,.27,.25,.49,.78,.5,.75],'stationary_birth':[.22,.68,.25,.5,.75],'contact':[.04,.27,.25,.49,.78,.5,.75],'jump':[.5]}
 for k,ek in events.items():
  C=banks(k);Q=C.astype(np.float16).astype(float);macro='twist'if k=='pulse_reset'else'bend'
  for t0 in ek:
   for dt in [1e-4,1e-5]:
    methods=[('source',source_fun(C,k)),('registered',source_fun(Q,k,'registered')),('keys9',lambda s,v,t:interp(C,k,9,t,s,v,'linear')),('cubic9',lambda s,v,t:interp(C,k,9,t,s,v,'cubic'))]
    for name,fun in methods:
     a,b=sample(s,v,t0-dt,macro,fun);p,n=sample(s,v,t0,macro,fun);c,d=sample(s,v,t0+dt,macro,fun)
     jump=np.linalg.norm((c-2*p+a)/dt,axis=-1);normal=np.linalg.norm((d-2*n+b)/dt,axis=-1);side=np.linalg.norm(c-a,axis=-1)
     print(json.dumps(dict(k=k,t=t0,dt=dt,method=name,velocity_jump_p95=float(np.percentile(jump,95)),normal_velocity_jump_p95=float(np.percentile(normal,95)),position_side_max=float(side.max()))),flush=True)
if __name__=='__main__':
 import sys
 temporal()if 'temporal' in sys.argv else run(sys.argv[1:] or None)

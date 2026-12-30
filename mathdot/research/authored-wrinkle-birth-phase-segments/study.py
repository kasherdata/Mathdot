import numpy as np,json,subprocess
from fixture import *
def smooth(x,a,b):
 u=np.clip((x-a)/(b-a),0,1);v=u**3*(10+u*(-15+6*u));d=30*u*u*(1-u)**2/(b-a);dd=60*u*(1-u)*(1-2*u)/(b-a)**2
 return v,d,dd
def banks(k):
 A=coeff('bend');B=coeff('cross')
 if k in ('local_overlap','contact','overlap_bad'):
  # Original near-contact authored depression + actual radial wrinkle oscillations.
  s,v=np.meshgrid(np.linspace(0,1,65),np.arange(48)*2*PI/48,indexing='ij');mask=np.exp(-((s-.48)/.20)**2)*(.6+.4*np.cos(v-.45)**2)
  A=mask*(-.0072+.0014*np.cos(2*PI*13*s+2*np.sin(v)))+.0006*np.sin(15*PI*s+v)
  B=mask*(-.0077+.0012*np.cos(2*PI*19*s-3*v))+.0005*np.sin(11*PI*s-2*v)
  A*=.00945/max(abs(A).max(),1e-12);B*=.00925/max(abs(B).max(),1e-12)
 if k=='contact':A*=1.45;B*=1.45
 return np.stack([A,B])
def state(s,t,k):
 # Positive temporal and spatial partitions. Scalar pose driver, not measured physical strain.
 A0,d0,_=smooth(t,.22,.68)
 if k in ('pulse_reset','jump'):
  a,da,_=smooth(t,.12,.34);b,db,_=smooth(t,.65,.87)
  p0=1-a+b;d0=-da+db
  if k=='jump':p0=.30+.7*p0;d0=.7*d0
  p1=1-p0;d1=-d0
 elif k in ('local_overlap','contact','overlap_bad'):
  p0,d0,_=smooth(t,.04,.27);z,dz,_=smooth(t,.78,1);p0*=1-z;d0=d0*(1-z)-(smooth(t,.04,.27)[0])*dz
  p1,d1,_=smooth(t,.25,.49)
 else:p0=1-A0;p1=A0;d1=d0;d0=-d0
 if k in ('local_overlap','contact'):
  x,dx,_=smooth(s,.42,.58);chi=np.stack([1-x,x]);ds=np.stack([-dx,dx])
 else:chi=np.ones((2,)+s.shape);ds=np.zeros_like(chi)
 p=np.array([p0,p1]).reshape((2,)+(1,)*s.ndim);dp=np.array([d0,d1]).reshape((2,)+(1,)*s.ndim)
 w=p*chi;ws=p*ds;wt=dp*chi
 if k=='stationary_birth':a=np.array([0.,0.]);at=np.array([0.,0.])
 elif k in ('pulse_reset','jump'):
  # Reset a0 at t=.5; valid only when its amplitude vanishes over [.34,.65].
  a=np.array([.16*t if t<.5 else -.13+.25*(t-.5),-.15*t]);at=np.array([.16 if t<.5 else .25,-.15])
 else:a=np.array([.19*t,-.16*t]);at=np.array([.19,-.16])
 return w,ws,wt,a,at
def dbasis(f):return np.stack((-.5*(1-f)**2,1.5*f*f-2*f,-1.5*f*f+f+.5,.5*f*f),-1)
def value_grad(C,s,v):
 x=s*(len(C)-1);y=v*C.shape[1]/(2*PI);i=np.floor(x).astype(int);j=np.floor(y).astype(int);B=basis(x-i);D=basis(y-j);BU=dbasis(x-i)*(len(C)-1);DV=dbasis(y-j)*C.shape[1]/(2*PI)
 z=np.zeros_like(s);zu=z.copy();zv=z.copy()
 for m in range(4):
  for n in range(4):
   f=C[np.clip(i+m-1,0,len(C)-1),(j+n-1)%C.shape[1]]
   z+=B[...,m]*D[...,n]*f;zu+=BU[...,m]*D[...,n]*f;zv+=B[...,m]*DV[...,n]*f
 return z,zu,zv
def amp(s,v,t):
 a=(.25+.75*t);g=.65+.35*np.cos(v-.45)**2
 return a*np.sin(PI*s)**2*g,a*PI*np.sin(2*PI*s)*g,-a*np.sin(PI*s)**2*.35*np.sin(2*(v-.45)),.75*np.sin(PI*s)**2*g
def field(C,s,v,t,k,mode='full',derivatives=False):
 w,ws,wt,a,at=state(s,t,k)
 if mode=='stationary':a=np.zeros_like(a);at=np.zeros_like(at)
 if mode=='single':w=w.copy();ws=ws.copy();wt=wt.copy();w[1]=ws[1]=wt[1]=0
 A,As,Av,At=amp(s,v,t);g=.72+.28*np.cos(v-.4);z=np.zeros_like(s);zs=z.copy();zv=z.copy();zt=z.copy()
 for j in range(2):
  u=s-a[j]*np.sin(PI*s)**2*g
  if derivatives:
   f,fu,fv=value_grad(C[j],u,v);us=1-a[j]*PI*np.sin(2*PI*s)*g;uv=.28*a[j]*np.sin(PI*s)**2*np.sin(v-.4);ut=-at[j]*np.sin(PI*s)**2*g
   zs+=ws[j]*f+w[j]*fu*us;zv+=w[j]*(fu*uv+fv);zt+=wt[j]*f+w[j]*fu*ut
  else:f=spline(C[j],u,v)
  z+=w[j]*f
 # Explicit unsupported new field; not in represented banks.
 if k=='unsupported' and mode=='full':
  z+=.004*np.sin(PI*t)**2*np.sin(2*PI*(17*s+3*v))
 if derivatives:return A*z,As*z+A*zs,Av*z+A*zv,At*z+A*zt
 return A*z
def ideal(C,s,v,t,k,mode='full'):
 b,tw,_=params(t,'bend' if k!='pulse_reset' else 'twist');ctr,M=frame(s,b,tw)
 h,hs,hv,ht=field(C,s,v,t,k,mode,True)
 X=M[...,0]*np.cos(v)[...,None]+M[...,1]*np.sin(v)[...,None];Y=-M[...,0]*np.sin(v)[...,None]+M[...,1]*np.cos(v)[...,None];T=M[...,2]
 Xs=-b*np.cos(v+tw*s)[...,None]*T+tw*Y
 P=ctr+(R+h)[...,None]*X;Ps=L*T+hs[...,None]*X+(R+h)[...,None]*Xs;Pv=hv[...,None]*X+(R+h)[...,None]*Y
 return P,unit(np.cross(Pv,Ps)),h,ht,Ps,Pv
def source_fun(C,k,mode='full'):
 return lambda s,v,t:field(C,s,v,t,k,mode)
def fit(C,k,ns,nt,T):
 s,v=np.meshgrid(np.linspace(0,1,ns),np.arange(nt)*2*PI/nt,indexing='ij')
 return np.array([field(C,s,v,t,k).ravel() for t in T])
def save_raster(k,t,s,v,F,models):
 P=models[0][1];ctr=P.reshape(-1,3).mean(0)
 for i,a in enumerate([0,.95,1.85]):
  eye=ctr+np.array([.95*np.cos(a),.95*np.sin(a),.18]);Z=unit(ctr-eye);X=unit(np.cross(Z,[0,0,1]));Y=np.cross(X,Z);B=np.stack([X,Y,Z],1)
  with open(f'{k}.{t:.4f}.{i}.txt','w')as f:
   f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
   for lab,Q,N in models:
    f.write(f'{lab} {s.size} {len(F)}\n');np.savetxt(f,np.concatenate([Q.reshape(-1,3),N.reshape(-1,3)],1),fmt='%.10g');np.savetxt(f,F,fmt='%d')
def run(families=None):
 s,v,F=mesh(97,64);T=np.linspace(0,1,81);held=(np.arange(16)+.43)/16
 for k in (families or ['handoff','pulse_reset','local_overlap','stationary_birth','unsupported']):
  macro='twist'if k=='pulse_reset'else 'bend'
  C=banks(k);Q=C.astype(np.float16).astype(float);rfun=source_fun(C,k);qfun=source_fun(Q,k,'registered')
  # 'registered' omits explicit unknown extra birth but otherwise uses exact authored chart.
  modes={}
  for rank,ns,nt in [(2,65,48),(4,33,48),(8,33,24),(16,33,12),(8,65,48),(16,65,48)]:
   Z=fit(C,k,ns,nt,T);_,_,V=np.linalg.svd(Z,full_matrices=False);modes[(rank,ns,nt)]=V[:rank].astype(np.float16).astype(float)
  for t in held:
   P,N=sample(s,v,t,macro,rfun)
   methods={'registered':qfun,'stationary_banks':source_fun(Q,k,'stationary'),'single_bank':source_fun(Q,k,'single'),'fixed_mid':lambda x,y,z:rfun(x,y,.5),'normal_only':lambda x,y,z:np.zeros_like(x)}
   for nkey in (5,9,17):
    z=t*(nkey-1);j=int(z);a=z-j
    methods['keys'+str(nkey)]=lambda x,y,t,j=j,a=a,nkey=nkey:(1-a)*rfun(x,y,j/(nkey-1))+a*rfun(x,y,(j+1)/(nkey-1))
   for (rank,ns,nt),V in modes.items():
    target=fit(C,k,ns,nt,[t])[0];c=np.linalg.lstsq(V.T,target,rcond=None)[0];Z=(c@V).reshape(ns,nt)
    methods[f'pod{rank}_{ns}_{nt}']=lambda x,y,z,Z=Z:interp_grid(Z,x,y)
   models=[('ref',P,N)]
   for name,f in methods.items():
    Rr,Nn=sample(s,v,t,macro,f)
    if name=='normal_only':Nn=N
    print(json.dumps(dict(k=k,t=t,method=name,**errors(P,N,Rr,Nn))),flush=True)
    if name in ['registered','stationary_banks','normal_only','keys9','pod4_33_48','pod8_65_48']:models.append((name,Rr,Nn))
   for method in ['LBS','DQ']:
    for tag,fun in [('fixed',lambda x,y,z:rfun(x,y,.5)),('oracle',rfun)]:
     d=2e-6;h=fun(s,v,t);hs=(fun(s+d,v,t)-fun(s-d,v,t))/(2*d);hv=(fun(s,v+d,t)-fun(s,v-d,t))/(2*d)
     n0=unit(np.stack([np.cos(v)+hv*np.sin(v)/(R+h),np.sin(v)-hv*np.cos(v)/(R+h),-hs/L],-1))
     Rr,Nn=skin(s,v,t,macro,h,method,n0)
     print(json.dumps(dict(k=k,t=t,method=method+'_'+tag,**errors(P,N,Rr,Nn))),flush=True)
     if method=='DQ':models.append((method+'_'+tag,Rr,Nn))
   if t in held[::5]and k!='unsupported':save_raster(k,t,s,v,F,models)
if __name__=='__main__':
 import sys
 run(sys.argv[1:] or None)

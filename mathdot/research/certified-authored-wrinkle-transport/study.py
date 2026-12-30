import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial.transform import Rotation
import json
PI=np.pi; L=.64; R=.077; BODY=.067
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
def qmul(a,b):return np.concatenate([a[...,:3]*b[...,3:]+b[...,:3]*a[...,3:]+np.cross(a[...,:3],b[...,:3]),a[...,3:]*b[...,3:]-np.sum(a[...,:3]*b[...,:3],axis=-1,keepdims=True)],-1)
def qcon(a):return a*[-1,-1,-1,1]
def params(t,k):
 # Explicitly authored scalar driver, not measured constitutive cloth strain.
 bend=(.15+1.85*t) if k!='twist' else (.1+.48*t)
 twist=(.15+.75*t) if k=='twist' else .2*t
 a=.19*t if k!='static' else 0
 return bend,twist,a
def chart(s,v,t,k):
 b,tw,a=params(t,k)
 g=.72+.28*np.cos(v-.4)
 u=s-a*np.sin(PI*s)**2*g
 us=1-a*PI*np.sin(2*PI*s)*g
 uv=.28*a*np.sin(PI*s)**2*np.sin(v-.4)
 amp=(.25+.75*t)*np.sin(PI*s)**2*(.65+.35*np.cos(v-.45)**2)
 return u,us,uv,amp
def coeff(k,ns=65,nt=48):
 s,v=np.meshgrid(np.linspace(0,1,ns),np.arange(nt)*2*PI/nt,indexing='ij')
 if k=='cross':
  z=.0032*np.sin(2*PI*(10*s+1.1*np.sin(v)))+.0018*np.sin(2*PI*17*s-3*v+.3*np.sin(7*PI*s))+.0012*np.sin(2*PI*6*s+5*v)
 elif k=='twist':
  z=.0033*np.sin(2*PI*13*s+4*v)+.0019*np.sin(2*PI*7*s-3*v+.9*np.cos(v))
 else:
  z=.0038*np.sin(2*PI*11*s+2*np.sin(v))+.0014*np.sin(2*PI*19*s-3*v)
 return z
def basis(f):return np.stack(((1-f)**3/6,(3*f**3-6*f*f+4)/6,(-3*f**3+3*f*f+3*f+1)/6,f**3/6),-1)
def spline(C,s,v):
 # Direct 16-control convex cardinal B-spline; edge clamp, periodic angular index.
 x=s*(len(C)-1);y=v*C.shape[1]/(2*PI);i=np.floor(x).astype(int);j=np.floor(y).astype(int);B=basis(x-i);D=basis(y-j)
 z=np.zeros_like(s)
 for m in range(4):
  for n in range(4):z+=B[...,m]*D[...,n]*C[np.clip(i+m-1,0,len(C)-1),(j+n-1)%C.shape[1]]
 return z
def reference(C,s,v,t,k,alt=False):
 u,us,uv,A=chart(s,v,t,k)
 z=A*spline(C,u,v)
 if alt: # independently authored wrinkle births, not registered transport
  z=z+A*.004*np.sin(2*PI*(19*s+3*v))*np.sin(PI*t)**2
 return z
def frame(s,b,tw):
 ph=b*(s-.5);p=np.stack([L*(1-np.cos(ph))/b,np.zeros_like(s),L*np.sin(ph)/b],-1)
 X=np.stack([np.cos(ph),np.zeros_like(s),-np.sin(ph)],-1);T=np.stack([np.sin(ph),np.zeros_like(s),np.cos(ph)],-1);Y=np.cross(T,X)
 a=tw*s
 X1=X*np.cos(a)[...,None]+Y*np.sin(a)[...,None];Y1=-X*np.sin(a)[...,None]+Y*np.cos(a)[...,None]
 return p,np.stack([X1,Y1,T],-1)
def surface(s,v,t,k,fun):
 b,tw,_=params(t,k);p,M=frame(s,b,tw);h=R+fun(s,v,t)
 return p+h[...,None]*(M[...,0]*np.cos(v)[...,None]+M[...,1]*np.sin(v)[...,None])
def sample(s,v,t,k,fun):
 P=surface(s,v,t,k,fun);d=2e-6
 Ns=(surface(s+d,v,t,k,fun)-surface(s-d,v,t,k,fun))/(2*d)
 Nv=(surface(s,v+d,t,k,fun)-surface(s,v-d,t,k,fun))/(2*d)
 return P,unit(np.cross(Nv,Ns))
def skin(s,v,t,k,h,method,Nrest=None):
 # Actual shader rigid blend model (weights quantized as independent 16-bit truncations).
 q=np.linspace(0,1,7);b,tw,_=params(t,k);C,M=frame(q,b,tw);trans=C-np.einsum('nij,nj->ni',M,np.stack([np.zeros(len(q)),np.zeros(len(q)),L*(q-.5)],-1))
 x=s[...,None]*6-np.arange(-1,8);u=abs(x);w=np.where(u<1,2/3-u*u+.5*u**3,np.where(u<2,(2-u)**3/6,0));W=np.zeros(s.shape+(7,))
 for i in range(-1,8):W[...,np.clip(i,0,6)]+=w[...,i+1]
 W=np.floor(np.clip(W,0,1)*65535)/65535
 P=np.stack([(R+h)*np.cos(v),(R+h)*np.sin(v),L*(s-.5)],-1)
 A=np.einsum('...j,jkl->...kl',W,M);T=np.einsum('...j,jk->...k',W,trans)
 if method=='LBS':O=np.einsum('...ij,...j->...i',A,P)+T
 else:
  Q=Rotation.from_matrix(M).as_quat()
  for i in range(1,len(Q)):
   if Q[i]@Q[i-1]<0:Q[i]*=-1
  D=.5*qmul(np.c_[trans,np.zeros(len(q))],Q);qr=W@Q;qd=W@D;n=np.linalg.norm(qr,axis=-1,keepdims=True);qr/=n;qd/=n
  tvec=2*qmul(qd,qcon(qr))[...,:3];Rot=Rotation.from_quat(qr.reshape(-1,4)).as_matrix().reshape(s.shape+(3,3));A=Rot*np.sum(W,axis=-1)[...,None,None];O=np.einsum('...ij,...j->...i',A,P)+tvec
 if Nrest is None:return O
 N=unit(np.linalg.solve(np.swapaxes(A,-1,-2),Nrest[...,None])[...,0]);return O,N
def fit_grid(C,k,ns,nt,T,alt):
 s,v=np.meshgrid(np.linspace(0,1,ns),np.arange(nt)*2*PI/nt,indexing='ij')
 return np.array([reference(C,s,v,t,k,alt).ravel() for t in T])
def interp_grid(Z,s,v):
 # high quality cubic interpolating stored scalar maps; pad periodic theta to avoid seam.
 X=np.pad(Z,((3,3),(3,3)),mode='wrap');X[:3,:]=X[3:4,:];X[-3:,:]=X[-4:-3,:]
 return map_coordinates(X,np.array([np.clip(s,0,1)*(len(Z)-1)+3,(v%(2*PI))*Z.shape[1]/(2*PI)+3]),order=3,mode='nearest')
def errors(P,N,Q,M):
 e=np.linalg.norm(P-Q,axis=-1);a=np.degrees(np.arccos(np.clip(np.sum(N*M,axis=-1),-1,1)))
 return dict(pos_rms=float(np.sqrt(np.mean(e*e))),pos_max=float(e.max()),normal_p95=float(np.percentile(a,95)),normal_max=float(a.max()))
def mesh(ns,nt):
 s,v=np.meshgrid(np.linspace(0,1,ns),np.arange(nt)*2*PI/nt,indexing='ij');F=[]
 for i in range(ns-1):
  for j in range(nt):
   a=i*nt+j;b=i*nt+(j+1)%nt;c=(i+1)*nt+(j+1)%nt;d=(i+1)*nt+j;F.extend([[a,c,b],[a,d,c]])
 return s,v,np.array(F)
def main():
 s,v,F=mesh(97,64);T=np.linspace(0,1,65);held=(np.arange(16)+.45)/16
 for k in ('bend','cross','twist','static','alternate'):
  alt=k=='alternate';C=coeff(k);Cq=C.astype(np.float16).astype(float)
  rfun=lambda s,v,t:reference(C,s,v,t,k,alt)
  cfun=lambda s,v,t:reference(Cq,s,v,t,k,False)
  cscale=float(abs(Cq-C).max());bound=float(abs(Cq).max());d1=np.max(abs(np.diff(Cq,axis=0)))*(len(Cq)-1)
  print(json.dumps(dict(type='guard',k=k,warp_min=1-.19*PI,max_r=R+bound,body_clear=R-bound-BODY,arc_margin=1-2*(R+bound)/L,quant_bound=cscale,derivative_u_bound=d1,bytes=Cq.size*2+16,tri=len(F),vertices=s.size)),flush=True)
  # Oracle pose-specific coefficients from held out full truth on comparison grids. Same or other storage budgets.
  modes={}
  for rank,ns,nt in [(1,65,48),(2,33,48),(4,33,24),(8,33,12),(4,65,48),(8,65,48)]:
   Y=fit_grid(C,k,ns,nt,T,alt);_,_,V=np.linalg.svd(Y,full_matrices=False);V=V[:rank]
   Vq=V.astype(np.float16).astype(float);modes[(rank,ns,nt)]=Vq
  for t in held:
   P,N=sample(s,v,t,k,rfun)
   baseline={'transport':cfun,'static_mid':lambda x,y,z:rfun(x,y,.5),'normal_only':lambda x,y,z:np.zeros_like(x)}
   # Dense independent scalar displacement key blend, typical pose-space interpolation.
   for nkey in (2,5,9):
    x=t*(nkey-1);j=int(x);a=x-j
    baseline['key'+str(nkey)]=lambda x,y,z,j=j,a=a,nkey=nkey:(1-a)*rfun(x,y,j/(nkey-1))+a*rfun(x,y,(j+1)/(nkey-1))
   for (rank,ns,nt),V in modes.items():
    target=fit_grid(C,k,ns,nt,[t],alt)[0]
    c=np.linalg.lstsq(V.T,target,rcond=None)[0];Z=(c@V).reshape(ns,nt)
    baseline[f'pod{rank}_{ns}_{nt}']=lambda x,y,z,Z=Z:interp_grid(Z,x,y)
   records=[]
   for lab,fun in baseline.items():
    Q,M=sample(s,v,t,k,fun)
    if lab=='normal_only':M=N # overly strong exact reference normal-only upper bound
    if lab=='transport':
     assert np.max(abs(Q-P))<=cscale*1.1 or alt
    rec=errors(P,N,Q,M);print(json.dumps(dict(type='metric',k=k,t=t,method=lab,**rec)),flush=True)
    if lab in ('transport','static_mid','normal_only','key5','pod2_33_48','pod4_65_48'):records.append((lab,Q,M))
   # Native skin with no wrinkles, fixed rest detail, pose-specific ideal authored morph ORACLE.
   for method in ('LBS','DQ'):
    for detail,fun in [('fixed',lambda x,y,z:rfun(x,y,.5)),('oracle',rfun),('flat',lambda x,y,z:np.zeros_like(x))]:
     d=2e-6;h=fun(s,v,t);hs=(fun(s+d,v,t)-fun(s-d,v,t))/(2*d);hv=(fun(s,v+d,t)-fun(s,v-d,t))/(2*d);n0=unit(np.stack([np.cos(v)+hv*np.sin(v)/(R+h),np.sin(v)-hv*np.cos(v)/(R+h),-hs/L],-1))
     Q,M=skin(s,v,t,k,h,method,n0)
     print(json.dumps(dict(type='metric',k=k,t=t,method=method+'_'+detail,**errors(P,N,Q,M))),flush=True)
     if method=='DQ' and detail in ('fixed','oracle'):records.append((method+'_'+detail,Q,M))
   if t in held[::5]:
    for i,angle in enumerate([0,.95,1.85]):
     ctr=P.reshape(-1,3).mean(0);eye=ctr+np.array([.95*np.cos(angle),.95*np.sin(angle),.18]);Z=unit(ctr-eye);X=unit(np.cross(Z,[0,0,1]));Y=np.cross(X,Z);B=np.stack([X,Y,Z],1)
     with open(f'{k}.{t:.4f}.{i}.txt','w')as f:
      f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
      for lab,Q,M in [('ref',P,N)]+records:
       f.write(f'{lab} {s.size} {len(F)}\n');np.savetxt(f,np.concatenate([Q.reshape(-1,3),M.reshape(-1,3)],1),fmt='%.10g');np.savetxt(f,F,fmt='%d')
if __name__=='__main__':main()

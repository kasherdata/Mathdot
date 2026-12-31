"""Generate deterministic procedural material RGBA16F mip chains and independent query references."""
from closure import *
import json,sys
from pathlib import Path
SIZE=128; LEVELS=8
NAMES=['binary','correlated','anticorrelated','smooth','dark','nearwhite','white']
TEX=['base','U','m','T','c']
def floorhalf(x):
 h=x.astype(np.float16);return np.where(h.astype(float)>x,np.nextafter(h,np.float16(0)),h).astype(np.float16)
def maps():
 y,x=np.mgrid[:SIZE,:SIZE]/SIZE;f=.5+.5*np.sin(2*PI*(x*9+y*7)+1.3*np.sin(2*PI*y*3));g=.5+.5*np.cos(2*PI*(y*11-x*3))
 h=(f+.37*g)/1.37
 out=[]
 for name in NAMES:
  r=h.copy()
  if name=='binary':
   r=(h>.5).astype(float);c=np.where(r[...,None]>.5,[.95,.65,.35],[.05,.2,.45])
  elif name=='correlated':c=np.clip(.1+r[...,None]*np.array([.9,.3,.5])+.04*(g[...,None]-.5),0,1)
  elif name=='anticorrelated':c=np.clip(.95-r[...,None]*np.array([.9,.4,.6])+.04*(g[...,None]-.5),0,1)
  elif name=='smooth':
   r=.35+.02*r;c=.35+.01*np.stack([f,g,h],axis=-1)
  elif name=='dark':c=.015+.09*np.stack([f,g,h],axis=-1)
  elif name=='nearwhite':c=.99+.01*np.stack([f,g,h],axis=-1)
  else:c=np.ones((SIZE,SIZE,3))
  out.append((r,c))
 return out
def components(r,c):
 A=1/(1+AL*r);B=r*A
 m=c*B[...,None]
 E=1-D*B
 T=(c*c)*E[...,None]/(1-c*(1-E[...,None]))*B[...,None]/D
 return {'base':np.concatenate([c,r[...,None]],axis=-1),'U':c*(A-B)[...,None],'m':m,'T':T,'c':c}
def mip(a):
 return a.reshape(a.shape[0]//2,2,a.shape[1]//2,2,a.shape[-1]).mean((1,3))
def pack(a,name):
 if name in ['U','m','T']:P=floorhalf(a)
 else:P=a.astype(np.float16)
 if P.shape[-1]==3:P=np.concatenate([P,np.zeros((*P.shape[:-1],1),np.float16)],axis=-1)
 return P
def build():
 allmaps=maps();raw={n:[] for n in TEX};exact={n:[] for n in TEX};packed={n:[] for n in TEX};gates=[]
 for r,c in allmaps:
  C=components(r,c);m=C['m'];dm=m.max((0,1))-m.min((0,1));y=1-c;dy=y.max((0,1))-y.min((0,1));b=m.max((0,1));a=m.min((0,1))
  g=lambda x:x/(D*(1-D*x))
  # For any positive convex footprint of original material texels:
  # E[T]−T(E[c],E[m]) = -(cov(y,g(m))+ E[y]*(E[g(m)]−g(E[m]))).
  # covariance bound range(y)*range(g)/4, Jensen gap g''max*range(m)^2/8.
  err=(dy*(g(b)-g(a))/4+y.max((0,1))*(2/(1-D*b)**3)*dm*dm/8)*AL*AL/PI
  gate=float(np.max(err));gates.append(gate)
  for name in TEX:
   A=C[name];M=[];P=[]
   for k in range(LEVELS):
    M.append(A.copy());P.append(pack(A,name))
    if k<LEVELS-1:A=mip(A)
   exact[name].append(M);packed[name].append(P)
   raw[name].append(b''.join(x.astype('<f2').tobytes() for x in P))
 return raw,exact,packed,gates
def sample(levels,uv,lod,quant='none'):
 n0=int(np.floor(np.clip(lod,0,LEVELS-1)));n1=min(n0+1,LEVELS-1);t=np.clip(lod,0,LEVELS-1)-n0
 def qt(x):
  if quant=='nearest':return np.round(x*256)/256
  if quant=='floor':return np.floor(x*256)/256
  if quant=='ceil':return np.ceil(x*256)/256
  return x
 def bil(A):
  n=len(A);p=(uv%1)*n-.5;i=np.floor(p).astype(int);w=qt(p-i);i%=n;j=(i+1)%n
  return (1-w[1])*((1-w[0])*A[i[1],i[0]].astype(float)+w[0]*A[i[1],j[0]].astype(float))+w[1]*((1-w[0])*A[j[1],i[0]].astype(float)+w[0]*A[j[1],j[0]].astype(float))
 t=qt(t);return (1-t)*bil(levels[n0])+t*bil(levels[n1])
def angular_model(V,L,hfn):
 S=np.dot(V,L)-V[1]*L[1]
 if S>0:S/=max(V[1],L[1],1e-7)
 return S,hfn(L[1]),hfn(V[1])
def K(c,m):return m*(c-D*m)/(D*(1-D*m))
def evaluate_sample(C,V,L,furnace,valid,gate,physical):
 hfn=h_exact if physical else h_pub
 S,hi,ho=angular_model(V,L,hfn)
 b=C['base'];u=C['U'][:3];m=C['m'][:3];t=C['T'][:3];c=C['c'][:3]
 if furnace:
  hm=D if physical else AL-2*(.0571085289/6+.491881867/12-.332181442/20+.0714429953/30)
  sm=AL-ho;m0=b[:3]*b[3]/(1+AL*b[3])
  return np.array([np.r_[u+m*(1+sm)+t*ho*hm,1 if valid else -1],np.r_[np.maximum(c-AL*m,0)+m*sm+K(c,m)*ho*hm,1 if gate else 0],
      np.r_[b[:3]-AL*m0+m0*sm+K(b[:3],m0)*ho*hm,0],np.zeros(4)])
 H=hi*ho;m0=b[:3]*b[3]/(1+AL*b[3]);mu=L[1]/PI
 full=(u+m*(1+S)+t*H)*mu;six=(np.maximum(c-AL*m,0)+m*S+K(c,m)*H)*mu
 ordinary=(b[:3]-AL*m0+m0*S+K(b[:3],m0)*H)*mu
 fd90=b[3]*(1+np.dot(V,L))-.5
 native=b[:3]*(1+fd90*(1-V[1])**5)*(1+fd90*(1-L[1])**5)*mu
 return np.array([np.r_[full if valid else ordinary,1 if valid else -1],np.r_[six if valid and gate else ordinary,1 if valid and gate else 0],np.r_[ordinary,0],np.r_[native,0]])
def run():
 raw,exact,packed,gates=build()
 Q=[];E=[];R=[];T=[];groups=[];rng=np.random.default_rng(337)
 for j,name in enumerate(NAMES):
  print('material gate bound',name,gates[j],'admit',gates[j]<=.001,flush=True)
  for lod in [0.,.4,1.2,2.5,4.1,6.5,7.]:
   for i in range(64):
    t=i/64*2*PI
    uv=np.array([.44+.63*np.sin(.45*t+.1),.32+.71*np.cos(.51*t+.24)])
    V=direction(np.array(.04+.91*(.5+.5*np.sin(t+.2))),np.array(.6+t*.8))
    L=direction(np.array(.03+.94*(.5+.5*np.cos(t*.9))),np.array(t*.6))
    Q.append([np.r_[uv,j,lod],np.r_[V,1],np.r_[L,1 if gates[j]<=.001 else 0]]);groups.append((name,lod,'moving'))
  # random UV and LOD including wrapped seams and near-grazing
  for i in range(256):
   uv=rng.uniform(-2,3,2);lod=rng.uniform(0,7);V=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)));L=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)))
   Q.append([np.r_[uv,j,lod],np.r_[V,0 if i%29==0 else 1],np.r_[L,1 if gates[j]<=.001 else 0]]);groups.append((name,-1,'random'))
 # white furnace, white source only; normal invalid controls are explicit flags, not rendering actual mixed microgeometry here.
 j=NAMES.index('white')
 for i in range(512):
  uv=rng.uniform(-2,3,2);lod=rng.uniform(0,7);V=direction(np.array((i%64)/63),np.array(.7));L=np.array([0.,1.,0.])
  Q.append([np.r_[uv,j,lod],np.r_[V,1],np.r_[L,-1]]);groups.append(('white',-2,'furnace'))
 Q=np.array(Q,dtype=np.float32)
 for q in Q:
  uv=q[0,:2].astype(float);j=int(q[0,2]);lod=float(q[0,3]);V=q[1,:3].astype(float);L=q[2,:3].astype(float);valid=q[1,3]>.5;furnace=q[2,3]<-.5;gate=abs(q[2,3])>.5
  ref=evaluate_sample({n:sample(exact[n][j],uv,lod) for n in TEX},V,L,furnace,valid,gate,True)
  A=evaluate_sample({n:sample(packed[n][j],uv,lod) for n in TEX},V,L,furnace,valid,gate,False)
  alternatives=[evaluate_sample({n:sample(packed[n][j],uv,lod,method) for n in TEX},V,L,furnace,valid,gate,False) for method in ['nearest','floor','ceil']]
  # Engineering tolerance for sampled FP16 precision. Not a proof arbitrary hardware rounds this way.
  allowance=2*np.max(abs(np.array(alternatives)-A),axis=0)+.00010
  allowance[:,3]=0
  E.append(A);R.append(ref);T.append(allowance)
 E,R,T=np.array(E),np.array(R),np.array(T);grp=np.array(groups,dtype=object)
 print('total',len(Q),'normal refusal',np.sum(E[:,0,3]<0),'compact admitted',np.sum(E[:,1,3]>0),'max sampler allowance',np.max(T[:,:,:3]),flush=True)
 for name in NAMES:
  for lod in [0.,.4,1.2,2.5,4.1,6.5,7.,-1]:
   ids=np.array([x[0]==name and x[1]==lod for x in groups])&(E[:,0,3]>0)
   if not ids.any():continue
   ref=R[ids,0,:3];p=E[ids,:,:3];n=lambda a,b:np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-30)
   err=[n(p[:,k],ref) for k in range(4)]
   times=[n(np.diff(p[:,k],axis=0),np.diff(ref,axis=0)) for k in range(4)] if lod>=0 else []
   print('profile',name,lod,'relative',err,'motion',times,'max full abs',np.max(abs(p[:,0]-ref)),flush=True)
 ids=grp[:,2]=='furnace'
 print('white furnace',np.sum(ids),'full min/max',np.min(E[ids,0,:3]),np.max(E[ids,0,:3]),'compact',np.min(E[ids,1,:3]),np.max(E[ids,1,:3]),flush=True)
 print('max reported texture bytes',sum(sum(len(x) for x in v) for v in raw.values()),flush=True)
 if '--write' in sys.argv:
  for n in TEX:Path(n+'.bin').write_bytes(b''.join(raw[n]))
  Q.astype('<f4').tofile('queries.bin');E.astype('<f4').tofile('expected.bin');R.astype('<f4').tofile('reference.bin');T.astype('<f4').tofile('tolerance.bin')
  Path('header.json').write_text(json.dumps({'count':len(Q),'size':SIZE,'layers':len(NAMES),'levels':LEVELS,'gates':gates,'names':NAMES,'groups':[list(x) for x in groups]}))
if __name__=='__main__':run()

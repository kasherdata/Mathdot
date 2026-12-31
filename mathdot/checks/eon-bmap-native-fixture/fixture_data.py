"""Regenerate actual native BC7 payload or use archived exact bytes; create device readback fixture."""
from bc7 import *
import hashlib,base64
NAMES2=['original','binary_boundary','smooth_control']
COLORS=[(1.,1.,1.),(.98,.99,.995),(.85,.85,.85),(.6,.3,.1),(.12,.08,.04)]
BSCALE=1/(1+AL)
def get_maps():
 R=maps()[-1][0] # original archived uniform_color.py source
 y,x=np.mgrid[:SIZE,:SIZE]/SIZE
 boundary=((np.sin(2*PI*(x*3+y*2))+.25*np.sin(2*PI*y*7))>0).astype(float)
 smooth=.35+.025*np.sin(2*PI*x*5)*np.cos(2*PI*y*3)
 return [R,boundary,smooth]
def mips(A):
 M=[A.copy()]
 for k in range(1,LEVELS):M.append(mip(M[-1]))
 return M
def inputs():
 raw={};ideal={}
 for j,r in enumerate(get_maps()):
  A=r/(1+AL*r);ideal[j,'r']=mips(r[...,None]);ideal[j,'B']=mips(A[...,None])
  for n,X in [('r',r),('B',A/BSCALE)]:
   for k,M in enumerate(mips(np.repeat(X[...,None],3,axis=-1))):raw[f'{j}-{n}-{k}']=to_rgba(M,np.ones(3))
 return raw,ideal
def native(engine):
 raw,ideal=inputs()
 with tempfile.TemporaryDirectory() as d:
  root=Path(d);(root/'project.godot').write_text('[application]\nconfig/name="One map native BC7 fixture"\n')
  shutil.copyfile(Path(__file__).with_name('codec.gd'),root/'codec.gd')
  D,bits=encode_pass(root,raw,engine,'scalar')
 out={n:b''.join(bits[f'{j}-{n}-{k}'] for j in range(len(NAMES2)) for k in range(LEVELS)) for n in ['r','B']}
 return out
def decode(payload):
 result={}
 for n,data in payload.items():
  offset=0
  for j in range(len(NAMES2)):
   levels=[]
   for k in range(LEVELS):
    size=SIZE>>k;p=max(size,4);count=(p//4)**2*16
    b=data[offset:offset+count];offset+=count
    levels.append(dds_decode(b,p)[:size,:size,:1].astype(float)/255)
   result[j,n]=levels
  assert offset==len(data)
 return result
def read_archive():
 return {n:base64.b64decode(Path(n+'.b64').read_text()) for n in ['r','B']}
def h_p(mu):return h_pub(mu)
def eval_single(B,c,V,L,furnace,physical=False):
 hfn=h_exact if physical else h_p
 m=c*B;ho=hfn(V[1]);T=m/D if np.all(c==1) else K(c,m)
 if furnace:
  hm=D if physical else AL-2*(.0571085289/6+.491881867/12-.332181442/20+.0714429953/30)
  return c-m*ho+T*ho*hm
 S,hi,ho=angular_model(V,L,hfn)
 return (c+m*(S-AL)+T*hi*ho)*L[1]/PI
def K(c,m):return m*(c-D*m)/(D*(1-D*m))
def angular_model(V,L,hfn):
 S=np.dot(V,L)-V[1]*L[1]
 if S>0:S/=max(V[1],L[1],1e-7)
 return S,hfn(L[1]),hfn(V[1])
def reference(B,T,c,V,L,furnace):
 m=c*B;ho=h_exact(V[1])
 if furnace:return c-m*ho+T*ho*D
 S,hi,ho=angular_model(V,L,h_exact)
 return (c+m*(S-AL)+T*hi*ho)*L[1]/PI
def gate_bound(r,c):
 B=r/(1+AL*r);mmax=c*B.max();mmin=c*B.min()
 return float(np.max((1-c)*2/(1-D*mmax)**3*(mmax-mmin)**2/8)*AL*AL/PI)
def model(Dc,j,uv,lod,c,V,L,furnace,ok,quant='none'):
 r=sample(Dc[j,'r'],uv,lod,quant)[0];B=sample(Dc[j,'B'],uv,lod,quant)[0]*BSCALE
 a=eval_single(r/(1+AL*r),c,V,L,furnace);b=eval_single(B,c,V,L,furnace)
 return np.array([np.r_[a,0],np.r_[b if ok else a,1 if ok else 0],np.r_[b,0]])
def run(payload,write=False,emit=False):
 _,ideal=inputs();Dc=decode(payload);Q=[];groups=[];rng=np.random.default_rng(983)
 for n,bytes_ in payload.items():print('payload',n,len(bytes_),hashlib.sha256(bytes_).hexdigest(),flush=True)
 TM={};bounds={}
 for j,r in enumerate(get_maps()):
  for k,color in enumerate(COLORS):
   c=np.array(color);TM[j,k]=mips(components(r,np.broadcast_to(c,(SIZE,SIZE,3)))['T']);bound=gate_bound(r,c);bounds[j,k]=bound
   print('author',NAMES2[j],k,'compact bound',bound,flush=True)
   for lod in [0.,.3,1.1,2.5,4.1,6.5,7.]:
    for i in range(48):
     t=i/48*2*PI;uv=np.array([.44+.63*np.sin(.45*t+.1),.32+.71*np.cos(.51*t+.24)])
     V=direction(np.array(.04+.91*(.5+.5*np.sin(t+.2))),np.array(.6+t*.8));L=direction(np.array(.03+.94*(.5+.5*np.cos(t*.9))),np.array(t*.6))
     Q.append([np.r_[uv,j,lod],np.r_[V,1],np.r_[L,0],np.r_[c,1 if bound<=.001 else 0]]);groups.append((j,k,lod,'move'))
   for i in range(96):
    uv=rng.uniform(-2,3,2);lod=rng.uniform(0,7);V=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)));L=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)))
    # Independent authored provenance and stricter .0001 budget controls, no fake uniform mixing.
    valid=i%23!=0
    tol=.0001 if i%5==0 else .001
    Q.append([np.r_[uv,j,lod],np.r_[V,1 if valid else 0],np.r_[L,0],np.r_[c,1 if bound<=tol else 0]]);groups.append((j,k,-1,'random'))
 # 768 white furnace queries, all maps.
 for j in range(len(NAMES2)):
  for i in range(256):
   uv=rng.uniform(-2,3,2);lod=rng.uniform(0,7);V=direction(np.array((i%64)/63),np.array(.7));L=np.array([0.,1.,0.])
   Q.append([np.r_[uv,j,lod],np.r_[V,1],np.r_[L,1],np.r_[np.ones(3),1]]);groups.append((j,0,-2,'furnace'))
 Q=np.array(Q,dtype=np.float32);E=[];T=[];R=[];approx=[]
 for q,g in zip(Q,groups):
  j,k,_,_=g;uv=q[0,:2].astype(float);lod=float(q[0,3]);V=q[1,:3].astype(float);L=q[2,:3].astype(float);c=q[3,:3].astype(float);ok=q[1,3]>.5 and q[3,3]>.5;furnace=q[2,3]>.5
  B=sample(ideal[j,'B'],uv,lod)[0];t=sample(TM[j,k],uv,lod)
  ref=reference(B,t,c,V,L,furnace)
  # C quantized to float32 query; T was generated from authored color double, <1e-7 effect.
  exactB=eval_single(B,c,V,L,furnace,True)
  A=model(Dc,j,uv,lod,c,V,L,furnace,ok)
  alternatives=[model(Dc,j,uv,lod,c,V,L,furnace,ok,method) for method in ['nearest','floor','ceil']]
  allow=2*np.max(abs(np.array(alternatives)-A),axis=0)+.00012;allow[:,3]=0
  E.append(A);T.append(allow);R.append(ref);approx.append(exactB)
 E,T,R,approx=map(np.array,(E,T,R,approx));G=np.array(groups,dtype=object)
 print('rows',len(Q),'accepted',np.count_nonzero(E[:,1,3]>0),'refused',np.count_nonzero(E[:,1,3]==0),'sampler allowance max',T.max(),flush=True)
 ids=G[:,3]=='furnace';print('FURNACE',ids.sum(),'raw/b/diag mins',E[ids,:,:3].min((0,2)),'max',E[ids,:,:3].max((0,2)),flush=True)
 for j,n in enumerate(NAMES2):
  for k,c in enumerate(COLORS):
   for lod in [0.,.3,1.1,2.5,4.1,6.5,7.,-1]:
    ids=np.array([a==j and b==k and d==lod for a,b,d,_ in groups])&(E[:,1,3]>0)
    if not ids.any():continue
    ref=R[ids];p=E[ids,:,:3];nrm=lambda a,b:np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-30)
    errs=[nrm(p[:,i],ref) for i in range(2)]
    temporal=[nrm(np.diff(p[:,i],axis=0),np.diff(ref,axis=0)) for i in range(2)] if lod>=0 else []
    print('PROFILE',n,k,lod,'raw/B',','.join('%.7g'%x for x in errs),'motion',','.join('%.7g'%x for x in temporal),'ideal B err','%.7g'%nrm(approx[ids],ref),flush=True)
 # Label actual mixed-pigment and varying-normal proof refusal separate, not fabricated through GPU proxy.
 # Use same projected ray sets, exact arithmetic local normal.
 uv=qmc.Sobol(4,scramble=True,seed=5).random_base2(12);V=direction(uv[:,0],uv[:,1]*2*PI);L=direction(uv[:,2],uv[:,3]*2*PI)
 rho1=np.array([.95,.72,.4]);rho2=np.array([.05,.22,.7]);r1=.95;r2=.05;B=.5*(r1/(1+AL*r1)+r2/(1+AL*r2));c=.5*(rho1+rho2)
 Rneg=.5*(eon_direct(V,L,r1,rho1)+eon_direct(V,L,r2,rho2))*L[:,1,None];p=evaluate(coef(B/(1-AL*B),c),basis(V,L))*L[:,1,None]
 print('NEGATIVE mixed pigment exact mixture vs single material',norm(p,Rneg))
 for deg in [2,5,15]:
  theta=np.deg2rad(deg);c=np.array([.85,.85,.85]);p=evaluate(coef(B/(1-AL*B),c),basis(V,L))*L[:,1,None];rr=np.zeros_like(p)
  for s,r in [(1,r1),(-1,r2)]:
   a=theta*s;co=np.cos(a);si=np.sin(a)
   rot=lambda d:np.column_stack([co*d[:,0]-si*d[:,1],si*d[:,0]+co*d[:,1],d[:,2]])
   v=rot(V);l=rot(L);ok=(v[:,1]>0)&(l[:,1]>0)
   rr[ok]+=.5*evaluate(coef(r,c),basis(v[ok],l[ok]))*l[ok,1,None]
  print('NEGATIVE mixed normal',deg,'relative',norm(p,rr))
 if write:
  for n,b in payload.items():Path(n+'.bc7').write_bytes(b)
  Q.astype('<f4').tofile('queries.bin');E.astype('<f4').tofile('expected.bin');T.astype('<f4').tofile('tolerance.bin');R.astype('<f4').tofile('reference.bin')
  Path('header.json').write_text(json.dumps({'names':NAMES2,'colors':COLORS,'groups':groups,'size':SIZE,'levels':LEVELS,'count':len(Q),'accepted':int(np.count_nonzero(E[:,1,3]>0)),'hashes':{n:hashlib.sha256(b).hexdigest() for n,b in payload.items()}}))
 if emit:
  for n,b in payload.items():print('BLOB',n,base64.b64encode(b).decode(),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--godot',default='godot');p.add_argument('--archived',action='store_true');p.add_argument('--write',action='store_true');p.add_argument('--emit',action='store_true');a=p.parse_args();run(read_archive() if a.archived else native(a.godot),a.write,a.emit)

from pathlib import Path
import numpy as np,ctypes as C,io,struct,json,hashlib,math,time,sys,zipfile
from PIL import Image
from prepare import lin
ROOT=Path(__file__).parent
LABELS=['godot','standard-perceptual','standard-rgb','mode1-rgb','mode6-rgb','mode1-perceptual','mode6-perceptual','derivative-rgb','derivative-mode1','derivative-mode6']
lib=C.CDLL(str(ROOT/'wrapper.so'));lib.encode.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int];lib.encode.restype=C.c_int
lib.decode.argtypes=[C.c_void_p,C.c_int,C.c_void_p];lib.decode.restype=C.c_int
def pad_size(n):return max(4,n)**2
def independent_decode(b,n):
 p=max(n,4);buf=io.BytesIO();Image.fromarray(np.zeros((p,p,4),np.uint8)).save(buf,format='DDS',pixel_format='DXT5');h=bytearray(buf.getvalue()[:128]);h[84:88]=b'DX10';struct.pack_into('<I',h,12,p);struct.pack_into('<I',h,16,p);struct.pack_into('<I',h,20,len(b));h=bytes(h)+struct.pack('<5I',98,3,0,1,0)
 return np.asarray(Image.open(io.BytesIO(h+b)).convert('RGBA'))[:n,:n].copy()
def decode(b,n):
 z=np.zeros((n,n,4),np.uint8);raw=np.frombuffer(b,np.uint8);assert lib.decode(raw.ctypes.data,n,z.ctypes.data)==0
 x=independent_decode(b,n);assert np.array_equal(x,z),('decoder discrepancy',n,np.max(np.abs(x.astype(int)-z.astype(int))))
 return z
def encode(a,mode):
 n=len(a);a=np.ascontiguousarray(a);o=np.zeros(pad_size(n),np.uint8);t=time.perf_counter();ret=lib.encode(a.ctypes.data,n,o.ctypes.data,mode);assert ret==len(o);return o.tobytes(),time.perf_counter()-t
def k(x):
 a=abs(x)
 if a<=1:return (2/3)-a*a+.5*a*a*a
 if a<=2:return (2-a)**3/6
 return 0.0
def corr(dy,dx):return {(y,x):k(y-dy)*k(x-dx) for y in range(-3,4) for x in range(-3,4) if k(y-dy)*k(x-dx)!=0}
def kernel(point=.2,filt=1.,motion=.0,dy=-.21,dx=.37):
 a=corr(0,0);b=corr(dy,dx);c=corr(-dy,-dx)
 return {i:point*float(i==(0,0))+filt*a.get(i,0)+motion*(2*a.get(i,0)-b.get(i,0)-c.get(i,0)) for i in set(a)|set(b)|set(c)|{(0,0)}}
def qvalue(e,ks):
 return sum(w*float(np.sum(e*np.roll(e,(-y,-x),axis=(0,1)))) for (y,x),w in ks.items())
def local_matrix(n,ys,xs,ks):
 y,x=np.meshgrid(ys,xs,indexing='ij');ys=y.ravel();xs=x.ravel();A=np.zeros((len(ys),len(ys)))
 for (dy,dx),w in ks.items():
  A+=w*(((ys[None,:]-ys[:,None]-dy)%n==0)&((xs[None,:]-xs[:,None]-dx)%n==0))
 return A
def local_grad(e,ys,xs,ks):
 n=len(e);g=np.zeros((len(ys),len(xs),3))
 for (dy,dx),w in ks.items():g+=w*e[np.ix_((ys+dy)%n,(xs+dx)%n)]
 return g.reshape(-1,3)
def f_interp(e,u,v):
 n=len(e);ix=np.floor(u).astype(int);iy=np.floor(v).astype(int);x=(u-ix)[...,None];y=(v-iy)[...,None]
 return (1-y)*((1-x)*e[iy%n,ix%n]+x*e[iy%n,(ix+1)%n])+y*((1-x)*e[(iy+1)%n,ix%n]+x*e[(iy+1)%n,(ix+1)%n])
def math_audit():
 rng=np.random.default_rng(987);nodes,weights=np.polynomial.legendre.leggauss(4);maxerr=0.;deltaerr=0.;count=0
 # Independently integrate piecewise polynomial (all phase unit cells, including shifted breakpoints).
 dy,dx=-.21,.37
 def intervals(d):
  cuts=sorted(set([0.,1.,(-d)%1]));return list(zip(cuts[:-1],cuts[1:]))
 for n in [1,2,3,4,7]:
  for it in range(8):
   e=rng.normal(size=(n,n,3));Y,X=np.mgrid[:n,:n];integ=0.;mov=0.
   for ay,by in intervals(dy):
    for ax,bx in intervals(dx):
     for py,wy in zip((ay+by)/2+nodes*(by-ay)/2,weights*(by-ay)/2):
      for px,wx in zip((ax+bx)/2+nodes*(bx-ax)/2,weights*(bx-ax)/2):
       f=f_interp(e,X+px,Y+py);g=f_interp(e,X+px+dx,Y+py+dy)
       integ+=wx*wy*np.sum(f*f);mov+=wx*wy*np.sum((g-f)**2)
   for v,q in [(integ,qvalue(e,kernel(0,1,0))),(mov,qvalue(e,kernel(0,0,1)))]:maxerr=max(maxerr,abs(v-q));assert abs(v-q)<1e-9
   y0=n//2;x0=n//3;ys=np.arange(y0,min(n,y0+4));xs=np.arange(x0,min(n,x0+4));d=rng.normal(size=(len(ys),len(xs),3));e2=e.copy();e2[np.ix_(ys,xs)]+=d;ks=kernel(.2,1,.5);A=local_matrix(n,ys,xs,ks);g=local_grad(e,ys,xs,ks);dd=d.reshape(-1,3);pred=2*np.sum(dd*g)+np.sum(dd*(A@dd));truth=qvalue(e2,ks)-qvalue(e,ks);deltaerr=max(deltaerr,abs(pred-truth));assert abs(pred-truth)<1e-9
   count+=1
 return {'lattice_cases':count,'independent_piecewise_gauss_cases':count*2,'delta_cases':count,'max_quadrature_abs_error':maxerr,'max_delta_abs_error':deltaerr}
def select(err,bits,subset,valid=None):
 n=err.shape[1];w=(n+3)//4;sel=np.zeros((w,w),np.int64);e=np.empty((n,n,3))
 for by in range(w):
  for bx in range(w):
   y,x=by*4,bx*4;active=subset if valid is None else [i for i in subset if valid[i,by,bx]];assert active;z=err[active,y:y+4,x:x+4];loss=np.sum(z*z,axis=(1,2,3));i=active[int(np.argmin(loss))];sel[by,bx]=i;e[y:y+4,x:x+4]=err[i,y:y+4,x:x+4]
 return sel,e
def optimize(err,initial,initial_e,ks,valid=None):
 n=err.shape[1];w=len(initial);sel=initial.copy();e=initial_e.copy();before=qvalue(e,ks);changes=0
 for sweep in range(3):
  order=range(w*w) if sweep%2==0 else reversed(range(w*w))
  for i in order:
   by,bx=divmod(i,w);ys=np.arange(by*4,min(n,by*4+4));xs=np.arange(bx*4,min(n,bx*4+4));old=e[np.ix_(ys,xs)]
   d=(err[:,ys[0]:ys[-1]+1,xs[0]:xs[-1]+1]-old).reshape(len(err),-1,3);g=local_grad(e,ys,xs,ks);A=local_matrix(n,ys,xs,ks)
   dq=2*np.einsum('kid,id->k',d,g)+np.einsum('kid,ij,kjd->k',d,A,d)
   if valid is not None:dq[~valid[:,by,bx]]=np.inf
   best=int(np.argmin(dq))
   if dq[best]<-1e-14:sel[by,bx]=best;e[np.ix_(ys,xs)]=err[best,ys[0]:ys[-1]+1,xs[0]:xs[-1]+1];changes+=1
  assert qvalue(e,ks)<=before+1e-10
 return sel,e,{'before':before,'after':qvalue(e,ks),'changes':changes}
def assemble(bits,sel):
 return b''.join(bits[int(m)][16*i:16*i+16] for i,m in enumerate(sel.ravel()))
def mip(a,g):
 n=len(a);bits=[g];times=[0.]
 for i in range(9):
  b,t=encode(a,i);bits.append(b);times.append(t)
 dec=np.stack([decode(b,n) for b in bits])
 # BC7 mode 6 can change alpha by one even with opaque input. Opaque albedo ignores alpha;
 # separately maintain strict exact-alpha candidate routes, never use unrestricted route for cutouts.
 src=lin(a[:,:,:3]);colors=lin(dec[:,:,:,:3]);e=colors-src[None]
 w=(n+3)//4;valid=np.empty((len(bits),w,w),bool)
 for by in range(w):
  for bx in range(w):valid[:,by,bx]=np.all(dec[:,by*4:by*4+4,bx*4:bx*4+4,3]==255,axis=(1,2))
 assert np.all(np.any(valid[:7],axis=0))
 ss,se=select(e,bits,list(range(7)));allsel,alle=select(e,bits,list(range(10)))
 f,fe,fs=optimize(e,allsel,alle,kernel(.2,1,0));m,me,ms=optimize(e,allsel,alle,kernel(.2,1,.5))
 st,ste=select(e,bits,list(range(7)),valid);at,ate=select(e,bits,list(range(10)),valid)
 ft,fte,fts=optimize(e,at,ate,kernel(.2,1,0),valid);mt,mte,mts=optimize(e,at,ate,kernel(.2,1,.5),valid)
 sels={'standard-oracle':ss,'linear-oracle':allsel,'phase-opt':f,'phase-motion-opt':m,'strict-standard-oracle':st,'strict-linear-oracle':at,'strict-phase-opt':ft,'strict-phase-motion-opt':mt}
 payload=dict(zip(LABELS,bits));out=dict(zip(LABELS,colors));alpha={k:int(np.count_nonzero(dec[i,:,:,3]!=255)) for i,k in enumerate(LABELS)}
 for k,s in sels.items():
  payload[k]=assemble(bits,s);z=decode(payload[k],n);out[k]=lin(z[:,:,:3]);alpha[k]=int(np.count_nonzero(z[:,:,3]!=255))
  if k.startswith('strict-'):assert alpha[k]==0
 for key,E in [('standard-oracle',se),('linear-oracle',alle),('phase-opt',fe),('phase-motion-opt',me),('strict-standard-oracle',ste),('strict-linear-oracle',ate),('strict-phase-opt',fte),('strict-phase-motion-opt',mte)]:
  assert np.array_equal(out[key]-src,E)
 records={'n':n,'times':dict(zip(LABELS,times)),'phase_opt':fs,'motion_opt':ms,'strict_phase_opt':fts,'strict_motion_opt':mts,'alpha_changed_points':alpha,'selection':{k:{LABELS[i]:int(np.count_nonzero(s==i)) for i in range(10)} for k,s in sels.items()},'decoder_components':int(dec.size+8*n*n*4)}
 return src,out,payload,records
def sample(a,u,v):
 n=len(a);return f_interp(a,u*n-.5,v*n-.5)
def tri(ch,u,v,l):
 l=np.clip(l,0,len(ch)-1);lo=np.floor(l).astype(int);f=(l-lo)[...,None];a=np.empty(u.shape+(3,));b=a.copy()
 for k,c in enumerate(ch):
  ix=lo==k
  if np.any(ix):a[ix]=sample(c,u[ix],v[ix]);b[ix]=sample(ch[min(k+1,len(ch)-1)],u[ix],v[ix])
 return (1-f)*a+f*b
def lab(x):
 M1=np.array([[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]])
 M2=np.array([[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.428592205,.4505937099],[.0259040371,.7827717662,-.808675766]])
 return np.cbrt(x@M1.T)@M2.T
def stats(x):return {'rms':float(np.sqrt(np.mean(x*x))),'p99':float(np.percentile(np.abs(x),99)),'max':float(np.max(np.abs(x)))}
def metrics(a,b):
 d=b-a;rgb=stats(d);luma=stats(d@np.array([.2126,.7152,.0722]));ok=stats(np.linalg.norm(lab(b)-lab(a),axis=-1));return {'linear_rgb':rgb,'luma':luma,'oklab_distance':ok}
def contrast(a,b,c,d):
 return {'linear_rgb':stats((d-c)-(b-a)),'oklab_residual':stats((lab(d)-lab(c))-(lab(b)-lab(a)))}
def evaluate(ref,dec,seed):
 rng=np.random.default_rng(seed);N=8192;n=len(ref[0]);u=rng.random(N);v=rng.random(N);l=rng.uniform(0,len(ref)-1,N)
 p=(rng.integers(0,n,N)+.137)/n;q=(rng.integers(0,n,N)+.719)/n
 # Heldout motion is not the trained shift; includes LOD motion for camera distance transition.
 dx=-.19/n;dy=.43/n;dl=.17
 def an(c):return sum(tri(c,u+o/n,v+o*.42/n,l*.65) for o in np.linspace(-3.5,3.5,8))/8
 def highcontrast(c):
  return tri(c,u,v,l),tri(c,u+1/n,v,l)
 a0,at=highcontrast(ref);hc=np.linalg.norm(at-a0,axis=-1)>np.percentile(np.linalg.norm(at-a0,axis=-1),90)
 out={}
 for k,c in dec.items():
  aa=tri(ref,u,v,l);bb=tri(c,u,v,l);x,y=highcontrast(c)
  out[k]={'base_point':metrics(ref[0],c[0]),'all_points':metrics(np.concatenate([z.reshape(-1,3) for z in ref]),np.concatenate([z.reshape(-1,3) for z in c])),'random_trilinear':metrics(aa,bb),'heldout_phase':metrics(tri(ref,p,q,l),tri(c,p,q,l)),'aniso_proxy':metrics(an(ref),an(c)),'heldout_motion':contrast(aa,tri(ref,u+dx,v+dy,l+dl),bb,tri(c,u+dx,v+dy,l+dl)),'high_contrast':contrast(a0[hc],at[hc],x[hc],y[hc]) if np.any(hc) else None}
 return out
def run(name,mi):
 st=time.perf_counter();folder=ROOT/'assets'/name;raw=(folder/'source.rgba').read_bytes();godot=(folder/'godot.bc7').read_bytes();n=mi['n'];o=g=0;chain=[];dec={};payload={};levels=[];records=[]
 while n:
  a=np.frombuffer(raw[o:o+n*n*4],np.uint8).reshape(n,n,4);b=godot[g:g+pad_size(n)];s,d,p,r=mip(a,b);chain.append(s);records.append(r)
  for k,z in d.items():dec.setdefault(k,[]).append(z);payload.setdefault(k,bytearray()).extend(p[k])
  o+=n*n*4;g+=pad_size(n);n//=2
 assert o==len(raw) and g==len(godot) and all(len(b)==g for b in payload.values())
 # Actual serialized bytes, all compared routes archived, with separate source and metric data.
 result={'case':name,'meta':mi,'elapsed_seconds':time.perf_counter()-st,'bytes_per_bc7':g,'payload':{k:{'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for k,b in payload.items()},'levels':records,'metrics':evaluate(chain,dec,741+sum(ord(x) for x in name))}
 arch=ROOT/'archives';arch.mkdir(exist_ok=True);members={'source.rgba':raw,'result.json':json.dumps(result,indent=2).encode()}|{k+'.bc7':bytes(b) for k,b in payload.items()}
 z=arch/(name+'.zip')
 with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as f:
  for k,v in members.items():
   i=zipfile.ZipInfo(k,date_time=(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;f.writestr(i,v)
 with zipfile.ZipFile(z) as f:assert all(f.read(k)==v for k,v in members.items())
 (arch/(name+'.json')).write_text(json.dumps({'archive_sha256':hashlib.sha256(z.read_bytes()).hexdigest(),'archive_bytes':z.stat().st_size,'members':{k:{'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for k,v in members.items()},'result':result},indent=2))
 print(name,'bytes',g,'archive',z.stat().st_size,'time',round(result['elapsed_seconds'],3),[(k,round(v['random_trilinear']['linear_rgb']['rms'],7)) for k,v in result['metrics'].items()],flush=True)
if __name__=='__main__':
 mf=json.loads((ROOT/'manifest.json').read_text())
 audit=math_audit();(ROOT/'math-audit.json').write_text(json.dumps(audit,indent=2));print(audit,flush=True)
 for name,m in mf.items():
  if len(sys.argv)==1 or name==sys.argv[1]:run(name,m)

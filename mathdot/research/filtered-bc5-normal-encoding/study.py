from pathlib import Path
import numpy as np, ctypes as C,json,io,time,hashlib,math
from PIL import Image
ROOT=Path(__file__).parent
lib=C.CDLL(str(ROOT/'encoder.so'));lib.encode_block.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_int];lib.encode_block.restype=C.c_int

def rgb(a): return np.concatenate((a,np.zeros_like(a[:,:,:1])),axis=-1).astype(np.uint8)
def encode_std(a):
 n=len(a);p=max(n,4);a=np.pad(a,((0,p-n),(0,p-n),(0,0)),mode='edge');buf=io.BytesIO();Image.fromarray(rgb(a)).save(buf,format='DDS',pixel_format='BC5');raw=buf.getvalue();off=148 if raw[84:88]==b'DX10' else 128
 return raw[:off],raw[off:]
def decode(header,b,n):
 d=np.asarray(Image.open(io.BytesIO(header+b)).convert('RGB'))[:n,:n,:2].copy()
 return d
def norm(a):
 xy=a*(2./255.)-1.; z=np.sqrt(np.maximum(0.,1.-np.sum(xy**2,axis=-1,keepdims=True)))
 v=np.concatenate((xy,z),axis=-1);return v/np.maximum(1e-30,np.linalg.norm(v,axis=-1,keepdims=True))
def angle(x,y):return np.arccos(np.clip(np.sum(x*y,axis=-1),-1,1))*180/np.pi
def diff(a,b):return np.sum((norm(a)-norm(b))**2)
def opt_mip(a):
 n=len(a);p=max(n,4);a0=np.pad(a,((0,p-n),(0,p-n),(0,0)),mode='edge');header,std=encode_std(a)
 cand=[]; k=12;m=8; count=0
 for y in range(0,p,4):
  for x in range(0,p,4):
   s=np.ascontiguousarray(a0[y:y+4,x:x+4]);o=np.zeros((m+1,16),np.uint8);r=lib.encode_block(s.ctypes.data,o.ctypes.data,k,m);cand.append([z.tobytes() for z in o[:r]]);count+=r
 # actual Pillow decoded candidates: a shared 4 x (sum choices*4) strip, DDS header dimensions from standard encoder.
 # direct header template clone dimensions, no huge zero texture encode.
 import struct
 flat=[b for c in cand for b in c];wide=bytearray(header);struct.pack_into('<I',wide,12,4);struct.pack_into('<I',wide,16,4*len(flat));struct.pack_into('<I',wide,20,16*len(flat))
 dec=np.asarray(Image.open(io.BytesIO(bytes(wide)+b''.join(flat))).convert('RGB'))[:,:,:2].copy().reshape(4,len(flat),4,2).transpose(1,0,2,3)
 bp=p//4;opts=[];i=0
 for cs in cand:opts.append(dec[i:i+len(cs)]);i+=len(cs)
 # Actual per-pixel angular best among same candidate pool, including independent optimum.
 sel=[min(range(len(cs)),key=lambda j:diff(a0[4*(i//bp):4*(i//bp)+4,4*(i%bp):4*(i%bp)+4],opts[i][j])) for i,cs in enumerate(cand)]
 base=b''.join(c[0] for c in cand);ang=b''.join(c[j] for c,j in zip(cand,sel));cur=decode(header,ang,p)
 # Coordinate descent using actual decoded values. Every affected point and bilinear cell included on wrap; n<4 keeps point-only candidate selection.
 if n>=4:
  def sm(v,f,g):return (1-f)*(1-g)*v[:-1,:-1]+f*(1-g)*v[:-1,1:]+(1-f)*g*v[1:,:-1]+f*g*v[1:,1:]
  for sweep in range(3):
   for i in (range(len(cand)) if sweep%2==0 else reversed(range(len(cand)))):
    y=(i//bp)*4;x=(i%bp)*4
    if n==4: # single block wraps to itself; update all copies by tiled indexing
     target=a0[np.ix_(np.arange(-1,5)%n,np.arange(-1,5)%n)]
     score=lambda tile: diff(target[1:5,1:5],tile)+0.5*diff(sm(target,.5,.5),sm(tile[np.ix_(np.arange(-1,5)%4,np.arange(-1,5)%4)].astype(float),.5,.5))
    else:
     ys=np.arange(y-1,y+5)%n;xs=np.arange(x-1,x+5)%n
     target=a0[np.ix_(ys,xs)].astype(float);patch=cur[np.ix_(ys,xs)].astype(float)
     target2=sm(target,.5,.5);target3=sm(target,.2,.8)
     def score(tile):
      v=patch.copy();v[1:5,1:5]=tile
      return diff(target[1:5,1:5],tile)+0.50*diff(target2,sm(v,.5,.5))+0.25*diff(target3,sm(v,.2,.8))
    j=min(range(len(opts[i])),key=lambda j:score(opts[i][j].astype(float)))
    sel[i]=j;cur[y:y+4,x:x+4]=opts[i][j]
 filtered=b''.join(c[j] for c,j in zip(cand,sel));assert len(filtered)==len(base)==len(std)
 assert np.array_equal(cur,decode(header,filtered,p))
 return {'standard':std,'independent':base,'angular':ang,'filtered':filtered},{k:decode(header,v,n) for k,v in {'standard':std,'independent':base,'angular':ang,'filtered':filtered}.items()},count

def chain(a):
 while True:
  yield a
  if len(a)==1:return
  n=len(a)//2;a=np.rint(a.astype(float).reshape(n,2,n,2,2).mean((1,3))).astype(np.uint8)
def sample(a,u,v):
 n=len(a);x=u*n-.5;y=v*n-.5;ix=np.floor(x).astype(int);iy=np.floor(y).astype(int);fx=(x-ix)[...,None];fy=(y-iy)[...,None]
 return (1-fy)*((1-fx)*a[iy%n,ix%n]+fx*a[iy%n,(ix+1)%n])+fy*((1-fx)*a[(iy+1)%n,ix%n]+fx*a[(iy+1)%n,(ix+1)%n])
def tri(ch,u,v,l):
 l=np.clip(l,0,len(ch)-1);lo=np.floor(l).astype(int);f=(l-lo)[...,None];v0=np.empty(u.shape+(2,));v1=v0.copy()
 for k,a in enumerate(ch):
  ix=lo==k
  if np.any(ix):
   v0[ix]=sample(a,u[ix],v[ix]);v1[ix]=sample(ch[min(k+1,len(ch)-1)],u[ix],v[ix])
 return (1-f)*v0+f*v1
def stats(x):return {'rms':float(np.sqrt(np.mean(x*x))),'mean':float(np.mean(np.abs(x))),'p99':float(np.percentile(np.abs(x),99)),'max':float(np.max(np.abs(x)))}
def shade(n):
 # GGX D*NoL shape, bounded denominator; separate diffuse and lobe. Not full engine BRDF.
 l=np.array([.55,.33,.766]);l/=np.linalg.norm(l);v=np.array([-.25,.14,.958]);v/=np.linalg.norm(v);h=l+v;h/=np.linalg.norm(h)
 nl=np.maximum(0,n@l);nh=np.maximum(0,n@h);a=.25**4;return np.stack((nl,nl*a/(np.pi*np.maximum(1e-8,1+(a-1)*nh**2)**2)),-1)
def metrics(ref,out):
 n,m=norm(ref),norm(out);a=angle(n,m);s=shade(m)-shade(n)
 return {'angle_deg':stats(a),'diffuse':stats(s[...,0]),'ggx_shape':stats(s[...,1]),'outside_disk_src':float(np.mean(np.sum((ref/127.5-1)**2,axis=-1)>1)),'outside_disk_out':float(np.mean(np.sum((out/127.5-1)**2,axis=-1)>1))}
def evaluate(src,dec,seed):
 rng=np.random.default_rng(seed);N=4096;u=rng.random(N);v=rng.random(N);l=rng.uniform(0,len(src)-1,N)
 # test held-out irrational/random phases, broad mips, seams near wrap and subpixel movement.
 phase=(rng.choice(len(src[0]),N)+.137)/len(src[0]);w=(rng.choice(len(src[0]),N)+.719)/len(src[0])
 mov=(.37/len(src[0]),-.21/len(src[0]))
 r={}
 for key,ch in dec.items():
  d={k:metrics(a,b) for k,a,b in [('points',np.concatenate([x.reshape(-1,2) for x in src]),np.concatenate([x.reshape(-1,2) for x in ch])),('base_point',src[0],ch[0]),('random_trilinear',tri(src,u,v,l),tri(ch,u,v,l)),('heldout_phase',tri(src,phase,w,l),tri(ch,phase,w,l))]}
  # 8 equally weighted taps approximate elongated footprint in material UV. Normal reconstructed after texture filter.
  def an(ch):
   return sum(tri(ch,u+off/len(src[0]),v+off*.37/len(src[0]),l*.6) for off in np.linspace(-3.5,3.5,8))/8
  d['aniso_proxy']=metrics(an(src),an(ch))
  aa=norm(tri(src,u,v,l));ab=norm(tri(src,u+mov[0],v+mov[1],l));ba=norm(tri(ch,u,v,l));bb=norm(tri(ch,u+mov[0],v+mov[1],l))
  d['motion_vector_residual']=stats(np.linalg.norm((bb-ba)-(ab-aa),axis=-1));d['motion_shading_residual']=stats(shade(bb)-shade(ba)-(shade(ab)-shade(aa)))
  r[key]=d
 return r
def run():
 records={}; sources=json.loads((ROOT/'sources.json').read_text());cases=[]
 for a,x in sources.items():
  if 'error' in x:continue
  img=np.asarray(Image.open(ROOT/(a+'.png')).convert('RGB'))[:,:,:2]
  for tag,off in [('development',256),('heldout',768)]:cases.append((a+'-'+tag,img[off:off+32,off:off+32].copy()))
 # adversarial authored synthetic normal fields; no random data pretending to be real.
 y,x=np.mgrid[:32,:32];t=np.stack((.96*np.cos(x*.7+y*.13),.96*np.sin(x*.7+y*.13)),-1);cases.append(('control-grazing',np.rint((t+1)*127.5).astype(np.uint8)))
 t=np.stack((.75*np.where((x+y)%2,1,-1),.65*np.where((x//3)%2,1,-1)),-1);cases.append(('control-checker',np.rint((t+1)*127.5).astype(np.uint8)))
 for i,(name,a) in enumerate(cases):
  st=time.time();s=list(chain(a));d={k:[] for k in ['standard','independent','angular','filtered']};payload={k:bytearray() for k in d};count=0
  for m in s:
   bs,ds,c=opt_mip(m);count+=c
   for k in d:d[k].append(ds[k]);payload[k]+=bs[k]
  out=ROOT/'payloads';out.mkdir(exist_ok=True)
  hashes={}
  for k,b in payload.items():
   p=out/(name+'-'+k+'.bc5');p.write_bytes(b);hashes[k]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
  srcbytes=b''.join(x.tobytes() for x in s);(out/(name+'-source.rg8')).write_bytes(srcbytes)
  records[name]={'payloads':hashes,'source_sha256':hashlib.sha256(srcbytes).hexdigest(),'source_bytes':len(srcbytes),'seconds':time.time()-st,'candidate_blocks':count,'metrics':evaluate(s,d,1429+i)}
  (ROOT/'results.json').write_text(json.dumps(records,indent=2));print(name,[(k,round(v['random_trilinear']['angle_deg']['rms'],3)) for k,v in records[name]['metrics'].items()],flush=True)
if __name__=='__main__':run()

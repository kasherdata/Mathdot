from pathlib import Path
from PIL import Image
import numpy as np, json,hashlib,io,sys
root=Path(__file__).parent
def norm(a):
 xy=a*2.0-1.;z=np.sqrt(np.maximum(0.,1.-np.sum(xy**2,axis=-1,keepdims=True)));v=np.concatenate((xy,z),axis=-1);return v/np.maximum(1e-30,np.linalg.norm(v,axis=-1,keepdims=True))
def stats(x):return {'rms':float(np.sqrt(np.mean(x*x))),'p99':float(np.percentile(np.abs(x),99)),'max':float(np.max(np.abs(x)))}
def shade(n):
 l=np.array([.55,.33,.766]);l/=np.linalg.norm(l);v=np.array([-.25,.14,.958]);v/=np.linalg.norm(v);h=l+v;h/=np.linalg.norm(h);nl=np.maximum(0,n@l);nh=np.maximum(0,n@h);a=.25**4
 return np.stack((nl,nl*a/(np.pi*np.maximum(1e-8,1+(a-1)*nh**2)**2)),-1)
def metrics(a,b):
 n,m=norm(a),norm(b);s=shade(m)-shade(n);return {'angle_deg':stats(np.arccos(np.clip(np.sum(n*m,axis=-1),-1,1))*180/np.pi),'diffuse':stats(s[...,0]),'GGX_shape':stats(s[...,1]),'source_outside_disk':int(np.count_nonzero(np.sum((a*2-1)**2,axis=-1)>1)),'mode_outside_disk':int(np.count_nonzero(np.sum((b*2-1)**2,axis=-1)>1))}
def motion(a,b,c,d):
 n,m=norm(a),norm(b);p,q=norm(c),norm(d)
 return {'vector':stats(np.linalg.norm((q-p)-(m-n),axis=-1)),'shading':stats(shade(q)-shade(p)-(shade(m)-shade(n)))}
def header(n):
 b=io.BytesIO();Image.fromarray(np.zeros((max(n,4),max(n,4),3),np.uint8)).save(b,format='DDS',pixel_format='BC5');r=b.getvalue();return r[:148 if r[84:88]==b'DX10' else 128]
def chains(folder):
 src=(folder/'source.rg8').read_bytes();out={};n=128;ofs=0
 levels=[]
 while n:
  levels.append(np.frombuffer(src[ofs:ofs+n*n*2],np.uint8).reshape(n,n,2).astype(float)/255.);ofs+=n*n*2;n//=2
 assert ofs==len(src);out['source']=levels
 for name in ['godot_cpu.bc5','exhaustive.bc5']:
  b=(folder/name).read_bytes();n=128;ofs=0;levels=[]
  while n:
   count=max(4,n)**2;d=np.asarray(Image.open(io.BytesIO(header(n)+b[ofs:ofs+count])).convert('RGB'))[:n,:n,:2]
   levels.append(d.astype(float)/255.);ofs+=count;n//=2
  assert ofs==len(b);out[name]=levels
 return out
def sample(a,u,v):
 n=len(a);x=u*n-.5;y=v*n-.5;ix=np.floor(x).astype(int);iy=np.floor(y).astype(int);fx=(x-ix)[...,None];fy=(y-iy)[...,None]
 return (1-fy)*((1-fx)*a[iy%n,ix%n]+fx*a[iy%n,(ix+1)%n])+fy*((1-fx)*a[(iy+1)%n,ix%n]+fx*a[(iy+1)%n,(ix+1)%n])
def tri(ch,u,v,l):
 l=np.clip(l,0,len(ch)-1);lo=np.floor(l).astype(int);f=(l-lo)[...,None];a=np.empty(u.shape+(2,));b=a.copy()
 for k,m in enumerate(ch):
  ix=lo==k
  if np.any(ix):a[ix]=sample(m,u[ix],v[ix]);b[ix]=sample(ch[min(k+1,len(ch)-1)],u[ix],v[ix])
 return (1-f)*a+f*b
def cpu():
 mf=json.loads((root/'manifest.json').read_text());out={}
 for i,name in enumerate(mf):
  folder=root/'assets'/name;native=(folder/'godot_cpu.bc5').read_bytes();mf[name]['files']['godot_cpu.bc5']={'bytes':len(native),'sha256':hashlib.sha256(native).hexdigest()};ch=chains(folder);s=ch['source']
  rng=np.random.default_rng(1979+i);N=16384;u=rng.random(N);v=rng.random(N);l=7*rng.random(N)
  p=(rng.integers(0,128,N)+.137)/128;q=(rng.integers(0,128,N)+.719)/128
  def an(c):return sum(tri(c,u+o/128,v+o*.37/128,l*.6) for o in np.linspace(-3.5,3.5,8))/8
  out[name]={}
  for k,c in ch.items():
   if k=='source':continue
   out[name][k]={'point_all_mips':metrics(np.concatenate([x.reshape(-1,2) for x in s]),np.concatenate([x.reshape(-1,2) for x in c])),'point_base':metrics(s[0],c[0]),'trilinear':metrics(tri(s,u,v,l),tri(c,u,v,l)),'phase':metrics(tri(s,p,q,l),tri(c,p,q,l)),'aniso_proxy':metrics(an(s),an(c)),'motion':motion(tri(s,u,v,l),tri(s,u+.37/128,v-.21/128,l),tri(c,u,v,l),tri(c,u+.37/128,v-.21/128,l))}
  print(name,[(k,round(v['point_base']['angle_deg']['rms'],4),round(v['trilinear']['angle_deg']['rms'],4)) for k,v in out[name].items()])
 (root/'manifest.json').write_text(json.dumps(mf,indent=2));(root/'cpu-metrics.json').write_text(json.dumps(out,indent=2))
def gpu(folder):
 folder=Path(folder);receipt=json.loads((folder/'receipt.json').read_text());count=receipt['query_count'];rs={}
 for mode in receipt['rows']:
  a=np.fromfile(folder/(mode['mode']+'.probe.bin'),np.float32).reshape(-1,16);assert a.shape==(count,16) and np.isfinite(a).all();rs[mode['mode']]=a.astype(float)
 s=rs['source.rg8'];out={}
 for name,a in rs.items():
  if name=='source.rg8':continue
  assert np.array_equal(s[:,:4],a[:,:4])
  out[name]={}
  for tag in range(5):
   ix=s[:,3]==tag;rs0=s[ix];ra=a[ix];out[name][str(tag)]={'count':int(np.sum(ix)),'point':metrics(rs0[:,4:6],ra[:,4:6]),'trilinear':metrics(rs0[:,6:8],ra[:,6:8]),'clamp':metrics(rs0[:,8:10],ra[:,8:10]),'native_aniso':metrics(rs0[:,10:12],ra[:,10:12]),'motion':motion(rs0[:,6:8],rs0[:,12:14],ra[:,6:8],ra[:,12:14])}
 (folder/'gpu-metrics.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':
 if len(sys.argv)==3 and sys.argv[1]=='--gpu-dir':gpu(sys.argv[2])
 else:cpu()

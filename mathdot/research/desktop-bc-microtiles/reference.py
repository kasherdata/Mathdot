import numpy as np, json, io, subprocess, tempfile, struct, hashlib
from pathlib import Path
from PIL import Image
from math import ceil
HERE=Path(__file__).resolve().parent
ASTC=HERE/'bin'/'astcenc-sse2'
W=np.array([1,1,1,2,2,1.5,1.5,.7,2.0])
def linear(v):return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
def srgb(v):return np.where(v<=.0031308,12.92*v,1.055*v**(1/2.4)-.055)
def mip(a):
 h=len(a);return a.reshape(h//2,2,h//2,2,9).mean((1,3))
def chain(a):
 M=[a]
 while len(M[-1])>1:M.append(mip(M[-1]))
 return M
def norm(x):
 xy=x[...,3:5]*2-1;z=np.sqrt(np.maximum(0,1-(xy*xy).sum(-1)));n=np.concatenate((xy,z[...,None]),-1)
 return n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-12)
def shade(x,phi):
 L=np.array([.8*np.cos(phi),.8*np.sin(phi),.6]);H=L+np.array([0,0,1]);H/=np.linalg.norm(H)
 n=norm(x);nl=np.clip(n@L,0,1);nh=np.clip(n@H,0,1);nv=np.clip(n[...,2],0,1);vh=H[2]
 rough=np.clip(x[...,5],.09,1);a=rough**4;D=a/(np.pi*(nh**2*(a-1)+1)**2)
 k=(rough+1)**2/8;G=nl/(nl*(1-k)+k)*nv/(nv*(1-k)+k)
 rgb=x[...,:3];metal=x[...,6,None];F0=.04*(1-metal)+rgb*metal;F=F0+(1-F0)*(1-vh)**5
 spec=np.minimum(D*G/np.maximum(4*nl*nv,1e-5),16)[...,None]*F
 diff=(1-metal)*(1-F)*rgb/np.pi
 Lout=(diff+spec)*nl[...,None]+.08*rgb*x[...,7,None]
 return Lout*x[...,8,None]+.03*(1-x[...,8,None])
def sample(a,uv):
 n=len(a);p=uv*n-.5;i=np.floor(p).astype(int);f=p-i;x=i[:,0]%n;y=i[:,1]%n;xx=(x+1)%n;yy=(y+1)%n
 return ((a[y,x]*(1-f[:,0,None])+a[y,xx]*f[:,0,None])*(1-f[:,1,None])+(a[yy,x]*(1-f[:,0,None])+a[yy,xx]*f[:,0,None])*f[:,1,None])
def tri(M,uv,lod):
 lod=np.clip(lod,0,len(M)-1);i=np.floor(lod).astype(int);f=lod-i;o=np.zeros((len(uv),9))
 for j in range(len(M)):
  q=i==j
  if q.any():o[q]=sample(M[j],uv[q])*(1-f[q,None])+sample(M[min(j+1,len(M)-1)],uv[q])*f[q,None]
 return o
def resize(a,n):
 y,x=np.mgrid[:n,:n];return sample(a,np.stack(((x+.5)/n,(y+.5)/n),-1).reshape(-1,2)).reshape(n,n,9)
def metrics(a,b,angles):
 e=a-b;an=np.degrees(np.arccos(np.clip((norm(a)*norm(b)).sum(-1),-1,1)));sh=np.stack([shade(a,p)-shade(b,p) for p in angles])
 return dict(rgb=float(np.sqrt(np.mean(e[...,:3]**2))),normal_mean=float(an.mean()),normal_p99=float(np.percentile(an,99)),rough=float(np.sqrt(np.mean(e[...,5]**2))),metal=float(np.sqrt(np.mean(e[...,6]**2))),ao=float(np.sqrt(np.mean(e[...,7]**2))),alpha=float(np.sqrt(np.mean(e[...,8]**2))),alpha_class=int(np.sum((a[...,8]>=.5)!=(b[...,8]>=.5))),shade=float(np.sqrt(np.mean(sh**2))),shade_p99=float(np.percentile(abs(sh),99)))
ANGLES_T=np.array([0,2.1,4.2]);ANGLES_V=np.arange(8)*np.pi/4+.29
def fmt(a):
 return np.rint(np.clip(a,0,1)*255).astype(np.uint8)
def bc(a,opaque):
 n=len(a);p=max(n,4);v=np.pad(a,((0,p-n),(0,p-n),(0,0)),mode='edge')
 def enc(x,f):
  q=io.BytesIO();Image.fromarray(fmt(x)).save(q,format='DDS',pixel_format=f);y=np.asarray(Image.open(q)).astype(float)/255;return y,len(q.getvalue())-(148 if f=='BC5' else 128)
 c,cb=enc(srgb(v[:,:,:3]) if opaque else np.concatenate((srgb(v[:,:,:3]),v[:,:,8:9]),-1),'DXT1' if opaque else 'DXT5')
 nxy,nb=enc(v[:,:,[3,4,4]],'BC5');orm,ob=enc(v[:,:,[7,5,6]],'DXT1')
 z=np.concatenate((linear(c[:,:,:3]),nxy[:,:,:2],orm[:,:,[1,2,0]],np.ones((p,p,1)) if opaque else c[:,:,3:4]),-1)
 return z[:n,:n],cb+nb+ob
def astc(a,bs,opaque):
 n=len(a);P=[np.concatenate((srgb(a[:,:,:3]),a[:,:,7:8] if opaque else a[:,:,8:9]),-1),a[:,:,[3,4,5,6]] if opaque else a[:,:,[3,4,4]],]
 if not opaque:P.append(a[:,:,[7,5,6]])
 blocks=[];dec=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for j,v in enumerate(P):
   Image.fromarray(fmt(v)).save(t/'in.png');cf='-cs' if j==0 else '-cl';df='-ds' if j==0 else '-dl'
   subprocess.run([str(ASTC),cf,str(t/'in.png'),str(t/'a.astc'),f'{bs}x{bs}','-thorough','-j','1','-silent'],check=True,capture_output=True)
   raw=(t/'a.astc').read_bytes();assert len(raw)==16+16*ceil(n/bs)**2
   blocks.append(raw[16:])
   subprocess.run([str(ASTC),df,str(t/'a.astc'),str(t/'out.png'),'-j','1','-silent'],check=True,capture_output=True)
   dec.append(np.asarray(Image.open(t/'out.png').convert('RGBA')).astype(float)/255)
  c=dec[0];q=dec[1]
  A=np.concatenate((linear(c[:,:,:3]),q[:,:,:4],c[:,:,3:4],np.ones((n,n,1))),-1) if opaque else np.concatenate((linear(c[:,:,:3]),q[:,:,:2],dec[2][:,:,[1,2,0]],c[:,:,3:4]),-1)
 return A,sum(map(len,blocks)),blocks
def synth(kind,N=128):
 y,x=np.mgrid[:N,:N];u=(x+.5)/N;v=(y+.5)/N;t=np.sin(2*np.pi*(26*u+2*np.sin(2*np.pi*3*v)));r=.5+.5*t
 rgb=np.stack((.2+.5*r,.12+.6*r,.18+.38*r),-1);nx=.28*t;ny=.13*t;rough=.7-.4*r;metal=.1+.6*r;ao=.8+.2*r;alpha=np.ones_like(r)
 if kind=='sparse-defect':
  mask=((x%32)<4)&((y%32)<8);s=np.cos(2*np.pi*(9*v+11*u));nx=np.where(mask,.55*s,nx);ny=np.where(mask,.4*s,ny);rough=np.where(mask,.1+.2*(s+1),rough)
 if kind=='phase':
  s=np.cos(2*np.pi*(26*u+2*np.sin(2*np.pi*3*v)));nx=.28*s;ny=.13*s;rough=.7-.4*(.5+.5*s)
 if kind=='independent':
  rng=np.random.default_rng(1337);rgb=rng.random((N,N,3));nx=.6*(2*rng.random((N,N))-1);ny=.6*(2*rng.random((N,N))-1);rough=rng.random((N,N));metal=rng.random((N,N));ao=rng.random((N,N));alpha=(rng.random((N,N))>.4).astype(float)
 if kind=='cutout':
  alpha=(np.sin(2*np.pi*3*u)+np.cos(2*np.pi*3*v)>.2).astype(float)
 return np.rint(np.clip(np.concatenate((rgb,(nx[...,None]+1)/2,(ny[...,None]+1)/2,rough[...,None],metal[...,None],ao[...,None],alpha[...,None]),-1),0,1)*255)/255
def public(asset):
 d=json.load(open(HERE/(asset+'.json')))
 arr=[]
 for k in ('Diffuse','nor_gl','arm'):
  p=HERE/(asset+'-'+k+'.png');data=p.read_bytes();assert hashlib.md5(data).hexdigest()==d[k]['1k']['png']['md5']
  arr.append(np.asarray(Image.open(p).convert('RGB')).astype(float)/255)
 c,n,orm=arr
 assert c.shape==n.shape==orm.shape
 A=np.concatenate((linear(c),n[:,:,:2],orm[:,:,[1,2,0]],np.ones(c.shape[:2]+(1,))),-1)
 return A
def toy():
 names={'ToyCar_basecolor.png':'5b19eb959b4746127593eafd004ec915fd934f44','ToyCar_normal.png':'1e55f7bb6face3bfa07c9a50f6fdcec14277a317','ToyCar_occlusion_roughness_metallic.png':'446e68ee60e4993a5a09816a93db9bba19117a78'}
 arr=[]
 for name,sha in names.items():
  p=HERE/name;d=p.read_bytes();assert hashlib.sha1(('blob '+str(len(d))+'\x00').encode()+d).hexdigest()==sha;arr.append(np.asarray(Image.open(p).convert('RGBA')).astype(float)/255)
 c,n,orm=arr;return np.concatenate((linear(c[:,:,:3]),n[:,:,:2],orm[:,:,[1,2,0]],c[:,:,3:4]),-1)
def fixtures():
 for k in ['sparse-defect','correlated','phase','cutout','independent']:yield k,synth(k)
 for k in ('wood_floor','fabric_leather_01','denim_fabric','ToyCar'):
  A=toy() if k=='ToyCar' else public(k)
  yield k+'-crop256',A[256:384,256:384]
  while len(A)>128:A=mip(A)
  yield k+'-atlas128',A


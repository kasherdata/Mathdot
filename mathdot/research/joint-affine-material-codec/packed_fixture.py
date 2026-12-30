import numpy as np, io, json
from PIL import Image
from math import ceil
rng=np.random.default_rng(216731)
W=np.array([1,1,1,2,2,1,2],np.float64)
def normxy(x):
 n=x[...,3:5]*2-1
 z=np.sqrt(np.maximum(0,1-(n*n).sum(-1)))
 n=np.concatenate((n,z[...,None]),-1)
 return n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-15)
def make(kind,N=128):
 y,x=np.mgrid[:N,:N]; u=(x+.5)/N; v=(y+.5)/N
 if kind=='wood':
  t=np.sin(2*np.pi*(28*u+1.5*np.sin(2*np.pi*2*v)+.1*np.sin(2*np.pi*9*v))) 
  s=np.sin(2*np.pi*(17*v+3*u)); a=t*.5+.5
  rgb=np.stack((.38+.23*a,.2+.16*a,.1+.09*a),-1); nx=.19*t;ny=.05*s;rough=.65-.16*a; alpha=np.ones_like(a)
 elif kind=='weave':
  t=np.sin(2*np.pi*29*u)*np.sin(2*np.pi*25*v);s=np.sin(2*np.pi*29*u)*np.cos(2*np.pi*25*v);a=.5+.5*t
  rgb=np.stack((.10+.36*a,.19+.43*a,.27+.53*a),-1);nx=.18*t;ny=.18*s;rough=.8-.2*a;alpha=np.ones_like(a)
 elif kind=='stone':
  t=np.sin(2*np.pi*(12*u+2*np.sin(2*np.pi*3*v)))*np.cos(2*np.pi*9*v);s=np.sin(2*np.pi*(21*u+17*v));a=.5+.34*t+.16*s
  rgb=np.stack((.32+.46*a,.27+.4*a,.22+.38*a),-1);nx=.15*t+.07*s;ny=.14*s;rough=.68+.19*t;alpha=np.ones_like(a)
 elif kind=='leaf':
  t=np.sin(2*np.pi*(16*u+4*np.sin(2*np.pi*3*v)));s=np.cos(2*np.pi*7*v);a=.5+.35*t+.15*s
  alpha=(np.sin(2*np.pi*5*u)+np.cos(2*np.pi*5*v)>.1).astype(float)
  rgb=np.stack((.1+.18*a,.23+.47*a,.055+.15*a),-1);nx=.22*t;ny=.15*s;rough=.58+.17*t
 elif kind=='painted-metal':
  t=np.sin(2*np.pi*29*u);s=np.cos(2*np.pi*23*v);a=(t+s>0).astype(float)
  rgb=np.stack((.12+.76*a,.21+.08*a,.51-.35*a),-1);nx=.22*np.sin(2*np.pi*(18*u+5*v));ny=.22*np.cos(2*np.pi*(3*u+22*v));rough=.1+.7*(s>0);alpha=np.ones_like(a)
 elif kind=='independent':
  rgb=rng.random((N,N,3));nx=.65*(rng.random((N,N))*2-1);ny=.65*(rng.random((N,N))*2-1);rough=rng.random((N,N));alpha=(rng.random((N,N))>.3).astype(float)
 elif kind=='correlated':
  t=np.sin(2*np.pi*(27*u+3*np.sin(2*np.pi*4*v)));a=.5+.5*t
  rgb=np.stack((.12+.68*a,.2+.5*a,.16+.6*a),-1);nx=.35*t;ny=.2*t;rough=.8-.6*a;alpha=np.ones_like(a)
 else: raise ValueError(kind)
 return np.rint(np.clip(np.concatenate((rgb,(nx[...,None]+1)*.5,(ny[...,None]+1)*.5,rough[...,None],alpha[...,None]),-1),0,1)*255).astype(np.uint8).astype(float)/255
def mip(a):
 h,w,c=a.shape
 return np.rint(a.reshape(h//2,2,w//2,2,c).mean((1,3))*255)/255
def chain(a):
 out=[a]
 while len(a)>1:
  a=mip(a);out.append(a)
 return out
def bc(a):
 h,w,_=a.shape; p=max(4,h);im=np.pad(a,((0,p-h),(0,p-w),(0,0)),mode='edge');v=np.rint(im*255).astype(np.uint8)
 def compress(v,fmt):
  b=io.BytesIO();Image.fromarray(v).save(b,format='DDS',pixel_format=fmt); n=len(b.getvalue())-(148 if fmt=='BC5' else 128);return np.asarray(Image.open(b)).astype(float)/255,n
 c,cb=compress(v[:,:,[0,1,2,6]],'DXT5')
 n,nb=compress(v[:,:,[3,4,4]],'BC5')
 r,rb=compress(v[:,:,[5,5,5]],'BC5')
 # One exact same 64-bit BC4 block used per channel of BC5. Duplicated rough channels.
 assert np.array_equal(r[:,:,0],r[:,:,1])
 return np.concatenate((c[:,:,:3],n[:,:,:2],r[:,:,0:1],c[:,:,3:4]),-1)[:h,:w],cb+nb+rb//2
def fit(tile,rank,bits):
 X=tile.reshape(-1,7); mu=np.rint(X.mean(0)*255)/255
 _,_,V=np.linalg.svd((X-mu)*W,full_matrices=False); V=V[:rank]/W
 co=(X-mu)*W @ (V*W).T; k=(1<<(bits-1))-1
 B=V*np.max(abs(co),axis=0)[:,None]
 grid=np.array(np.meshgrid(*([np.arange(-k,k+1)/k]*rank),indexing='ij')).reshape(rank,-1).T
 best=None
 for i in range(4):
  bq=np.clip(np.rint(B*127),-127,127).astype(np.int8); Bq=bq.astype(float)/127
  pred=np.clip(mu+grid@Bq,0,1); err=(((X[:,None,:]-pred[None,:,:])*W)**2).sum(-1)
  idx=err.argmin(1); loss=err[np.arange(len(X)),idx].sum()
  if best is None or loss<best[0]:best=(loss,mu.copy(),bq.copy(),idx.copy(),grid[idx].copy(),pred[idx].copy())
  A=grid[idx]; M=np.linalg.lstsq(np.column_stack((np.ones(len(X)),A)),X,rcond=None)[0]
  mu=np.rint(np.clip(M[0],0,1)*255)/255; B=np.clip(M[1:],-1,1)
 _,mu,bq,idx,latent,recon=best
 # serialize in little-endian words: 7-byte mean + signed rank vectors padded to 4, latent packed fixed stride
 header=np.rint(mu*255).astype(np.uint8).tobytes()+bq.tobytes();header+=b'\x00'*((-len(header))%4)
 code=np.rint(latent*k).astype(int)+k; packed=0
 for i,v in enumerate(code.ravel()):packed|=int(v)<<(i*bits)
 numerator=np.rint(mu*255).astype(np.int64)*127*k+255*(np.rint(latent*k).astype(np.int64)@bq.astype(np.int64)); unclamped=bool(np.all(numerator>=0)&np.all(numerator<=255*127*k)); header=bytearray(header);header[7*(rank+1)]=int(unclamped);data=bytes(header)+packed.to_bytes(ceil(code.size*bits/32)*4,'little')
 # independent random access decoding (no preceding tile/texel state)
 for p in range(len(X)):
  rr=[]
  for r in range(rank):
   off=(p*rank+r)*bits; rr.append(((int.from_bytes(data[len(header)+4*(off//32):len(header)+4*(off//32)+8],'little')>>(off%32))&((1<<bits)-1))-k)
  m=np.frombuffer(data[:7],dtype=np.uint8)/255; q=np.frombuffer(data[7:7+rank*7],dtype=np.int8).reshape(rank,7)/127
  decoded=np.clip(m+np.array(rr)/k@q,0,1)
  assert np.max(abs(decoded-recon[p]))<1e-12
 return recon.reshape(tile.shape),len(data),unclamped,mu,bq,latent,data
def codec(a,sz,r,b):
 h,w,_=a.shape;s=min(sz,h);out=np.empty_like(a);total=0
 for y in range(0,h,s):
  for x in range(0,w,s):
   q,n,*_=fit(a[y:y+s,x:x+s],min(r,s*s),b);out[y:y+s,x:x+s]=q;total+=n
 return out,total
def sample(a,uv):
 n=len(a); p=uv*n-.5; i=np.floor(p).astype(int); f=p-i
 x=i[:,0]%n;y=i[:,1]%n;xx=(x+1)%n;yy=(y+1)%n
 return ((a[y,x]*(1-f[:,0,None])+a[y,xx]*f[:,0,None])*(1-f[:,1,None])+(a[yy,x]*(1-f[:,0,None])+a[yy,xx]*f[:,0,None])*f[:,1,None])
def trilinear(M,uv,lod):
 idx=np.clip(np.floor(lod).astype(int),0,len(M)-1);f=np.clip(lod-idx,0,1);out=np.zeros((len(uv),7))
 for i in range(len(M)):
  use=idx==i
  if use.any():out[use]=sample(M[i],uv[use])*(1-f[use,None])+sample(M[min(i+1,len(M)-1)],uv[use])*f[use,None]
 return out
def shade(x,light):
 n=normxy(x);l=np.broadcast_to(light,n.shape); h=l+np.array([0,0,1]);h=h/np.linalg.norm(h,axis=-1,keepdims=True)
 nl=np.maximum(0,(n*l).sum(-1));nh=np.maximum(0,(n*h).sum(-1)); rough=np.clip(x[...,5],.08,1);a=rough**4
 D=a/(np.pi*(nh**2*(a-1)+1)**2)
 # finite stylized but nonlinear GGX-like lobe; diffuse + clamped specular against dark background
 rgb=(x[...,:3]*(.1+.8*nl[...,None])+.04*np.minimum(D*nl,12)[...,None])
 return rgb*x[...,6,None]+.05*(1-x[...,6,None])
def stats(a,b):
 d=a-b; ang=np.degrees(np.arccos(np.clip((normxy(a)*normxy(b)).sum(-1),-1,1)))
 light=np.stack((.8*np.cos(np.arange(8)*np.pi/4),.8*np.sin(np.arange(8)*np.pi/4),np.full(8,.6)),-1)
 sh=np.stack([shade(a,l)-shade(b,l) for l in light])
 return {'rgb_rmse':float(np.sqrt(np.mean(d[...,:3]**2))),'normal_mean_deg':float(ang.mean()),'normal_p99_deg':float(np.percentile(ang,99)),'rough_rmse':float(np.sqrt(np.mean(d[...,5]**2))),'alpha_rmse':float(np.sqrt(np.mean(d[...,6]**2))),'alpha_class_errors':int(np.sum((a[...,6]>=.5)!=(b[...,6]>=.5))),'shaded_rmse':float(np.sqrt(np.mean(sh**2))),'shaded_p99_abs':float(np.percentile(abs(sh),99))}


def packed_chain(M,sz,r,b):
 import struct
 payload=bytearray(); meta=[]; decoded=[]
 for A in M:
  n=len(A);s=min(n,sz);rank=min(r,s*s);off=len(payload);q=np.empty_like(A);stride=None
  for y in range(0,n,s):
   for x in range(0,n,s):
    Q,nbytes,_,_,_,_,data=fit(A[y:y+s,x:x+s],rank,b)
    if stride is None: stride=nbytes
    assert stride==nbytes
    payload.extend(data);q[y:y+s,x:x+s]=Q
  meta.append((off,n,s,stride,rank));decoded.append(q)
 # 16 B per level = four u32 word base, dim, tile size, tile stride; rank derives from dim.
 header=b''.join(struct.pack('<4I',off//4,n,s,st//4) for off,n,s,st,_ in meta)
 return bytes(payload),meta,decoded,len(header)
def address(meta,x,y):
 off,n,s,st,r=meta;x=x%n;y=y%n
 return off+((y//s)*(n//s)+x//s)*st, (y%s)*s+x%s
def header(payload,base,r):
 mu=np.frombuffer(payload[base:base+7],dtype=np.uint8)/255
 B=np.frombuffer(payload[base+7:base+7*(r+1)],dtype=np.int8).reshape(r,7)/127
 return mu,B,payload[base+7*(r+1)]==1
def latent(payload,base,pix,r,b):
 hw=(7*(1+r)+3)//4;K=(1<<(b-1))-1;z=[]
 for j in range(r):
  bit=(pix*r+j)*b;off=base+4*hw+4*(bit//32);sh=bit%32
  u=int.from_bytes(payload[off:off+4],'little')>>sh
  if sh+b>32:u|=int.from_bytes(payload[off+4:off+8],'little')<<(32-sh)
  z.append(((u&((1<<b)-1))-K)/K)
 return np.array(z)
def interp_level(blob,meta,uv,b,fast):
 _,n,_,_,r=meta;xy=uv*n-.5;ip=np.floor(xy).astype(int);f=xy-ip
 x,y=ip;fx,fy=f
 weights=np.array([(1-fx)*(1-fy),fx*(1-fy),(1-fx)*fy,fx*fy])
 addr=[address(meta,x,y),address(meta,x+1,y),address(meta,x,y+1),address(meta,x+1,y+1)]
 Z=np.array([latent(blob,a,p,r,b) for a,p in addr])
 H=header(blob,addr[0][0],r)
 same=all(a==addr[0][0] for a,p in addr)
 if fast and same and H[2]:
  return np.clip(H[0]+(weights@Z)@H[1],0,1),True,False
 Q=[]
 for (a,p),z in zip(addr,Z):
  mu,B,_=header(blob,a,r);Q.append(np.clip(mu+z@B,0,1))
 return weights@np.array(Q),False,not same
def run():
 results={}
 for kind in ['correlated','wood','weave','stone','leaf','painted-metal','independent']:
  M=chain(make(kind));res={}
  for sz,r,b in [(16,1,4),(8,2,4)]:
   blob,meta,decoded,overhead=packed_chain(M,sz,r,b);uv=rng.uniform(-2,3,(2048,2));lod=rng.uniform(0,7,2048)
   oracle=trilinear(decoded,uv,lod);numfast=0;cross=0;err=0;normal=0;alpha=0
   for i in range(len(uv)):
    lev=int(lod[i]);f=lod[i]-lev
    p,fa,ca=interp_level(blob,meta[lev],uv[i],b,True)
    q,fb,cb=interp_level(blob,meta[min(lev+1,7)],uv[i],b,True)
    numfast+=fa+fb;cross+=ca+cb
    a=(1-f)*p+f*q
    err=max(err,float(np.max(abs(a-oracle[i]))))
    normal=max(normal,float(np.linalg.norm(normxy(a)-normxy(oracle[i]))))
    alpha+=int((a[6]>=.5)!=(oracle[i,6]>=.5))
   res[f'{sz}-{r}-{b}']={'payload_bytes':len(blob),'level_metadata_bytes':overhead,'fast_bilinear':int(numfast),'cross_tile_bilinear':int(cross),'total_bilinear':4096,'max_material_abs_difference':err,'max_reconstructed_normal_vector_difference':normal,'alpha_class_difference':alpha}
  results[kind]=res;print(kind,res,flush=True)
 print('RESULTS='+json.dumps(results))
run()

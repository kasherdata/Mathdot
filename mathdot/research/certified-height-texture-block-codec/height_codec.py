"""Bounded random-access displacement codec. Height only, no topology inference.
Reference exact source-average mips; all codecs store 16-bit target quantizations or actual BC block payloads.
"""
import sys,math,json,io,hashlib,struct,time
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve();N=128
BC4_COMPARE={'pixels':0,'max_code_difference':0,'nonzero':0}
PROFILES={'fine':(.0005,1.,.10),'material':(.002,2.,.02)}
MODES=(0,2,4,8,16)
def synthetic(k):
 y,x=np.mgrid[:N,:N]/N;rng=np.random.default_rng(57)
 if k=='plane':z=.3+.2*x+.12*y # deliberately nonperiodic wrap seam
 elif k=='smooth':z=.5+.13*np.sin(2*np.pi*x)+.08*np.cos(2*np.pi*y)
 elif k=='pits':z=.45
 elif k=='brick':
  row=np.floor(y*6);u=(x*8+.5*(row%2))%1;v=(6*y)%1;e=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v));z=.15+.65*np.clip(e/.12,0,1)
 elif k=='weave':z=.5+.15*np.sin(2*np.pi*28*x)*np.cos(2*np.pi*18*y)
 elif k=='rough':z=rng.random((N,N))*.5+.25
 if k=='pits':
  z=np.full_like(x,z)
  for i in range(12):
   cx,cy=rng.random(2);w=rng.uniform(.012,.06);z+=rng.uniform(-.25,.15)*np.exp(-((x-cx)**2+(y-cy)**2)/w**2)
 return np.rint(np.clip(z,0,1)*65535).astype(np.uint16)
def png16_gray(data):
 # Exact PNG scanline unfilter for noninterlaced 16-bit grayscale or grayscale+alpha.
 import zlib
 assert data[:8]==b'\x89PNG\r\n\x1a\n';w,h,depth,typ,comp,filt,inter=struct.unpack('>IIBBBBB',data[16:29]);assert depth==16 and typ in (0,4) and comp==filt==inter==0
 bpp=2 if typ==0 else 4;stride=w*bpp;pos=8;chunks=[]
 while pos<len(data):
  k=struct.unpack_from('>I',data,pos)[0];tag=data[pos+4:pos+8];payload=data[pos+8:pos+8+k]
  assert zlib.crc32(tag+payload)&0xffffffff==struct.unpack_from('>I',data,pos+8+k)[0]
  if tag==b'IDAT':chunks.append(payload)
  pos+=12+k
  if tag==b'IEND':break
 raw=zlib.decompress(b''.join(chunks));assert len(raw)==h*(stride+1);out=bytearray(h*stride)
 def paeth(a,b,c):
  p=a+b-c;pa=abs(p-a);pb=abs(p-b);pc=abs(p-c);return a if pa<=pb and pa<=pc else b if pb<=pc else c
 for y in range(h):
  f=raw[y*(stride+1)];assert f<=4
  for x in range(stride):
   a=out[y*stride+x-bpp] if x>=bpp else 0;b=out[(y-1)*stride+x] if y else 0;c=out[(y-1)*stride+x-bpp] if y and x>=bpp else 0
   v=0 if f==0 else a if f==1 else b if f==2 else (a+b)//2 if f==3 else paeth(a,b,c);out[y*stride+x]=(raw[y*(stride+1)+1+x]+v)&255
 return np.frombuffer(out,dtype='>u2').reshape(h,w,bpp//2)[:,:,0].astype(np.uint16)
def public():
 meta=json.loads((P/'public-sources.json').read_text()) if (P/'public-sources.json').exists() else {}
 for k,v in meta.items():
  if 'refused' in v:continue
  b=(P/(k+'-height.png')).read_bytes();assert hashlib.sha256(b).hexdigest()==v['sha256']
  if b[24]!=16 or b[25] not in (0,4) or b[28]!=0:
   print('PUBLIC REFUSE format',k,b[24],b[25],b[28],flush=True);continue
  x=png16_gray(b)
  if b[25]==0:assert np.array_equal(x,np.asarray(Image.open(io.BytesIO(b))))
  print('PUBLIC 16bit',k,x.shape,int(x.min()),int(x.max()),int(np.unique(x).size),flush=True)
  if np.unique(x).size<=256:continue
  x=x.astype(np.uint16);assert x.shape[0]>=N and x.shape[1]>=N
  yield k+'-crop',x[256:384,256:384]
  yield k+'-heldout',x[768:896,768:896]
def mips(a):
 a=a.astype(float);out=[a]
 while len(a)>1:
  n=len(a);a=a.reshape(n//2,2,n//2,2).mean((1,3));out.append(a)
 return out
def actual_bc(a,kind):
 # Pillow actual BC5 encoder. Each 16-byte block comprises two valid BC4 blocks.
 q=np.rint(np.clip(a,0,65535)).astype(np.uint16);n=len(q);p=max(4,n)
 if kind=='BC4':
  z=np.rint(q.astype(float)/257).astype(np.uint8);v=np.stack((z,z,z),-1)
 else:
  hi=(q>>8).astype(np.uint8);lo=(q&255).astype(np.uint8);v=np.stack((hi,lo,lo),-1)
 v=np.pad(v,((0,p-n),(0,p-n),(0,0)),mode='edge');buf=io.BytesIO();Image.fromarray(v).save(buf,format='DDS',pixel_format='BC5');raw=buf.getvalue();hdr=148 if raw[84:88]==b'DX10' else 128;bits=raw[hdr:];assert len(bits)==math.ceil(n/4)**2*16
 dec=np.asarray(Image.open(buf)).astype(np.uint16)[:n,:n]
 if kind=='BC4':
  payload=b''.join(bits[j:j+8] for j in range(0,len(bits),16));out=dec[:,:,0].astype(float)*257
  independent=np.zeros((p,p),np.uint8);stride=p//4
  for j in range(len(payload)//8):
   a0,a1=payload[8*j:8*j+2];idx=int.from_bytes(payload[8*j+2:8*j+8],'little')
   pal=[a0,a1]+([( (7-k)*a0+k*a1)//7 for k in range(1,7)] if a0>a1 else [((5-k)*a0+k*a1)//5 for k in range(1,5)]+[0,255])
   for u in range(16):independent[(j//stride)*4+u//4,(j%stride)*4+u%4]=pal[(idx>>(3*u))&7]
  d=abs(independent[:n,:n].astype(int)-dec[:,:,0].astype(int));BC4_COMPARE['pixels']+=n*n;BC4_COMPARE['max_code_difference']=max(BC4_COMPARE['max_code_difference'],int(d.max()));BC4_COMPARE['nonzero']+=int(np.sum(d!=0));assert d.max()<=1
 else:payload=bits;out=dec[:,:,0].astype(float)*256+dec[:,:,1]
 return out,len(payload),hashlib.sha256(payload).hexdigest()
def predictor(A,B):
 n=len(A);B=min(B,n);g=n//B;anchors=A[::B,::B].astype(np.int64);y,x=np.mgrid[:n,:n];i=x//B;j=y//B;u=x%B;v=y%B
 q=anchors[j,i]*(B-u)*(B-v)+anchors[j,(i+1)%g]*u*(B-v)+anchors[(j+1)%g,i]*(B-u)*v+anchors[(j+1)%g,(i+1)%g]*u*v
 return ((q+B*B//2)//(B*B)).astype(np.int64),anchors.astype('<u2'),q.astype(float)/(B*B)
def tile_codec(src,pred,mode,kind):
 x=np.rint(src).astype(np.int64);B=len(x)
 if mode==16:return x,0,0,x.astype('<u2').tobytes()
 if kind=='anchor':
  r=x-pred
  if mode==0:return pred,0,0,b''
  K=(1<<(mode-1))-1;step=max(1,int(math.ceil(np.max(abs(r))/K)));code=np.clip(np.rint(r/step),-K,K).astype(np.int64)+K
  dec=np.clip(pred+(code-K)*step,0,65535)
  base=0
 else:
  if mode==0:
   base=int(np.rint(.5*(x.min()+x.max())));return np.full_like(x,base),base,0,b''
  base=int(x.min());step=max(1,int(math.ceil((x.max()-base)/((1<<mode)-1))));code=np.clip(np.rint((x-base)/step),0,(1<<mode)-1).astype(np.int64);dec=np.clip(base+code*step,0,65535)
 packed=np.zeros(math.ceil(B*B*mode/8),np.uint8)
 for j,c in enumerate(code.ravel()):
  bit=j*mode;packed[bit//8]|=np.uint8(int(c)<<(bit%8))
 pay=packed.tobytes();return dec,base,step,pay
def max_edges(error):
 dx=error-np.roll(error,-1,axis=1);dy=error-np.roll(error,-1,axis=0)
 return float(np.max(abs(dx))),float(np.max(abs(dy)))
def cert(src,dec,amp):
 e=dec-src;dx,dy=max_edges(e);return {'height_max':float(np.max(abs(e))/65535),'height_rms':float(np.sqrt(np.mean(e*e))/65535),'dx_count_max':dx,'dy_count_max':dy,'angle_bound_deg':float(np.degrees(len(src)*amp*np.hypot(dx,dy)/65535))}
def encode(src,B,profile,kind):
 n=len(src);B=min(B,n);g=n//B;eps,deg,amp=profile;A=np.rint(src).astype(np.int64)
 if kind=='anchor':pred,anchors,continuous=predictor(A,B)
 else:pred=np.zeros_like(A);anchors=np.zeros((0,0),'<u2');continuous=pred.astype(float)
 level=np.zeros((g,g),int);out=np.empty_like(A);cache={}
 def tile(y,x):
  s=np.s_[y*B:(y+1)*B,x*B:(x+1)*B];return src[s],pred[s],s
 def get(y,x,mi):
  k=(y,x,mi)
  if k not in cache:
   a,p,_=tile(y,x);cache[k]=tile_codec(a,p,MODES[mi],kind)
  return cache[k]
 def update(y,x):
  a,p,s=tile(y,x)
  while True:
   j=level[y,x];q=get(y,x,j)[0]
   if np.max(abs(q-a))/65535<=eps or MODES[j]==16:break
   level[y,x]+=1
  out[s]=q
 for y in range(g):
  for x in range(g):update(y,x)
 initial_modes=level.copy();rounds=0;edge_limit=np.radians(deg)*65535/(math.sqrt(2)*n*amp)
 # conservative per-axis edge error cap, including all block boundaries/wrap seams.
 while True:
  e=out-src;dx=abs(e-np.roll(e,-1,axis=1))>edge_limit;dy=abs(e-np.roll(e,-1,axis=0))>edge_limit
  if not (dx.any() or dy.any()):break
  bad=set()
  for ax,mask in [(0,dx),(1,dy)]:
   for y,x in zip(*np.nonzero(mask)):
    bad.add((y//B,x//B));bad.add((((y+int(ax==1))%n)//B,((x+int(ax==0))%n)//B))
  changed=0
  for y,x in bad:
   if level[y,x]<len(MODES)-1:level[y,x]+=1;changed+=1;update(y,x)
  if not changed:break
  rounds+=1;assert rounds<=5*g*g
 payload=bytearray();headers=bytearray();modes={str(m):0 for m in MODES};raw=np.zeros((n,n),bool)
 for y in range(g):
  for x in range(g):
   j=level[y,x];m=MODES[j];q,base,step,pay=get(y,x,j);off=len(payload);assert off<(1<<24)
   headers.extend(struct.pack('<IHH',off|(j<<24),base,step));payload.extend(pay);payload.extend(bytes((-len(payload))%4));modes[str(m)]+=1
   if m==16:raw[y*B:(y+1)*B,x*B:(x+1)*B]=True
 # serialized random-access independent point decoder, including anchor integer formula.
 ab=anchors.tobytes();ap=ab+bytes((-len(ab))%4);dec=np.empty_like(out);shifted=np.empty_like(out,dtype=float);rawpoints=0
 for y in range(n):
  for x in range(n):
   gy,gx=y//B,x//B;u=x%B;v=y%B;j=gy*g+gx;head,base,step=struct.unpack_from('<IHH',headers,j*8);mi=(head>>24)&7;m=MODES[mi];off=head&0xffffff
   if m==16:value=struct.unpack_from('<H',payload,off+2*(v*B+u))[0];rawpoints+=1;cv=float(value)
   else:
    if kind=='anchor':
     def av(a,b):return struct.unpack_from('<H',ap,2*((a%g)*g+b%g))[0]
     pn=(av(gy,gx)*(B-u)*(B-v)+av(gy,gx+1)*u*(B-v)+av(gy+1,gx)*(B-u)*v+av(gy+1,gx+1)*u*v+B*B//2)//(B*B)
    else:pn=base
    if m:
     bit=(v*B+u)*m;code=(payload[off+bit//8]>>(bit%8))&((1<<m)-1);res=(code-((1<<(m-1))-1) if kind=='anchor' else code)*step
    else:res=0
    value=min(65535,max(0,pn+res));cv=min(65535,max(0,(continuous[y,x] if kind=='anchor' else pn)+res))
   dec[y,x]=value;shifted[y,x]=cv
 assert np.array_equal(dec,out)
 # Continuous bilinear anchor shortcut only for nonraw un-clamped reconstructed points,
 # point predictor round error <= .5 count and slope edge <=1 count. Test actual difference.
 assert np.max(abs(shifted-out))<=.5+1e-12
 q=cert(src,out,amp);q['qualifies']=bool(q['height_max']<=eps and q['angle_bound_deg']<=deg+1e-12)
 q.update({'bytes':len(ap)+len(headers)+len(payload)+16,'anchor_bytes':len(ap),'header_bytes':len(headers)+16,'residual_bytes':len(payload),'modes':modes,'rounds':rounds,'escalated_blocks':int(np.sum(level>initial_modes)),'raw_points':rawpoints,'decoded_point_checks':n*n,'anchor_shortcut_point_delta_count':float(np.max(abs(shifted-out))),'anchor_shortcut_height_and_slope':cert(src,shifted,amp),'payload_sha256':hashlib.sha256(ap+headers+payload).hexdigest()})
 return out.astype(float),q
def sample(A,uv,amp):
 n=len(A);p=uv*n-.5;i=np.floor(p).astype(int);f=p-i;x=i[:,0]%n;y=i[:,1]%n;u,v=f.T
 a=A[y,x];b=A[y,(x+1)%n];c=A[(y+1)%n,x];d=A[(y+1)%n,(x+1)%n];mix=d-b-c+a
 h=(a+(b-a)*u+(c-a)*v+mix*u*v)/65535
 gx=n*amp*(b-a+mix*v)/65535;gy=n*amp*(c-a+mix*u)/65535
 return np.stack((h,gx,gy),-1)
def tri(M,uv,lod,amp):
 l=np.floor(np.clip(lod,0,len(M)-1)).astype(int);f=lod-l;out=np.zeros((len(uv),3))
 for j in range(len(M)):
  m=l==j
  if m.any():out[m]=sample(M[j],uv[m],amp)*(1-f[m,None])+sample(M[min(j+1,len(M)-1)],uv[m],amp)*f[m,None]
 return out
def angle(x,y):
 a=np.concatenate((-x[:,1:],np.ones((len(x),1))),-1);b=np.concatenate((-y[:,1:],np.ones((len(y),1))),-1)
 a/=np.linalg.norm(a,axis=-1,keepdims=True);b/=np.linalg.norm(b,axis=-1,keepdims=True)
 return np.degrees(np.arccos(np.clip((a*b).sum(-1),-1,1)))
def pom(M,uv,slope,amp,lod):
 # Same 96 steps + 10 bisections for both reference and compressed, fixed ray geometry.
 lo=np.zeros(len(uv));hi=np.zeros(len(uv));found=np.zeros(len(uv),bool)
 for j in range(97):
  t=j/96;h=tri(M,uv+slope*(amp*t),lod,amp)[:,0];hit=(~found)&(1-t<=h)
  lo[hit]=max(0,(j-1)/96);hi[hit]=t;found|=hit
 for _ in range(10):
  t=(lo+hi)*.5;h=tri(M,uv+slope*(amp*t[:,None]),lod,amp)[:,0];hit=1-t<=h;hi=np.where(hit,t,hi);lo=np.where(hit,lo,t)
 return (lo+hi)*.5,found
def metrics(ref,dec,amp):
 rng=np.random.default_rng(721);uv=rng.random((2048,2));lod=rng.uniform(0,4,len(uv));theta=rng.random(len(uv))*2*np.pi;dr=np.stack((np.cos(theta),np.sin(theta)),-1)
 a=tri(ref,uv,lod,amp);b=tri(dec,uv,lod,amp);p=angle(a,b)
 o={'tri_height_rms':float(np.sqrt(np.mean((a[:,0]-b[:,0])**2))),'tri_normal_p99_deg':float(np.percentile(p,99)),'tri_normal_max_deg':float(p.max())}
 for ratio in (4,8):
  aa=np.zeros_like(a);bb=np.zeros_like(b)
  for t in (np.arange(8)+.5)/8-.5:
   q=uv+t*dr*(2**lod*ratio/N)[:,None];aa+=tri(ref,q,lod,amp)/8;bb+=tri(dec,q,lod,amp)/8
  o['aniso'+str(ratio)+'_height_rms']=float(np.sqrt(np.mean((aa[:,0]-bb[:,0])**2)));o['aniso'+str(ratio)+'_normal_p99_deg']=float(np.percentile(angle(aa,bb),99))
 move=.17/N*dr;u=tri(ref,uv+move,lod,amp);v=tri(dec,uv+move,lod,amp);o['motion_height_delta_rms']=float(np.sqrt(np.mean(((u[:,0]-a[:,0])-(v[:,0]-b[:,0]))**2)));o['motion_slope_delta_rms']=float(np.sqrt(np.mean(((u[:,1:]-a[:,1:])-(v[:,1:]-b[:,1:]))**2)))
 # Strong grazing ray stress, source and candidate same exact UV traversal algorithm.
 u0=uv[:512];d0=dr[:512]*np.tan(np.radians(75));l0=np.zeros(512)+.5
 a0,A=pom(ref,u0,d0,amp,l0);b0,B=pom(dec,u0,d0,amp,l0);e=abs(a0-b0);o['pom_hit_disagreement']=int(np.sum(A!=B));o['pom_texture_texel_shift_p99']=float(np.percentile(e,99)*amp*np.tan(np.radians(75))*N);o['pom_texture_texel_shift_max']=float(e.max()*amp*np.tan(np.radians(75))*N)
 return o
def run(name,src):
 ref=mips(src);baselines={}
 for kind in ['R16','R16F','BC4','BC5-HILO']:
  z=[];sizes=[];sha=[]
  for a in ref:
   if kind=='R16':q=np.rint(a);size=2*a.size;h=''
   elif kind=='R16F':q=(a/65535).astype(np.float16).astype(float)*65535;size=2*a.size;h=''
   else:q,size,h=actual_bc(a,kind)
   z.append(q);sizes.append(size);sha.append(h)
  baselines[kind]=(z,sizes,sha)
 out={'source_sha256':hashlib.sha256(src.astype('<u2').tobytes()).hexdigest(),'native_sizes':{k:sum(v[1]) for k,v in baselines.items()},'profiles':{}}
 for namep,prof in PROFILES.items():
  eps,deg,amp=prof;D={};chains={}
  for kind,(z,sizes,sha) in baselines.items():
   rows=[cert(a,b,amp) for a,b in zip(ref,z)];qual=[r['height_max']<=eps and r['angle_bound_deg']<=deg for r in rows]
   D[kind]={'bytes':sum(sizes),'qualifies':all(qual),'levels':[{**r,'bytes':s,'qualifies':q,'sha':h} for r,s,q,h in zip(rows,sizes,qual,sha)]};chains[kind]=z
  for kind in ['anchor','local']:
   for B in [8,16]:
    k=kind+str(B);rs=[];z=[]
    for a in ref:
     q,r=encode(a,B,prof,kind);rs.append(r);z.append(q)
    D[k]={'bytes':sum(r['bytes'] for r in rs),'qualifies':all(r['qualifies'] for r in rs),'levels':rs};chains[k]=z
  # Per-mip smallest qualified codec plus explicit 16-byte material route table overhead.
  choose=[];mixed=[]
  for l in range(len(ref)):
   c=min([k for k,v in D.items() if v['levels'][l]['qualifies']],key=lambda k:D[k]['levels'][l]['bytes']);choose.append(c);mixed.append(chains[c][l])
  D['hybrid']={'bytes':16+sum(D[k]['levels'][l]['bytes'] for l,k in enumerate(choose)),'qualifies':True,'routes':choose};chains['hybrid']=mixed
  # Full baseline and all overall contenders; report objective filter/motion/ray results.
  for k,v in D.items():v['quality']=metrics(ref,chains[k],amp)
  out['profiles'][namep]=D
  print(name,namep,[(k,v['bytes'],v['qualifies']) for k,v in D.items()],choose,flush=True)
 (P/(name+'-result.json')).write_text(json.dumps(out,indent=2,allow_nan=False))
 return out
if __name__=='__main__':
 names=['plane','smooth','pits','brick','weave','rough'];allrows={}
 for k in names:
  if len(sys.argv)>2 and k not in sys.argv[2:]:continue
  allrows[k]=run(k,synthetic(k))
 for k,a in public():
  if len(sys.argv)>2 and k not in sys.argv[2:]:continue
  allrows[k]=run(k,a)
 print('DONE',list(allrows),'BC4_COMPARE',BC4_COMPARE,flush=True)

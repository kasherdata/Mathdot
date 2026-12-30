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
def groups_extract(b,dim,s,x,y,bs):
 # 16x16 tiles align on native blocks. Tail is a single tile and can be smaller.
 assert x%bs==0 and y%bs==0;stride=ceil(dim/bs);width=ceil(s/bs)
 return b''.join(b[16*((y//bs+i)*stride+x//bs):16*((y//bs+i)*stride+x//bs+width)] for i in range(width))
def pack_bits(v,b):
 x=0
 for i,c in enumerate(np.asarray(v).ravel()):x|=int(c)<<(i*b)
 return x.to_bytes(ceil(len(np.asarray(v).ravel())*b/32)*4,'little')
def read_bits(p,off,b):
 j=off//32*4;sh=off%32;x=int.from_bytes(p[j:j+4],'little')>>sh
 if sh+b>32:x|=int.from_bytes(p[j+4:j+8],'little')<<(32-sh)
 return x&((1<<b)-1)
def header(mu,B,Q,K):
 # Q integer codes centered by K, one latent row per texel. Exact no-clamp certificate.
 m=fmt(mu);b=np.clip(np.rint(B*127),-127,127).astype(np.int8)
 num=m.astype(np.int64)*127*K+255*(Q.astype(np.int64)@b.astype(np.int64))
 safe=bool(np.all(num>=0)&np.all(num<=255*127*K))
 h=m.tobytes()+b.tobytes()+bytes([int(safe)]);h+=bytes((-len(h))%4)
 return h,safe
def pq(X,w,r,b):
 k=(1<<(b-1))-1;mu=fmt(X.mean(0))/255
 _,_,V=np.linalg.svd((X-mu)*w,full_matrices=False);V=V[:r]/w
 c=((X-mu)*w)@(V*w).T
 B=V*np.max(abs(c),axis=0)[:,None];grid=np.array(np.meshgrid(*([np.arange(-k,k+1)]*r),indexing='ij')).reshape(r,-1).T
 best=None
 for i in range(3):
  Bq=np.clip(np.rint(B*127),-127,127)/127
  pred=np.clip(mu+(grid/k)@Bq,0,1);e=(((X[:,None]-pred[None])*w)**2).sum(-1);idx=e.argmin(-1);loss=e[np.arange(len(X)),idx].sum()
  if best is None or loss<best[0]:best=(loss,mu.copy(),Bq.copy(),grid[idx].copy(),pred[idx].copy())
  A=np.column_stack((np.ones(len(X)),grid[idx]/k));M=np.linalg.lstsq(A,X,rcond=None)[0];mu=fmt(M[0])/255;B=M[1:]
 return best[1:]
def dense(X,w,r,b):
 mu,B,Q,D=pq(X,w,r,b);k=(1<<(b-1))-1;h,safe=header(mu,B,Q,k)
 return D,h+pack_bits(Q+k,b),safe,mu,B,Q
def sparse(X,w,b,s,frac,base=None):
 # Single base coordinate, second sparse coordinate at same 3/4-bit precision.
 D,p,safe,mu,B,Q=base if base is not None else dense(X,w,1,b)
 k=(1<<(b-1))-1;E=X-(mu+Q/k@B);loss=((E*w)**2).sum(-1);m=max(1,int(len(X)*frac));idx=np.argsort(-loss)[:m]
 _,_,V=np.linalg.svd(E[idx]*w,full_matrices=False);v=V[0]/w;t=(E*w)@(v*w);v=np.clip(np.rint(v*np.max(abs(t[idx]))*127),-127,127)/127
 coeff=np.arange(-k,k+1);base_raw=mu+Q/k@B;Y=np.clip(base_raw[:,None,:]+coeff[None,:,None]/k*v[None,None,:],0,1)
 ee=(((X[:,None,:]-Y)*w)**2).sum(-1);j=ee.argmin(-1);improv=ee[:,k]-ee[np.arange(len(X)),j]
 take=np.argsort(-improv)[:m];R=np.zeros(len(X),int);R[take]=coeff[j[take]];R[improv<=1e-12]=0
 B2=np.concatenate((B,v[None]),0);Q2=np.column_stack((Q,R));D=np.clip(mu+Q2/k@B2,0,1);h,safe=header(mu,B2,Q2,k)
 # Hierarchical 4x4 groups, outer 16-bit occupancy, record mask+prefix. Encode correction codes only for nonzero pixels.
 groups=max(1,s//4);outer=0;recs=[];codes=[]
 for gy in range(groups):
  for gx in range(groups):
   g=gy*groups+gx;mask=0;vals=[];ss=min(4,s)
   for iy in range(ss):
    for ix in range(ss):
     r=R[(gy*ss+iy)*s+gx*ss+ix]
     if r:mask|=1<<(iy*ss+ix);vals.append(r+k)
   if mask:
    outer|=1<<g;recs.append(mask|(len(codes)<<16));codes.extend(vals)
 payload=h+pack_bits(Q+k,b)+struct.pack('<I',outer)+b''.join(struct.pack('<I',r) for r in recs)+pack_bits(codes,b)
 return D,payload,safe,len(codes),len(recs)
def decode_payload(p,mode,s,D,pix):
 # modes const, d1,d2, sparse; rank/mode/bit fields are fixed in descriptor mode map
 typ,b=mode;k=(1<<(b-1))-1
 r=0 if typ=='constant' else 1 if typ=='rank1' else 2;hw=ceil((D*(r+1)+1)/4)*4
 mu=np.frombuffer(p[:D],np.uint8)/255
 B=np.frombuffer(p[D:D*(r+1)],np.int8).reshape(r,D)/127
 if typ=='constant':return mu
 if typ=='sparse':
  base=read_bits(p[hw:],pix*b,b)-k;after=hw+ceil(s*s*b/32)*4
  outer=int.from_bytes(p[after:after+4],'little');y,x=divmod(pix,s);ss=min(4,s);groups=max(1,s//4)
  g=(y//ss)*groups+x//ss;u=(y%ss)*ss+x%ss;res=0
  if outer&(1<<g):
   i=(outer&((1<<g)-1)).bit_count();rec=int.from_bytes(p[after+4+4*i:after+8+4*i],'little');mask=rec&65535
   if mask&(1<<u):
    rank=(rec>>16)+(mask&((1<<u)-1)).bit_count();off=after+4+4*outer.bit_count()
    res=read_bits(p[off:],rank*b,b)-k
  return np.clip(mu+np.array([base,res])/k@B,0,1)
 return np.clip(mu+np.array([read_bits(p[hw:],(pix*r+j)*b,b)-k for j in range(r)])/k@B,0,1)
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
MODE={('constant',3):0,('rank1',3):1,('rank1',4):2,('rank2',3):3,('rank2',4):4,('sparse',3):5,('sparse',4):6,('astc4',0):7,('astc8',0):8,('raw',0):9}
INV={v:k for k,v in MODE.items()}
def expand(X,act,const):
 Q=np.broadcast_to(const,(len(X),9)).copy();Q[:,act]=X;return Q
def candidate(T,act,const,mode,data,payload,safe,**kw):
 Q=expand(data,act,const).reshape(T.shape) if data.shape[-1]!=9 or not kw.get('native',False) else data.reshape(T.shape)
 # Native caller distinct: data already 9 channels; active count=9 makes expand identical.
 mse=float(np.mean(((T-Q)*W)**2))
 m=metrics(T,Q,ANGLES_T);loss=mse+3*m['shade']**2
 return {'mode':mode,'Q':Q,'payload':payload,'bytes':len(payload) if isinstance(payload,bytes) else sum(map(len,payload)), 'safe':safe,'loss':loss,'metrics':m,**kw}
def quality_ok(m,ref):
 # Local, hard training gate relative to lower-res BC; exact point alpha class.
 return m['alpha_class']==0 and m['normal_p99']<=max(2,1.2*ref['normal_p99']) and m['rough']<=max(.02,1.1*ref['rough']) and m['metal']<=max(.02,1.1*ref['metal']) and m['ao']<=max(.02,1.1*ref['ao']) and m['rgb']<=max(.02,1.1*ref['rgb']) and m['shade']<=max(.01,1.1*ref['shade'])
def choices(T,act,const,A4,A8,dim,s,x,y):
 X=T.reshape(-1,9)[:,act];w=W[act];D=len(act);out=[]
 mu=fmt(X.mean(0))/255
 h,safe=header(mu,np.empty((0,D)),np.zeros((len(X),0),int),1)
 out.append(candidate(T,act,const,('constant',3),np.broadcast_to(mu,X.shape),h,safe))
 for b in [3,4]:
  if len(X)>1 and D:
   B=dense(X,w,1,b);out.append(candidate(T,act,const,('rank1',b),B[0],B[1],B[2]))
   if len(X)>1 and D>=2:
    Q=dense(X,w,2,b);out.append(candidate(T,act,const,('rank2',b),Q[0],Q[1],Q[2]))
    if s>=4:
     for f in [.06,.15,.3]:
      P=sparse(X,w,b,s,f,B);out.append(candidate(T,act,const,('sparse',b),P[0],P[1],P[2],density=P[3]/len(X),groups=P[4]))
 for bs,A in [(4,A4),(8,A8)]:
  dec,_,blocks=A;p=[groups_extract(bb,dim,s,x,y,bs) for bb in blocks]
  out.append(candidate(T,act,const,(f'astc{bs}',0),dec[y:y+s,x:x+s].reshape(-1,9),p,False,native=True))
 raw=fmt(X).tobytes();raw+=bytes((-len(raw))%4);out.append(candidate(T,act,const,('raw',0),fmt(X)/255,raw,False))
 return out
def dp_pick(options,budgets,strict):
 # Exact finite multiple-choice knapsack at 4-byte granularity; bytes include payload,
 # descriptor/metadata overhead deducted before DP. Pareto within each tile.
 cap=max(budgets)//4;dp=np.full(cap+1,np.inf);dp[0]=0.;history=[]
 for opts in options:
  allowed=[j for j,c in enumerate(opts) if c['ok'] or not strict]
  if not allowed:return [None]*len(budgets)
  q=np.full(cap+1,np.inf);h=np.full(cap+1,-1,np.int16)
  for j in allowed:
   C=opts[j];w=C['bytes']//4;assert C['bytes']%4==0
   if w>cap:continue
   t=dp[:cap+1-w]+C['loss_weighted'];use=t<q[w:]
   q[w:][use]=t[use];h[w:][use]=j
  dp=q;history.append(h)
 out=[]
 for B in budgets:
  i=int(np.argmin(dp[:B//4+1]))
  if not np.isfinite(dp[i]):out.append(None);continue
  seq=[]
  for opts,h in zip(options[::-1],history[::-1]):
   j=int(h[i]);assert j>=0;seq.append(j);i-=opts[j]['bytes']//4
  assert i==0;out.append(seq[::-1])
 return out
def astc_header(bs,w,h):
 return b'\x13\xab\xa1\x5c'+bytes([bs,bs,1])+w.to_bytes(3,'little')+h.to_bytes(3,'little')+bytes([1,0,0])
def check_atlas(selected,bs,s,opaque):
 # Actual compressed fallback bank: append independently compressed blocks in
 # a single-row atlas, no repeated tiles or scan. Decode official bitstream.
 if not selected:return 0
 side=max(s,bs);n=len(selected);bw=ceil(s/bs);p0=selected[0]['payload'];dec=[]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for j in range(len(p0)):
   rows=[]
   for yy in range(bw):
    rows.append(b''.join(c['payload'][j][16*bw*yy:16*bw*(yy+1)] for c in selected))
   data=b''.join(rows);assert len(data)==16*bw*bw*n
   (t/'a.astc').write_bytes(astc_header(bs,side*n,side)+data)
   subprocess.run([str(ASTC),'-ds' if j==0 else '-dl',str(t/'a.astc'),str(t/'out.png'),'-j','1','-silent'],check=True,capture_output=True)
   dec.append(np.asarray(Image.open(t/'out.png').convert('RGBA')).astype(float)/255)
 c=dec[0];q=dec[1];A=np.concatenate((linear(c[:,:,:3]),q[:,:,:4],c[:,:,3:4],np.ones((side,side*n,1))),-1) if opaque else np.concatenate((linear(c[:,:,:3]),q[:,:,:2],dec[2][:,:,[1,2,0]],c[:,:,3:4]),-1)
 for j,c in enumerate(selected):assert np.max(abs(A[:s,j*side:j*side+s]-c['Q']))<1e-12
 return n
def packed_decode(M,locs,options,sel,act,const,opaque,verify_atlas=True):
 # A 28-bit word offset or atlas tile ID + 4-bit mode in each tile descriptor.
 payload=bytearray();desc=[];out=[np.empty_like(a) for a in M];banks={};safe=0;random_reads=0;maxerr=0;modecounts={};sparse_px=0
 for (l,y,x,s),opts,j in zip(locs,options,sel):
  c=opts[j];mode=c['mode'];m=MODE[mode];Q=c['Q'];modecounts[str(mode)]=modecounts.get(str(mode),0)+1
  if mode[0].startswith('astc'):
   bank=banks.setdefault((l,mode[0],s),[]);idx=len(bank);bank.append(c);off=idx
  else:
   off=len(payload)//4;payload.extend(c['payload'])
  assert off<(1<<28);desc.append((m<<28)|off);safe+=c['safe'];sparse_px+=int(round(c.get('density',0)*s*s));out[l][y:y+s,x:x+s]=Q
 # Independent decode from global descriptor + payload, no tile length table.
 for i,(l,y,x,s) in enumerate(locs):
  d=desc[i];mode=INV[d>>28];off=d&((1<<28)-1);e=out[l][y:y+s,x:x+s]
  if mode[0].startswith('astc'):continue
  p=memoryview(payload)[off*4:]
  for pix in [0,s*s-1]+list(np.random.default_rng(i+17).integers(0,s*s,min(4,s*s))):
   if mode[0]=='raw':X=np.frombuffer(p[pix*len(act):(pix+1)*len(act)],np.uint8)/255
   else:X=decode_payload(p,mode,s,len(act),pix)
   q=expand(X[None,:],act,const)[0];maxerr=max(maxerr,float(np.max(abs(q-e.reshape(-1,9)[pix]))));random_reads+=1
 assert maxerr<1e-12
 n_atlas=0
 if verify_atlas:
  for (l,mode,s),bank in banks.items():
   n_atlas+=check_atlas(bank,int(mode[4:]),s,opaque)
 return out,dict(payload_bytes=len(payload)+sum(c['bytes'] for b in banks.values() for c in b),descriptor_bytes=4*len(desc),safe_tiles=safe,modecounts=modecounts,sparse_corrected_texels=sparse_px,random_reads=random_reads,max_serial_err=maxerr,actual_astc_atlas_tiles=n_atlas)
def run_fixture(name,A):
 M=chain(A);opaque=bool(np.all(A[:,:,8]==1))
 active=np.where(np.ptp(A.reshape(-1,9),axis=0)>1e-12)[0];const=A[0,0].copy()
 # Use exact representable 8-bit constants only; other uniform channels remain active.
 active=np.union1d(active,np.where(abs(const-fmt(const)/255)>1e-12)[0]);const=fmt(const)/255
 if len(active)==0:active=np.array([0])
 bcf=[bc(a,opaque) for a in M];bch=bcf[1:]
 ast4=[astc(a,4,opaque) for a in M];ast6=[astc(a,6,opaque) for a in M];ast8=[astc(a,8,opaque) for a in M]
 BCfull=sum(x[1] for x in bcf);BChalf=sum(x[1] for x in bch);A4=sum(x[1] for x in ast4);A6=sum(x[1] for x in ast6);A8=sum(x[1] for x in ast8)
 locs=[];opts=[]
 for l,a in enumerate(M):
  n=len(a);s=min(n,16);base=resize(bch[max(0,l-1)][0],n)
  for y in range(0,n,s):
   for x in range(0,n,s):
    T=a[y:y+s,x:x+s];R=metrics(T,base[y:y+s,x:x+s],ANGLES_T);C=choices(T,active,const,ast4[l],ast8[l],n,s,x,y)
    for c in C:
     c['ok']=quality_ok(c['metrics'],R);c['loss_weighted']=c['loss']*s*s/(n*n)
    locs.append((l,y,x,s));opts.append(C)
 # 4 B tile descriptor. reserve 16 B material constants/map + 32 B/level addressing + 16 B per potential ASTC bank mode for rectangle dimensions.
 overhead=16+64*len(M)+4*len(locs)
 limits=[BChalf,BCfull//2,A8,A6,A4];budgets=[max(0,l-overhead) for l in limits]
 sel=dp_pick(opts,budgets,True);free=dp_pick(opts,budgets,False)
 rng=np.random.default_rng(1291);uv=rng.random((4096,2));lod=rng.uniform(0,4,4096);ref=tri(M,uv,lod)
 def score(Q,bytes,shift=0,extra=None):
  p=resize(Q[0],len(A)) if shift else Q[0];r={'bytes':bytes,'point':metrics(A,p,ANGLES_V),'trilinear':metrics(ref,tri(Q,uv,np.maximum(lod-shift,0)),ANGLES_V)}
  if extra:r.update(extra)
  return r
 res={'active_channels':active.tolist(),'opaque':opaque,'overhead':overhead,'baseline':{'BC-full':score([v[0] for v in bcf],BCfull),'BC-half':score([v[0] for v in bch],BChalf,1),'ASTC4':score([v[0] for v in ast4],A4),'ASTC6':score([v[0] for v in ast6],A6),'ASTC8':score([v[0] for v in ast8],A8)},'hybrid':{}}
 # Uniform rank1/rank2 controls (same global constant mask/descriptor accounting).
 for mode in [('rank1',3),('rank1',4),('rank2',3),('rank2',4)]:
  chosen=[]
  for C in opts:
   q=next((j for j,c in enumerate(C) if c['mode']==mode),None)
   chosen.append(q if q is not None else 0)
  Q,info=packed_decode(M,locs,opts,chosen,active,const,opaque,False);res['hybrid'][str(mode)]=score(Q,info['payload_bytes']+overhead,extra=info)
 for b,S,F in zip(limits,sel,free):
  for strict,seq in [(True,S),(False,F)]:
   key=f'{b}-'+('strict' if strict else 'free')
   if seq is None:res['hybrid'][key]=None;continue
   Q,info=packed_decode(M,locs,opts,seq,active,const,opaque,strict)
   info['training_tiles_passing']=sum(C[j]['ok'] for C,j in zip(opts,seq));info['tiles']=len(opts);info['budget']=b
   res['hybrid'][key]=score(Q,info['payload_bytes']+overhead,extra=info)
 return res
if __name__=='__main__':
 import sys
 out={}
 for name,A in fixtures():
  if len(sys.argv)>1 and not any(k in name for k in sys.argv[1:]):continue
  R=run_fixture(name,A);out[name]=R
  print(name,'base',[(m,x['bytes'],round(x['trilinear']['shade'],5)) for m,x in R['baseline'].items()],flush=True)
  print('hyb',[(m,None if x is None else (x['bytes'],round(x['trilinear']['shade'],5),round(x['point']['normal_p99'],2),x['modecounts'])) for m,x in R['hybrid'].items() if 'strict' in m],flush=True)
  print('ROW='+json.dumps({name:R}),flush=True)
 print('RESULTS='+json.dumps(out))

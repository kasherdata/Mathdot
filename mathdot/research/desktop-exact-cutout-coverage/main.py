"""Desktop exact binary cutout coverage witness. Original authored synthetic data only.
Run: python main.py prepare .; godot ... native.gd; python main.py eval .
BC3/BC1/BC5 Pillow actual; BC7 compiled pinned MIT independent Pillow decode.
"""
import sys,os,json,io,ctypes as C,struct,hashlib,time,base64
from pathlib import Path
from math import ceil
import numpy as np
import reference as R
import advanced as A
import witness as W
P=Path(sys.argv[2] if len(sys.argv)>2 else '.').resolve();N=128
MASKS=['cutout','foliage','needles','checker','sparse','partial']
def source(k):
 a=R.synth('cutout');y,x=np.mgrid[:N,:N];u=(x+.5)/N;v=(y+.5)/N
 if k=='foliage':
  m=np.zeros((N,N),bool)
  for cx,cy,ang in [(.22,.18,.8),(.47,.35,-.75),(.73,.62,.6),(.41,.79,-.65),(.85,.3,.9)]:
   X=u-cx;Y=v-cy;c=np.cos(ang);s=np.sin(ang)
   m|=((c*X+s*Y)/.19)**2+((-s*X+c*Y)/.055)**2<1
  a[:,:,8]=m
 if k=='needles':
  m=np.zeros((N,N),bool)
  for i in range(13):
   m|=(abs(v-.12-i*.055-.18*np.sin(2*np.pi*(u+.09*i)))<.006+.002*(i%3))&(u>.05)&(u<.95)
  a[:,:,8]=m
 if k=='checker':a[:,:,8]=((x+y)%2==0)
 if k=='sparse':a[:,:,8]=(np.random.default_rng(77).random((N,N))<.065)
 if k=='partial':a[:,:,8]=.25+.5*a[:,:,8]
 return a
def alpha_counts(a):
 if not np.isfinite(a).all() or not np.all((a==0)|(a==1)):return None
 c=a.astype(np.uint32);out=[];payload=[];offset=[]
 while True:
  l=len(out);out.append(c.astype(float)/(4**l));bits=2*l+1;v=W.pack_fields([(int(q),bits) for q in c.ravel()]);offset.append(sum(map(len,payload)));payload.append(v)
  d=np.array([W.extract(v,j*bits,bits) for j in range(c.size)]).reshape(c.shape)
  assert np.array_equal(d,c)
  if len(c)==1:break
  n=len(c);c=c.reshape(n//2,2,n//2,2).sum((1,3)).astype(np.uint32)
 return out,b''.join(payload),offset
BC7_COMPARE={'pixels':0,'max_byte_difference':0,'nonzero_components':0};CACHE={}
LIB=None
if (P/'bc7-wrapper.so').exists():
 LIB=C.CDLL(str(P/'bc7-wrapper.so'));fn=LIB.encode_bc7_rgba;fn.restype=C.c_int;fn.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_int]
def block(a,fmt,perceptual=False):
 n=len(a);src=np.ascontiguousarray(R.fmt(a));key=(fmt,bool(perceptual),src.shape,hashlib.sha256(src.tobytes()).hexdigest())
 if key in CACHE:return CACHE[key]
 if fmt=='BC7':
  assert LIB is not None,'BC7 actual compiled encoder unavailable'
  size=ceil(n/4)**2*16;bits=np.zeros(size,np.uint8);dec=np.empty_like(src)
  count=fn(src.ctypes.data,n,bits.ctypes.data,dec.ctypes.data,int(perceptual),2);assert count==size
  p=max(n,4);buf=io.BytesIO();R.Image.fromarray(np.zeros((p,p,4),np.uint8)).save(buf,format='DDS',pixel_format='DXT5');h=bytearray(buf.getvalue()[:128]);h[84:88]=b'DX10';struct.pack_into('<I',h,12,n);struct.pack_into('<I',h,16,n);struct.pack_into('<I',h,20,size)
  z=np.asarray(R.Image.open(io.BytesIO(bytes(h)+struct.pack('<5I',98,3,0,1,0)+bits.tobytes())).convert('RGBA'))
  e=abs(z.astype(int)-dec.astype(int));BC7_COMPARE['pixels']+=n*n;BC7_COMPARE['max_byte_difference']=max(BC7_COMPARE['max_byte_difference'],int(e.max()));BC7_COMPARE['nonzero_components']+=int(np.sum(e!=0));assert e.max()==0
  ans=(dec.astype(float)/255,size,bits.tobytes())
 else:
  p=max(n,4);q=np.pad(src,((0,p-n),(0,p-n),(0,0)),mode='edge');buf=io.BytesIO();R.Image.fromarray(q).save(buf,format='DDS',pixel_format=fmt);raw=buf.getvalue();hdr=148 if raw[84:88]==b'DX10' else 128;z=np.asarray(R.Image.open(buf)).astype(float)/255;size=len(raw)-hdr;assert size==ceil(n/4)**2*(8 if fmt=='DXT1' else 16)
  ans=(z[:n,:n],size,raw[hdr:])
 CACHE[key]=ans;return ans
def native(a,mode,alpha):
 n=len(a);opaque=alpha is None
 if mode=='BC':
  c=block(R.srgb(a[:,:,:3]) if opaque else np.concatenate((R.srgb(a[:,:,:3]),alpha[...,None]),-1),'DXT1' if opaque else 'DXT5');v=block(a[:,:,[3,4,4]],'BC5');o=block(a[:,:,[7,5,6]],'DXT1')
  out=np.concatenate((R.linear(c[0][:,:,:3]),v[0][:,:,:2],o[0][:,:,[1,2,0]],np.ones((n,n,1)) if opaque else c[0][:,:,3:4]),-1)
 elif mode=='BC7':
  c=block(np.concatenate((R.srgb(a[:,:,:3]),a[:,:,7:8] if opaque else alpha[...,None]),-1),'BC7',True);v=block(a[:,:,[3,4,5,6]],'BC7')
  if opaque:o=None;ao=c[0][:,:,3:4]
  else:o=block(a[:,:,[7,7,7]],'DXT1');ao=o[0][:,:,:1]
  out=np.concatenate((R.linear(c[0][:,:,:3]),v[0],ao,np.ones((n,n,1)) if opaque else c[0][:,:,3:4]),-1)
 else:raise ValueError(mode)
 elems=[c,v]+([o] if o is not None else []);return out,sum(q[1] for q in elems),[q[2] for q in elems]
def exact_full(M,nativechain,shift,al):
 out=[]
 for l,a in enumerate(M):
  q=R.resize(nativechain[max(shift,l)][0],len(a)) if l<shift else nativechain[l][0].copy()
  q[:,:,8]=al[l];out.append(q)
 return out
# separate exact alpha uses actual ideal mip counts; all candidate alpha chains exact at point.
def shape_queries():
 rng=np.random.default_rng(920);uv=rng.random((4096,2));lod=rng.uniform(0,7,4096);theta=rng.uniform(0,2*np.pi,len(uv));d=np.stack((np.cos(theta),np.sin(theta)),-1);mov=.17/N*d
 return uv,lod,d,mov
UV,LOD,D,MOVE=shape_queries()
def aniso(M,uv,lod,d,ratio):
 p=np.zeros((len(uv),9))
 for t in (np.arange(8)+.5)/8-.5:p+=R.tri(M,uv+t*d*(2**lod*ratio/N)[:,None],lod)/8
 return p
def sample_native(chain,uv,lod,shift,ratio=1,d=D):
 lod2=np.maximum(lod-shift,0)
 if ratio==1:return R.tri(chain,uv,lod2)
 p=np.zeros((len(uv),9))
 for t in (np.arange(8)+.5)/8-.5:p+=R.tri(chain,uv+t*d*(2**lod*ratio/N)[:,None],lod2)/8
 return p
def model(M,chain,shift,exact):
 def samp(uv,lod,ratio=1,d=D):
  out=sample_native(chain,uv,lod,shift,ratio,d)
  if exact is not None:
   # Alpha uses independent full authored chain not lower material resolution.
   out[:,8]=(R.tri(M,uv,lod) if ratio==1 else aniso(M,uv,lod,d,ratio))[:,8]
  return out
 return samp
def metric(M,samp,point):
 target=R.tri(M,UV,LOD);out=samp(UV,LOD);d={'point':R.metrics(M[0],point,R.ANGLES_V),'tri':R.metrics(target,out,R.ANGLES_V)}
 for ratio in [4,8]:
  t=aniso(M,UV,LOD,D,ratio);q=samp(UV,LOD,ratio);d['aniso'+str(ratio)]=R.metrics(t,q,R.ANGLES_V)
 a=R.tri(M,UV+MOVE,LOD);b=samp(UV+MOVE,LOD)
 d['motion_alpha_delta_rmse']=float(np.sqrt(np.mean(((a[:,8]-target[:,8])-(b[:,8]-out[:,8]))**2)))
 d['motion_class_delta_errors']=int(np.sum(((a[:,8]>=.5)!=(target[:,8]>=.5))!=((b[:,8]>=.5)!=(out[:,8]>=.5))))
 z=np.stack([R.shade(a,p)-R.shade(target,p) for p in R.ANGLES_V]);s=np.stack([R.shade(b,p)-R.shade(out,p) for p in R.ANGLES_V]);d['motion_shade_delta_rmse']=float(np.sqrt(np.mean((z-s)**2)))
 # Same triangle, same 4 predetermined subpixel offsets; actual alpha-to-coverage is device-specific.
 rng=np.random.default_rng(192);uv=rng.random((2048,2));lod=rng.uniform(0,6,len(uv));ms=[(-.125,-.375),(.375,-.125),(-.375,.125),(.125,.375)];rr=[];qq=[];aa=[];bb=[]
 for x,y in ms:
  w=uv+np.stack((x*2**lod/N,y*2**lod/N),-1);inside=(w[:,0]>=0)&(w[:,1]>=0)&(w.sum(-1)<=1)
  t=R.tri(M,w,lod)[:,8];q=samp(w,lod,1,D[:len(w)])[:,8]
  rr.append(inside&(t>=.5));qq.append(inside&(q>=.5));aa.append(inside*np.rint(4*t)/4);bb.append(inside*np.rint(4*q)/4)
 rr=np.stack(rr);qq=np.stack(qq);aa=np.stack(aa);bb=np.stack(bb)
 d['msaa4_scissor_sample_class_errors']=int(np.sum(rr!=qq));d['msaa4_scissor_coverage_mae']=float(np.mean(abs(rr.mean(0)-qq.mean(0))))
 d['ideal_4level_a2c_proxy_mae']=float(np.mean(abs(aa.mean(0)-bb.mean(0))))
 return d
def strict(q,base):
 # Predeclared quality gate relative to strongest half-native per metric plus absolute floors/caps.
 # Coverage must match exactly in CPU model across all scenarios.
 if q['motion_class_delta_errors'] or q['msaa4_scissor_sample_class_errors']:return False
 for k in ['point','tri','aniso4','aniso8']:
  m=q[k];b=base[k]
  if m['alpha_class'] or m['normal_p99']>min(10,max(2,1.1*b['normal_p99'])) or m['shade']>min(.005,max(.001,1.1*b['shade'])):return False
  if any(m[j]>min(.03,max(.015,1.1*b[j])) for j in ['rgb','rough','metal','ao']):return False
 return True
def float32_alpha(M,UV,LOD):
 # Explicit separate-rounded F32 point-coordinate/filter arithmetic, no native texture rounding assertion.
 uv=UV.astype(np.float32);lod=LOD.astype(np.float32);n0=len(M[0]);L=np.floor(np.clip(lod,0,len(M)-1)).astype(int);f=lod-L.astype(np.float32);out=np.zeros(len(uv),np.float32);wide=np.zeros(len(uv),float)
 def sample(q,xy):
  n=len(q);p=xy*np.float32(n)-np.float32(.5);ii=np.floor(p).astype(np.int64);w=p-ii.astype(np.float32);x=ii[:,0]%n;y=ii[:,1]%n;xx=(x+1)%n;yy=(y+1)%n
  a=q[y,x,8].astype(np.float32);b=q[y,xx,8].astype(np.float32);c=q[yy,x,8].astype(np.float32);d=q[yy,xx,8].astype(np.float32)
  t=a+(b-a)*w[:,0];v=c+(d-c)*w[:,0];return t+(v-t)*w[:,1]
 for i in range(len(M)):
  q=L==i
  if q.any():
   a=sample(M[i],uv[q]);b=sample(M[min(i+1,len(M)-1)],uv[q]);out[q]=a+(b-a)*f[q]
 wide=R.tri(M,uv.astype(float),lod.astype(float))[:,8]
 return out,wide
def float_gate(M):
 # Random and threshold-rich dyadic point/mip boundary cases.
 y,x=np.mgrid[:N,:N];u=np.stack(((x+.5)/N,(y+.5)/N),-1).reshape(-1,2)
 uv=np.concatenate((UV,u,u+np.array([.5/N,0]),u+np.array([.5/N,.5/N])));lod=np.concatenate((LOD,np.zeros(len(u)),np.zeros(len(u)),np.ones(len(u))))
 a,b=float32_alpha(M,uv,lod);delta=abs(a.astype(float)-b);bad=(a>=.5)!=(b>=.5);unc=abs(a-.5)<=2e-6
 return {'queries':len(a),'max_abs':float(delta.max()),'class_mismatches':int(bad.sum()),'uncertain_within_2e-6':int(unc.sum()),'mismatches_outside_diagnostic_band':int(np.sum(bad&~unc)),'reference_exact_half_ties':int(np.sum(b==.5))}
def prepare():
 for k in MASKS:
  a=source(k);R.Image.fromarray(R.fmt(np.concatenate((R.srgb(a[:,:,:3]),a[:,:,8:9]),-1))).save(P/(k+'.png'))
def run():
 nalpha=json.loads((P/'native-alpha.json').read_text());out={}
 mode_list=['BC','BC7'] if LIB else ['BC'];base_src=source('cutout');M0=R.chain(base_src)
 act=list(range(9));cfgs=[('vq',2,'joint',16,3,2),('vq',2,'joint',16,4,2),('vq',2,'joint',32,3,2),('vq',2,'joint',32,4,2)]
 opaque={mode:[native(a,mode,None) for a in M0] for mode in mode_list}
 # Other source channels identical across the first five masks; fit codec once per mode.
 VQ={}
 for mode in mode_list:
  for cfg in cfgs:
   Q,I=A.candidate(M0,opaque[mode][2:],act,cfg,2,True);VQ[(mode,str(cfg))]=(Q,I)
 for k in MASKS:
  src=source(k);bit=alpha_counts(src[:,:,8])
  if bit is None:out[k]={'refused':'not finite binary alpha'};continue
  M=R.chain(src);al,payload,off=bit;assert all(np.array_equal(q[:,:,8],a) for q,a in zip(M,al));alpha_bytes=len(payload)+4*len(al)
  d={'alpha_bytes':alpha_bytes,'payload_b64':base64.b64encode(payload).decode(),'offsets':off,'native':{},'exact':{},'float32':float_gate(M),'source_base_coverage':float(src[:,:,8].mean()),'reference_mip_scissor':[float(np.mean(a>=.5)) for a in al]}
  for mode in mode_list:
   for mips in ['plain','preserve']:
    chain=[native(a,mode,np.array(v,float).reshape(len(a),len(a))/255) for a,v in zip(M,nalpha[k][mips])]
    for shift in [0,1]:
     C=[q[0] for q in chain[shift:]];pt=R.resize(C[0],N) if shift else C[0];q=metric(M,model(M,C,shift,None),pt);q['bytes']=sum(z[1] for z in chain[shift:]);q['mip_scissor_fraction']=[float(np.mean(z[:,:,8]>=.5)) for z in C];d['native'][f'{mode}-{mips}-shift{shift}']=q
   for shift in [0,1,2]:
    C=exact_full(M,opaque[mode],shift,al)
    # For material lower-res native filter, independent full alpha; use real native texture chain for material metrics.
    nativeC=[x[0] for x in opaque[mode][shift:]];samp=model(M,nativeC,shift,True);q=metric(M,samp,C[0]);q['bytes']=sum(z[1] for z in opaque[mode][shift:])+alpha_bytes+16;q['alpha_storage_bytes']=alpha_bytes;q['mode']='native material + independent exact packed alpha';d['exact'][f'{mode}-split-shift{shift}']=q
   for cfg in cfgs:
    Q,I=VQ[(mode,str(cfg))];C=[x.copy() for x in Q]; 
    for l,z in enumerate(C):z[:,:,8]=al[l]
    q=metric(M,model(M,C,0,None),C[0]);q.update(I);d['exact'][f'{mode}-vq{cfg[3]}-{cfg[4]}']=q
  for name,q in d['exact'].items():
   # compare against both actual BC and BPTC half (best strict envelope requires gate vs every half baseline, choose ordinary plain/preserve).
   baselines=[v for n,v in d['native'].items() if n.endswith('shift1')];q['strict_all_half']=all(strict(q,b) for b in baselines);q['within_half_bc_budget']=q['bytes']<=d['native']['BC-plain-shift1']['bytes']
   # Keep stronger local gate from parent previous work for selected budget candidates.
   if name.find('vq')!=-1:
    md=name.split('-')[0];cfg=next(c for c in cfgs if ('vq'+str(c[3])+'-'+str(c[4])) in name)
    Q,I=VQ[(md,str(cfg))];C=[z.copy() for z in Q]
    for l,x in enumerate(C):x[:,:,8]=al[l]
    half=[native(a,'BC',a[:,:,8])[0] for a in M[1:]]
    q.update(A.local_tile_pass(M,C,half))
  out[k]=d
  (P/(k+'-result.json')).write_text(json.dumps(d,indent=2,allow_nan=False))
  print(k,[(name,v['bytes'],v['strict_all_half'],v.get('local_all_pass')) for name,v in d['exact'].items()],d['float32'],flush=True)
 (P/'summary.json').write_text(json.dumps({'BC7_compare':BC7_COMPARE,'mode_list':mode_list,'rows':{k:({'native':{n:v['bytes'] for n,v in d['native'].items()},'exact':{n:{'bytes':v['bytes'],'strict_all_half':v['strict_all_half'],'local':v.get('local_all_pass')} for n,v in d['exact'].items()},'float32':d['float32']} if 'native' in d else d) for k,d in out.items()}},indent=2))
if sys.argv[1]=='prepare':prepare()
elif sys.argv[1]=='eval':run()

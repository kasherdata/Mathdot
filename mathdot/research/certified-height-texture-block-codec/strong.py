"""Stronger native-format BC4 endpoint search and filter-friendly local affine R8 alternative."""
import sys,json,ctypes as C,hashlib,io,math
from pathlib import Path
import numpy as np
import height_codec as H
from PIL import Image
P=Path(sys.argv[1]).resolve();H.P=P
lib=C.CDLL(str(P/'bc4-opt.so'));fn=lib.encode_bc4_opt;fn.restype=C.c_int;fn.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_int]
def optbc4(a,objective):
 src=np.ascontiguousarray(a,dtype=np.float64);n=len(a);size=((n+3)//4)**2*8;b=np.zeros(size,np.uint8);q=np.empty_like(src)
 assert fn(src.ctypes.data,n,b.ctypes.data,q.ctypes.data,objective)==size
 # Independently decode exact rational palette from valid emitted native BC4 bits.
 w=(n+3)//4;d=np.zeros((w*4,w*4),float)
 for j in range(w*w):
  x,y=j%w*4,j//w*4;z=b[j*8:j*8+8].tobytes();a0,a1=z[:2];idx=int.from_bytes(z[2:],'little')
  pal=[257*a0,257*a1]+([((7-k)*a0+k*a1)*257/7 for k in range(1,7)] if a0>a1 else [((5-k)*a0+k*a1)*257/5 for k in range(1,5)]+[0,65535])
  for k in range(16):d[y+k//4,x+k%4]=pal[(idx>>(3*k))&7]
 assert np.array_equal(q,d[:n,:n])
 # Pillow actual BC5 native decoder accepts same payload duplicated as two channels.
 p=max(n,4);buf=io.BytesIO();Image.fromarray(np.zeros((p,p,3),np.uint8)).save(buf,format='DDS',pixel_format='BC5');raw=buf.getvalue();hdr=148 if raw[84:88]==b'DX10' else 128;blocks=b''.join(b[j:j+8].tobytes()*2 for j in range(0,size,8));x=np.asarray(Image.open(io.BytesIO(raw[:hdr]+blocks)))[:n,:n,0].astype(float)*257
 return q,size,{'sha256':hashlib.sha256(b.tobytes()).hexdigest(),'pillow_diff_count_max':float(np.max(abs(q-x))),'pillow_decoded':x}
def uniform(a,B):
 n=len(a);B=min(B,n);g=n//B;codes=np.empty((n,n),np.uint8);meta=np.empty((g,g,2),'<u2');dec=np.empty_like(a);clamp=np.zeros((g,g),bool)
 for y in range(g):
  for x in range(g):
   s=np.s_[y*B:(y+1)*B,x*B:(x+1)*B];A=np.rint(a[s]).astype(np.int64);base=int(A.min());step=max(1,math.ceil((int(A.max())-base)/255));q=np.clip(np.rint((A-base)/step),0,255).astype(np.uint8);v=base+q.astype(np.int64)*step
   codes[s]=q;meta[y,x]=[base,step];dec[s]=np.minimum(v,65535);clamp[y,x]=bool(np.any(v>65535))
 # independent serialized point decode all texels
 cb=codes.tobytes();mb=meta.tobytes();D=np.empty_like(a)
 for y in range(n):
  for x in range(n):
   p=((y//B)*g+x//B)*4;q=int.from_bytes(mb[p:p+2],'little');s=int.from_bytes(mb[p+2:p+4],'little');D[y,x]=min(65535,q+cb[y*n+x]*s)
 assert np.array_equal(D,dec)
 return dec,len(cb)+len(mb)+16,codes,meta,clamp
def hybrid_sample(a,codes,meta,clamp,B,uv):
 n=len(a);B=min(B,n);g=n//B;p=uv*n-.5;i=np.floor(p).astype(int);f=p-i;x=i[:,0]%n;y=i[:,1]%n;x1=(x+1)%n;y1=(y+1)%n;u,v=f.T
 gx=x//B;gy=y//B;same=(gx==x1//B)&(gy==y1//B)&(~clamp[gy,gx])
 def blend(q):return (q[y,x]*(1-u)+q[y,x1]*u)*(1-v)+(q[y1,x]*(1-u)+q[y1,x1]*u)*v
 # Ideal hardware normalized sample then affine reconstruction; boundary manual decoded point.
 exact=blend(a);val=exact.copy();code=blend(codes.astype(float));val[same]=meta[gy[same],gx[same],0]+code[same]*meta[gy[same],gx[same],1]
 assert np.max(abs(val-exact),initial=0)<2e-10
 # Separate-rounded float32 normalized stored code + ideal F64 weighted sample; not device sampling.
 codef=blend((codes.astype(np.float32)/np.float32(255)).astype(float));r=exact.copy();r[same]=meta[gy[same],gx[same],0]+codef[same]*255*meta[gy[same],gx[same],1]
 return {'queries':len(uv),'interior':int(same.sum()),'manual_fallback':int((~same).sum()),'mean_code_texture_sample_calls':float(np.mean(np.where(same,1,4))),'ideal_max_count_error':float(np.max(abs(val-exact),initial=0)),'normalized_F32_input_max_count_error':float(np.max(abs(r-exact),initial=0))}
def run(name,src):
 ref=H.mips(src);old=json.loads((P/(name+'-result.json')).read_text());opt=[[],[]]
 for i in (0,1):
  for a in ref:opt[i].append(optbc4(a,i))
 ux={B:[uniform(a,B) for a in ref] for B in (8,16)}
 out={}
 rng=np.random.default_rng(729)
 for namep,prof in H.PROFILES.items():
  eps,deg,amp=prof;rows={};chains={}
  for j in (0,1):
   for actual in (False,True):
    k='BC4-opt-'+('minimax' if j else 'SSE')+('-actualPillow' if actual else '-ideal')
    z=[v[2]['pillow_decoded'] if actual else v[0] for v in opt[j]];L=[]
    for a,b,v in zip(ref,z,opt[j]):
     c=H.cert(a,b,amp);c.update({'bytes':v[1],'qualifies':c['height_max']<=eps and c['angle_bound_deg']<=deg,'payload_sha256':v[2]['sha256'],'pillow_diff_count_max':v[2]['pillow_diff_count_max']});L.append(c)
    rows[k]={'bytes':sum(v['bytes'] for v in L),'qualifies':all(v['qualifies'] for v in L),'levels':L};chains[k]=z
  for B in (8,16):
   k='affine-R8-'+str(B);L=[];z=[]
   for a,(q,b,c,m,cl) in zip(ref,ux[B]):
    r=H.cert(a,q,amp);r.update({'bytes':b,'qualifies':r['height_max']<=eps and r['angle_bound_deg']<=deg,'point_decode_checks':a.size,'clamped_blocks':int(cl.sum())})
    r['filter']=hybrid_sample(q,c,m,cl,B,rng.random((4096,2)));L.append(r);z.append(q)
   rows[k]={'bytes':sum(v['bytes'] for v in L),'qualifies':all(v['qualifies'] for v in L),'levels':L};chains[k]=z
  # Compare all previously measured valid mips with optimistic native endpoint search, keep actual R8.
  prev=old['profiles'][namep];options={k:v for k,v in prev.items() if 'levels' in v}|rows;routes=[]
  for l in range(len(ref)):
   routes.append(min([k for k,v in options.items() if v['levels'][l]['qualifies']],key=lambda k:options[k]['levels'][l]['bytes']))
  out[namep]={'new':rows,'best_route_with_optimistic_BC4':routes,'best_bytes':16+sum(options[k]['levels'][l]['bytes'] for l,k in enumerate(routes))}
  for k,v in rows.items():v['quality']=H.metrics(ref,chains[k],amp)
  print(name,namep,[(k,v['bytes'],v['qualifies']) for k,v in rows.items()],out[namep]['best_bytes'],routes,flush=True)
 (P/(name+'-strong.json')).write_text(json.dumps(out,indent=2,allow_nan=False))
names=['plane','smooth','pits','brick','weave','rough']
for k in names:
 if len(sys.argv)>2 and k not in sys.argv[2:]:continue
 run(k,H.synthetic(k))
for k,a in H.public():
 if len(sys.argv)>2 and k not in sys.argv[2:]:continue
 run(k,a)

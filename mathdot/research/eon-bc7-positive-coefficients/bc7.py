"""Actual native Godot BPTC BC7 encoding with independent Pillow BC7 DDS decode.
All procedural maps and exact EON coefficients from pinned fixture generator.
Run: python bc7.py --godot PATH_TO_GODOT [--write]
"""
from generate import *
from PIL import Image
import io,struct,tempfile,subprocess,argparse,shutil
from pathlib import Path
MAPS=['base','U','m','T','c','r']
def dds_decode(data,n):
 # Microsoft DDS_HEADER + DX10, BC7_UNORM (not SRGB), 2D single image.
 hdr=struct.pack('<7I',124,0x81007,n,n,len(data),0,0)+struct.pack('<11I',*([0]*11))
 hdr+=struct.pack('<8I',32,4,struct.unpack('<I',b'DX10')[0],0,0,0,0,0)
 hdr+=struct.pack('<5I',0x1000,0,0,0,0)+struct.pack('<5I',98,3,0,1,1)
 im=Image.open(io.BytesIO(b'DDS '+hdr+data)).convert('RGBA')
 return np.array(im)
def repad(A):
 n=len(A);p=max(n,4)
 if p==n:return A
 return np.tile(A,(p//n,p//n,1))
def encode_pass(root,inputs,engine,label):
 manifest=[]
 for key,A in inputs.items():
  n=len(A);P=repad(A)
  stem=label+'-'+key
  (root/(stem+'.rgba')).write_bytes(P.tobytes())
  manifest.append([stem,len(P)])
 (root/'manifest.json').write_text(json.dumps(manifest))
 result=subprocess.run([engine,'--headless','--path',str(root),'--script','res://codec.gd','--',str(root)],capture_output=True,text=True,check=True)
 print(result.stdout.strip(),flush=True)
 outputs={};bytes_out={};decode_max=0;decode_bad=0
 for key,A in inputs.items():
  stem=label+'-'+key;n=len(A);p=max(n,4)
  bits=(root/(stem+'.bc7')).read_bytes()
  dec=np.frombuffer((root/(stem+'.decoded')).read_bytes(),dtype=np.uint8).reshape(p,p,4)
  independent=dds_decode(bits,p)
  diff=abs(dec.astype(int)-independent.astype(int));decode_max=max(decode_max,int(diff.max()));decode_bad+=np.count_nonzero(diff)
  # Native decode selected, independent vendor-neutral CPU decoder is checked.
  outputs[key]=dec[:n,:n].copy();bytes_out[key]=bits
 print('independent Pillow BC7 decode',label,'max byte diff',decode_max,'different channel values',decode_bad,flush=True)
 return outputs,bytes_out
def to_rgba(A,scale):
 P=np.uint8(np.round(np.clip(A/scale,0,1)*255))
 if P.shape[-1]==3:P=np.concatenate([P,np.full((*P.shape[:-1],1),255,dtype=np.uint8)],axis=-1)
 return P
def build_levels():
 raw,exact,packed,gates=build()
 exact['r']=[]
 scales={};original={};targets={}
 for j,(r,c) in enumerate(maps()):
  R=np.repeat(r[...,None],3,axis=-1);L=[]
  for k in range(LEVELS):
   L.append(R)
   if k<LEVELS-1:R=mip(R)
  exact['r'].append(L)
  for name in MAPS:
   A=exact[name][j][0]
   scale=np.maximum(A.max((0,1)),1e-8) if name not in ['base','r'] else np.ones(A.shape[-1])
   scales[j,name]=scale
   for k,T in enumerate(exact[name][j]):
    key=f'{j}-{name}-{k}';targets[key]=T
    original[key]=to_rgba(T,scale)
 return exact,packed,gates,scales,targets,original
def decode_values(decoded,scales,targets):
 Dv={}
 for key,A in decoded.items():
  j,name,k=key.split('-');j=int(j);T=targets[key];Dv[key]=A[...,:T.shape[-1]].astype(float)/255*scales[j,name]
 return Dv
def compact_metadata(Dv,targets):
 delta={};gamma={};err={}
 for j in range(len(NAMES)):
  for name in ['U','m','T']:
   P=np.concatenate([Dv[f'{j}-{name}-{k}'].reshape(-1,3) for k in range(LEVELS)])
   R=np.concatenate([targets[f'{j}-{name}-{k}'].reshape(-1,3) for k in range(LEVELS)])
   delta[j,name]=np.maximum(0,np.max(P-R,axis=0))
   gamma[j,name]=np.clip(np.min(np.where(P>0,R/np.maximum(P,1e-30),1),axis=0),0,1)
   err[j,name]=np.sqrt(np.mean((P-R)**2))
 return delta,gamma,err
def build_decoded(Dv):
 out={name:[] for name in MAPS}
 for j in range(len(NAMES)):
  for name in MAPS:out[name].append([Dv[f'{j}-{name}-{k}'] for k in range(LEVELS)])
 return out
def score_query(j,uv,lod,V,L,exact,packed,Dv,Db,met,metb,scales,gates,quant='none'):
 O={n:sample(exact[n][j],uv,lod) for n in TEX}
 H={n:sample(packed[n][j],uv,lod,quant) for n in TEX}
 A={n:sample(Dv[n][j],uv,lod,quant) for n in TEX}
 B={n:sample(Db[n][j],uv,lod,quant) for n in TEX}
 def evaluate(X,physical=False):return evaluate_sample(X,V,L,False,True,gates[j]<=.001,physical)[:,:3]
 def lower(X,metadata,kind):
  Y=X.copy()
  for n in ['U','m','T']:
   if kind=='bias':Y[n]=np.maximum(0,Y[n]-metadata[0][j,n])
   elif kind=='safe1':Y[n]=np.maximum(0,Y[n]-metadata[0][j,n]-scales[j,n]/255)
   else:Y[n]=Y[n]*metadata[1][j,n]
  return Y
 # Ordinary split: color BC7 separate from roughness grayscale, 2 fetches, independent endpoint fits.
 split=A.copy();split['base']=np.r_[A['c'][:3],sample(Dv['r'][j],uv,lod,quant)[0]]
 ref=evaluate(O,True)[0]
 # angular exact g for energy certificate, on actual selected decoded coefficients.
 nominal=evaluate(A)[0];lo=evaluate(lower(A,met,'bias'))[0];mult=evaluate(lower(A,met,'gamma'))[0];pre=evaluate(lower(B,metb,'bias'))[0]
 safe=evaluate(lower(B,metb,'safe1'))[0]
 out=np.array([evaluate(H)[0],evaluate(H)[1],nominal,lo,mult,pre,safe,evaluate(A)[1],evaluate(A)[2],evaluate(split)[2],evaluate(O)[2]])
 low_exact=np.array([evaluate(lower(A,met,'bias'),True)[0],evaluate(lower(A,met,'gamma'),True)[0],evaluate(lower(B,metb,'bias'),True)[0],evaluate(lower(B,metb,'safe1'),True)[0]])
 return ref,out,low_exact
def run(engine,write=False):
 exact,packed,gates,scales,targets,inputs=build_levels()
 with tempfile.TemporaryDirectory() as d:
  root=Path(d);(root/'project.godot').write_text('[application]\nconfig/name="BC7 material test"\n')
  shutil.copyfile(Path(__file__).with_name('codec.gd'),root/'codec.gd')
  raw,bits=encode_pass(root,inputs,engine,'std')
  Dv=decode_values(raw,scales,targets)
  # Second actual encode from locally prebiased values, not a decoder hack.
  pre={}
  for key,P in Dv.items():
   j,name,k=key.split('-');j=int(j)
   if name not in ['U','m','T']:continue
   T=targets[key];over=np.maximum(P-T,0)
   # one local compensation round; choose prior/second globally by actual results later if desired.
   pre[key]=to_rgba(np.maximum(0,T-over),scales[j,name])
  raw2,bits2=encode_pass(root,pre,engine,'biased')
  Db=Dv.copy();Db.update(decode_values(raw2,scales,targets))
  met=compact_metadata(Dv,targets);metb=compact_metadata(Db,targets)
  rawbytes=sum(len(x) for x in bits.values());B7=sum(len(x) for k,x in bits.items() if '-U-' in k)
  print('native BC7 bytes all 6 arrays',rawbytes,'one 7-layer mip array',B7,'single material map',B7//len(NAMES),flush=True)
  for j,name in enumerate(NAMES):
   d0=np.array([met[0][j,k] for k in ['U','m','T']]);d1=np.array([metb[0][j,k] for k in ['U','m','T']])
   print('metadata',name,'sub raw',d0.tolist(),'sub pre',d1.tolist(),'gamma',np.array([met[1][j,k] for k in ['U','m','T']]).tolist(),flush=True)
  V0=build_decoded(Dv);V1=build_decoded(Db);rng=np.random.default_rng(337);viol=0;viol_model=0;maxlow=0
  keys=['half9','half6','bc9','bc9lower','bc9gamma','bc9prelower','bc9pre1code','bc6','ordinaryRGBA','ordinarySplit','ordinaryUncompressed']
  for j,name in enumerate(NAMES):
   for lod in [0.,.4,1.2,2.5,4.1,6.5,7.,-1.]:
    R=[];P=[];D8=[]
    for i in range(64 if lod>=0 else 256):
     t=i/64*2*PI;uv=np.array([.44+.63*np.sin(.45*t+.1),.32+.71*np.cos(.51*t+.24)])
     V=direction(np.array(.04+.91*(.5+.5*np.sin(t+.2))),np.array(.6+t*.8));L=direction(np.array(.03+.94*(.5+.5*np.cos(t*.9))),np.array(t*.6))
     z=lod
     if lod<0:
      uv=rng.uniform(-2,3,2);z=rng.uniform(0,7);V=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)));L=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)))
     uv=uv.astype(np.float32).astype(float);z=float(np.float32(z));V=V.astype(np.float32).astype(float);L=L.astype(np.float32).astype(float)
     r,p,lower=score_query(j,uv,z,V,L,exact,packed,V0,V1,met,metb,scales,gates)
     viol+=np.count_nonzero(lower>r+1e-12);maxlow=max(maxlow,np.max(lower-r))
     _,p8,low8=score_query(j,uv,z,V,L,exact,packed,V0,V1,met,metb,scales,gates,'nearest')
     # quantized weights change filter target; don't claim pointwise comparison to ideal coordinates.
     R.append(r);P.append(p);D8.append(np.max(abs(p8-p)))
    R,P=np.array(R),np.array(P);n=lambda a,b:np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-30)
    err=[n(P[:,k],R) for k in range(len(keys))]
    motion=[n(np.diff(P[:,k],axis=0),np.diff(R,axis=0)) for k in range(len(keys))] if lod>=0 else []
    print('PROFILE',name,lod,'L2',dict(zip(keys,err)),'motion',dict(zip(keys,motion)),'sample8_max',max(D8),flush=True)
  print('real-arithmetic same-weight conservative directional overshoot',viol,'max',maxlow,flush=True)
  if write:
   out=Path('bc7-generated');out.mkdir(exist_ok=True)
   for tag,payload in [('std',bits),('pre',bits2)]:
    for name in MAPS:
     rows=[]
     for j in range(len(NAMES)):
      for k in range(LEVELS):
       key=f'{j}-{name}-{k}'
       rows.append(payload[key] if key in payload else bits[key])
     (out/(tag+'-'+name+'.bin')).write_bytes(b''.join(rows))
   md={'names':NAMES,'size':SIZE,'levels':LEVELS,'scales':{f'{j}-{n}':s.tolist() for (j,n),s in scales.items()},'delta':{f'{j}-{n}':v.tolist() for (j,n),v in met[0].items()},'delta_pre':{f'{j}-{n}':v.tolist() for (j,n),v in metb[0].items()},'gamma':{f'{j}-{n}':v.tolist() for (j,n),v in met[1].items()}}
   (out/'metadata.json').write_text(json.dumps(md,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--godot',default='godot');p.add_argument('--write',action='store_true');a=p.parse_args();run(a.godot,a.write)

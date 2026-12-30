"""Desktop compact stochastic microtiles with native BC/BPTC base and actual block payloads."""
import numpy as np,json,io,ctypes as C,struct,sys,base64,hashlib,time
import baked as B
import physical_variant as P
M=B.M;R=B.R;N=128;HERE=B.HERE
LIB=None;BC7_AVAILABLE=False
if (HERE/'bc7-wrapper.so').exists():
 LIB=C.CDLL(str(HERE/'bc7-wrapper.so'));fn=LIB.encode_bc7_rgba;fn.restype=C.c_int;fn.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_int];BC7_AVAILABLE=True
BC7_COMPARE={'pixels':0,'max_byte_difference':0,'nonzero_components':0}
def bc7(a,perceptual=False):
 assert BC7_AVAILABLE
 src=np.ascontiguousarray(R.fmt(a));n=len(src);size=((n+3)//4)**2*16;bits=np.zeros(size,np.uint8);dec=np.empty_like(src)
 count=fn(src.ctypes.data,n,bits.ctypes.data,dec.ctypes.data,int(perceptual),2);assert count==size
 # Independent Pillow DX10 BC7 decoder, using a minimal DDS container header.
 p=max(n,4);buf=io.BytesIO();R.Image.fromarray(np.zeros((p,p,4),np.uint8)).save(buf,format='DDS',pixel_format='DXT5');header=bytearray(buf.getvalue()[:128]);header[84:88]=b'DX10';struct.pack_into('<I',header,12,n);struct.pack_into('<I',header,16,n);struct.pack_into('<I',header,20,size)
 hdr=bytes(header)+struct.pack('<5I',98,3,0,1,0)
 z=np.asarray(R.Image.open(io.BytesIO(hdr+bits.tobytes())).convert('RGBA'))
 e=np.abs(z.astype(int)-dec.astype(int));BC7_COMPARE['pixels']+=n*n;BC7_COMPARE['max_byte_difference']=max(BC7_COMPARE['max_byte_difference'],int(e.max()));BC7_COMPARE['nonzero_components']+=int(np.sum(e!=0))
 assert e.max()<=1, (n,e.max())
 return dec.astype(float)/255,size,bits.tobytes()
def pillow_block(a,fmt):
 n=len(a);p=max(n,4);q=np.pad(a,((0,p-n),(0,p-n),(0,0)),mode='edge');buf=io.BytesIO();R.Image.fromarray(R.fmt(q)).save(buf,format='DDS',pixel_format=fmt);raw=buf.getvalue();hdr=148 if raw[84:88]==b'DX10' else 128;z=np.asarray(R.Image.open(buf)).astype(float)/255
 size=len(raw)-hdr;assert size==((n+3)//4)**2*(8 if fmt=='DXT1' else 16)
 return z[:n,:n],size,raw[hdr:]
def block_rgba(a,fmt,perceptual=False):
 if fmt=='BC7':return bc7(a,perceptual)
 if fmt=='BC3':return pillow_block(a,'DXT5')
 if fmt=='raw':q=R.fmt(a);return q.astype(float)/255,q.nbytes,q.tobytes()
 raise ValueError(fmt)
def native_base(a,mode):
 n=len(a)
 if mode=='BC-planes':
  c,cb,cr=pillow_block(R.srgb(a[:,:,:3]),'DXT1');nxy,nb,nr=pillow_block(a[:,:,[3,4,4]],'BC5');orm,ob,orr=pillow_block(a[:,:,[7,5,6]],'DXT1')
  return np.concatenate((R.linear(c[:,:,:3]),nxy[:,:,:2],orm[:,:,[1,2,0]],np.ones((n,n,1))),-1),cb+nb+ob,[cr,nr,orr]
 if mode in ['BC7-pair','BC3-pair']:
  fmt=mode.split('-')[0];c,cb,cr=block_rgba(np.concatenate((R.srgb(a[:,:,:3]),a[:,:,7:8]),-1),fmt,True);v,nb,nr=block_rgba(a[:,:,[3,4,5,6]],fmt)
  return np.concatenate((R.linear(c[:,:,:3]),v,c[:,:,3:4],np.ones((n,n,1))),-1),cb+nb,[cr,nr]
 raise ValueError(mode)
def tile_desktop(F,kind,rank=True,perm=None):
 if kind=='normalBC5':
  Z=np.zeros((len(F),len(F),4));Z[:,:,1:3]=F[:,:,5:7];W=np.zeros((4,5));meta={'normal_only':True}
 elif rank:Z,W,meta=B.linear_model(F)
 else:Z=F.copy();W=None;meta={}
 D=Z.shape[-1];Z=Z-Z.mean((0,1));scale=np.maximum(abs(Z).max((0,1)),1e-8).astype(np.float16).astype(float);scale=np.maximum(scale,1e-8);a=np.clip(Z/scale*.5+.5,0,1);mips=[a];out=[];total=0;raws=[]
 while len(mips[-1])>1:mips.append(B.mip(mips[-1]))
 for Q in mips:
  n=len(Q);d=np.empty_like(Q);raw=[]
  if kind=='BC5x2':
   for g in [[0,3],[1,2]]:
    q,b,r=pillow_block(Q[:,:,[g[0],g[1],g[1]]],'BC5');d[:,:,g]=q[:,:,:2];total+=b;raw.append(r)
  elif kind=='normalBC5':
   q,b,r=pillow_block(Q[:,:,[1,2,2]],'BC5');d[:]=.5;d[:,:,1:3]=q[:,:,:2];total+=b;raw.append(r)
  else:
   for j in range(0,D,4):
    p=list(range(4)) if perm is None else perm
    q,b,r=block_rgba(Q[:,:,np.array(p)+j],kind);d[:,:,np.array(p)+j]=q;total+=b;raw.append(r)
  out.append((d*2-1)*scale);raws.append(raw)
 center=out[0].mean((0,1)).astype(np.float16).astype(float);out=[q-center for q in out]
 metadata=D*4+16+(40 if rank else 0)
 return {'mips':out,'raws':raws,'matrix':W,'rank1':rank,'bytes':total+metadata,'payload_bytes':total,'metadata_bytes':metadata,'decoded_mip_bias':[q.mean((0,1)).tolist() for q in out],'meta':meta,'scale':scale,'center':center,'format':kind,'perm':perm,'planes':2 if kind=='BC5x2' else 1 if rank else 2}
def direct_metrics(A,chain,shift):
 rng=np.random.default_rng(177);uv=rng.random((2048,2));lod=rng.uniform(0,3,len(uv));angle=rng.uniform(0,2*np.pi,len(uv));d=np.stack((np.cos(angle),np.sin(angle)),-1);ref=R.chain(A);a=R.tri(ref,uv,lod);b=R.tri(chain,uv,np.maximum(lod-shift,0));out={'trilinear_distribution':M.shade_stats(a,b),'trilinear_point':R.metrics(a,b,R.ANGLES_V)}
 for ratio in [4,8]:
  x=np.zeros_like(a);y=np.zeros_like(b);width=(2**lod*ratio/N)[:,None]
  for t in (np.arange(8)+.5)/8-.5:x+=R.tri(ref,uv+t*d*width,lod)/8;y+=R.tri(chain,uv+t*d*width,np.maximum(lod-shift,0))/8
  out[f'aniso{ratio}_distribution']=M.shade_stats(x,y)
 move=.17/N*d;aa=R.tri(ref,uv+move,lod);bb=R.tri(chain,uv+move,np.maximum(lod-shift,0));z=np.stack([R.shade(aa,p)-R.shade(a,p) for p in R.ANGLES_V]);s=np.stack([R.shade(bb,p)-R.shade(b,p) for p in R.ANGLES_V])
 out['motion_delta_rms_ref']=float(np.sqrt(np.mean(z*z)));out['motion_delta_rms']=float(np.sqrt(np.mean(s*s)));return out
def seam_guard(T,C,W,seed):
 p=np.random.default_rng(821).uniform(-32,256,(4096,2));e=1e-4;out={}
 for j in [0,1]:
  p[:,j]=np.rint(p[:,j]/C)*C
  d=np.zeros(2);d[j]=e
  a,_=B.blend_tile(T,p-d,C,W,seed);b,_=B.blend_tile(T,p+d,C,W,seed);z,_=B.blend_tile(T,p,C,W,seed)
  out[str(j)]={'jump_max':float(np.max(abs(a-b))),'jump_rms':float(np.sqrt(np.mean((a-b)**2))),'center_second_diff':float(np.max(abs(a+b-2*z)))}
 return out
def make_heldout(src,D,base):
 dl=M.descriptors(M.residual(src));tr=[M.descriptors(x)['rms'] for x in D];mean=np.mean(tr,0);active=mean>1e-5;shift=float(np.mean(abs(dl['rms'][active]-mean[active])/mean[active])) if active.any() else 0
 lo=R.resize(base[0][0],N);x=M.feature_stats(src,lo);x.update(M.sampled_metrics(src,lo))
 return {'source_curl':dl['curl'],'source_peak10':dl['peak'],'stationary_rms_shift':shift,'metrics':{'low-native':x}}
def summarize(f):
 keys=['point_rmse','shade_point','shade_distribution','trilinear_distribution','trilinear_point','aniso4_distribution','aniso8_distribution','motion_delta_rms_ref','motion_delta_rms','detail_stats','bytes','base_bytes','tile_bytes','samples_mean','samples_max','wave32_max_sample_proxy','gate_pass','gate_failed','physical_curl_gate','desktop_gate','desktop_gate_failed','shader_shaped','physical_exact']
 return {k:f[k] for k in keys if k in f}
def run(asset,stage=1,selected=None):
 A=R.public(asset);prior=json.loads((HERE/('prior-baseline-'+asset+'.json')).read_text());old=prior['old'];oldnative=prior['native'];D=[M.residual(A[y:y+N,x:x+N]) for x,y in [(0,0),(512,0),(0,512),(512,512)]];F,_=B.spectral_field(D,32,count=128)
 models={}
 if asset=='rock_04':
  F=B.exemplar_field(D,32)
  for fmt in ['BC3','raw']+(['BC7'] if BC7_AVAILABLE else []):models['direct-'+fmt]=tile_desktop(F,fmt,False)
 else:
  for fmt in ['raw','BC5x2','normalBC5']+(['BC7'] if BC7_AVAILABLE else []):models[fmt]=tile_desktop(F,fmt,True)
  for perm in [[0,1,2,3],[0,2,3,1],[0,1,3,2],[1,2,3,0]]:models['BC3-'+str(perm[-1])]=tile_desktop(F,'BC3',True,perm)
 out={'asset':asset,'stage':stage,'BC7_available':BC7_AVAILABLE,'models':{},'heldout':{},'selected':None}
 for k,T in models.items():out['models'][k]={'format':T['format'],'bytes':T['bytes'],'meta':T['meta'],'scale':T['scale'].tolist(),'center':T['center'].tolist(),'matrix':T['matrix'].tolist() if T['matrix'] is not None else None,'perm':T['perm'],'planes':T['planes'],'physical_guard':B.tile_physical_guard(T),'seam':seam_guard(T,32,8,631)}
 bases=['BC-planes','BC3-pair']+(['BC7-pair'] if BC7_AVAILABLE else [])
 patches=[(256,256),(768,768)] if stage==1 else [(256,768),(768,256)]
 for i,(x,y) in enumerate(patches):
  source=A[y:y+N,x:x+N];res={};baseStats={}
  for bmode in bases:
   if stage==2 and selected and bmode!=selected[0]:continue
   chain=[native_base(q,bmode) for q in R.chain(source)];nb=chain[2:];direct=direct_metrics(source,[v[0] for v in nb],2);baseStats[bmode]={'low':direct,'low_bytes':sum(q[1] for q in nb),'full':direct_metrics(source,[v[0] for v in chain],0),'full_bytes':sum(q[1] for q in chain),'native_half_bytes':sum(q[1] for q in chain[1:])}
   for name,T in models.items():
    if stage==2 and selected and name!=selected[1]:continue
    Q,f,_=B.evaluated(source,T,32,8,631+i,nb);held=make_heldout(source,D,nb);orig=old['heldout'][str(i)] if stage==1 else held;lo=oldnative[str(i)]['low-direct-native'] if stage==1 else direct
    g=B.gate(asset,old['train_diagnostics'],orig,f,lo);dg=B.gate(asset,old['train_diagnostics'],held,f,direct)
    f['gate_pass']=all(g.values());f['gate_failed']=[k for k,v in g.items() if not v];f['desktop_gate']=all(dg.values());f['desktop_gate_failed']=[k for k,v in dg.items() if not v]
    f['physical_curl_gate']=f['detail_stats']['curl_fraction']<=max(.1,held['source_curl']+.05)
    # Strong shader-shaped filter gate on actual selected candidates evaluated independently after first pass.
    f['lookup_mean']=float((2 if bmode.endswith('pair') else 3)+f['samples_mean']*T['planes'])
    res[bmode+':'+name]=summarize(f)|{'lookup_mean':f['lookup_mean']}
  out['heldout'][str(i)]={'native':baseStats,'candidates':res}
 # Strong primary previous gate and actual desktop low gate; prefer fewer native sampler calls at equal quality, then payload.
 valid=[]
 for k,a in out['heldout']['0']['candidates'].items():
  c=out['heldout']['1']['candidates'][k]
  if all(q['gate_pass'] and q['desktop_gate'] for q in [a,c]):valid.append([k,a['bytes'],a['lookup_mean'],.5*(a['shade_distribution']['quantile_mae']+c['shade_distribution']['quantile_mae'])])
 valid.sort(key=lambda x:(x[2],x[1],x[3],x[0]));out['passed']=valid
 out['selections']={}
 for platform in ['bcOnly','bptc']:
  opts=[v for v in valid if platform=='bptc' or 'BC7' not in v[0]]
  chosen=None
  for opt in opts:
   key=opt[0];bmode,name=key.split(':',1);T=models[name]
   for ii,(x,y) in enumerate(patches):
    v=out['heldout'][str(ii)]['candidates'][key]
    if 'shader_gate' not in v:
     source=A[y:y+N,x:x+N];nb=[native_base(q,bmode) for q in R.chain(source)[2:]];Q,_,_=B.evaluated(source,T,32,8,631+ii,nb);z=B.filtered_test(source,Q,T,32,8,631+ii,nb)
     d=out['heldout'][str(ii)]['native'][bmode]['low'];v['shader_shaped']=z;v['shader_gate']=all(z[r]['source_vs_shader_shaped']['quantile_mae']<=1.1*d['aniso'+r+'_distribution']['quantile_mae'] for r in ['4','8'])
   if all(out['heldout'][str(ii)]['candidates'][key]['shader_gate'] for ii in [0,1]):chosen=[bmode,name];break
  out['selections'][platform]=chosen
 out['selected']=out['selections']['bptc'] or out['selections']['bcOnly']
 # Archive actual emitted GPU block payloads for each unique selected tier.
 out['packed']={}
 for bm,nm in {tuple(q) for q in out['selections'].values() if q}:
  T=models[nm];pack=lambda q:dict(bytes=len(q),sha256=hashlib.sha256(q).hexdigest(),base64=base64.b64encode(q).decode());key=bm+':'+nm
  out['packed'][key]={'tile':[[pack(q) for q in l] for l in T['raws']],'base':[]}
  for x,y in patches:
   src=A[y:y+N,x:x+N];chain=[native_base(q,bm) for q in R.chain(src)[2:]];out['packed'][key]['base'].append([[pack(z) for z in q[2]] for q in chain])
 # Exact continuous height specialist only wood, selected rank1 with scalar map; separate from normal/height-displacement.
 if asset=='wood_floor' and out['selected']:
  bm,nm=out['selected'];T=models[nm]
  if T['rank1'] and nm!='normalBC5':
   H,hbytes=P.height_mips(P.precomp(F[:,:,7],2),'R8');v={'bytes_extra':hbytes,'FD':P.exact_gradient_guard(T,H,32,8),'heldout':{}}
   for ii,(x,y) in enumerate(patches):
    source=A[y:y+N,x:x+N];nb=[native_base(q,bm) for q in R.chain(source)[2:]];base=R.resize(nb[0][0],N);y0,x0=np.mgrid[:N,:N];xy=np.stack((x0,y0),-1);field=P.blend_exact(T,H,xy,32,8,631+ii);Q=M.compose(base,field[:,:,:7]);d=M.desc_error(M.descriptors(M.residual(source)),M.descriptors(M.features(Q)-M.features(base)));f=M.feature_stats(source,Q);f.update(M.sampled_metrics(source,Q));f['detail_stats']=d;f['bytes']=sum(q[1] for q in nb)+T['bytes']+hbytes;held=make_heldout(source,D,nb);lo=direct_metrics(source,[q[0] for q in nb],2);g=B.gate(asset,old['train_diagnostics'],old['heldout'][str(ii)] if stage==1 else held,f,oldnative[str(ii)]['low-direct-native'] if stage==1 else lo);dg=B.gate(asset,old['train_diagnostics'],held,f,lo);f['gate_pass']=all(g.values());f['gate_failed']=[k for k,v in g.items() if not v];f['desktop_gate']=all(dg.values());f['desktop_gate_failed']=[k for k,v in dg.items() if not v];v['heldout'][str(ii)]=summarize(f)
   out['physical_exact']=v
 out['BC7_decoder_compare']=dict(BC7_COMPARE);return out
if __name__=='__main__':
 asset=sys.argv[1];t=time.perf_counter();r=run(asset);r['runtime_sec']=time.perf_counter()-t
 (HERE/(asset+'-stage1.json')).write_text(json.dumps(r));print('STAGE1',asset,r['selections'],[(x[0],x[1],round(x[2],3)) for x in r['passed']],flush=True)
 for k,q in r['selections'].items():
  if not q:continue
  t=time.perf_counter();z=run(asset,2,q);z['runtime_sec']=time.perf_counter()-t;(HERE/(asset+'-stage2-'+k+'.json')).write_text(json.dumps(z));print('STAGE2',asset,k,z['selections'],[(n,v['gate_failed'],v['desktop_gate_failed'],v.get('shader_gate')) for h in z['heldout'].values() for n,v in h['candidates'].items()],flush=True)

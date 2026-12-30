import numpy as np,json,subprocess,tempfile,hashlib
from pathlib import Path
from math import ceil
import microdetail_corrected as M
R=M.R
HERE=Path(__file__).resolve().parent
N=128
def grid_scaled(n):
 k=np.fft.fftfreq(n)*n;Y,X=np.meshgrid(k,k,indexing='ij');p=((Y>0)|((Y==0)&(X>0)))&(abs(X)<n/2)&(abs(Y)<n/2)
 kx=X[p].astype(int);ky=Y[p].astype(int);rad=np.sqrt(kx*kx+ky*ky);u=np.stack((kx/rad,ky/rad),-1);theta=np.mod(np.arctan2(ky,kx),np.pi)
 band=np.digitize(rad,[n/16,n/8,n/4,n/2])+5*np.minimum((theta/(np.pi/6)).astype(int),5)
 return p,kx,ky,rad,u,band
def periodic_smooth(a):
 # Periodic+smooth decomposition (Moisan), independently expressed.
 n=len(a);v=np.zeros_like(a);v[0]+=a[-1]-a[0];v[-1]+=a[0]-a[-1];v[:,0]+=a[:,-1]-a[:,0];v[:,-1]+=a[:,0]-a[:,-1]
 k=np.arange(n);den=2*np.cos(2*np.pi*k/n)[:,None]+2*np.cos(2*np.pi*k/n)[None,:]-4;den[0,0]=1
 q=np.fft.fft2(v,axes=(0,1))/den[:,:,None];q[0,0]=0
 return a-np.fft.ifft2(q,axes=(0,1)).real
def exemplar_field(D,s):
 Q=D[0][(N-s)//2:(N+s)//2,(N-s)//2:(N+s)//2].copy();Q=periodic_smooth(Q-Q.mean((0,1)));F=np.fft.fft2(Q,axes=(0,1));k=np.fft.fftfreq(s)*2*np.pi;ky,kx=np.meshgrid(k,k,indexing='ij');k2=kx*kx+ky*ky;k2[0,0]=1
 # Recover longitudinal height; remove transverse and Nyquist modes for real gradient.
 H=-1j*(kx*F[:,:,5]+ky*F[:,:,6])/k2;H[0,0]=0;H[s//2,:]=0;H[:,s//2]=0
 p=np.fft.ifft2(1j*kx*H).real;q=np.fft.ifft2(1j*ky*H).real;h=np.fft.ifft2(H).real
 return np.concatenate((Q[:,:,:5],p[:,:,None],q[:,:,None],h[:,:,None]),-1)
def fit_small(D,limit,rank=3,physical=False,seed=41):
 F=np.stack([M.spectra(d)[0] for d in D]);_,_,kx,ky,rad,u,bands=M.spectra(D[0])
 scales=np.sqrt(2*np.mean(np.sum(abs(F)**2,axis=1),axis=0));scales=np.maximum(scales,1e-10);Y=F/scales
 if physical:Y[:,:,6]=0
 rng=np.random.default_rng(seed);modes=[];Ctrue={}
 for band in np.unique(bands):
  idx=np.where(bands==band)[0];Z=Y[:,idx,:].reshape(-1,7);C=Z.T@np.conj(Z)/len(D);C=(C+C.conj().T)/2;Ctrue[int(band)]=C
  eig,V=np.linalg.eigh(C)
  for j in np.argsort(-eig)[:min(rank,len(idx))]:
   if eig[j]>1e-12:modes.append({'band':int(band),'val':float(eig[j]),'vec':V[:,j],'m':1})
 modes=sorted(modes,key=lambda d:-d['val'])[:limit]
 for _ in range(limit-len(modes)):
  # Greedy energy spreading, do not exceed unique frequency capacity in each band.
  used={b:sum(m['m'] for m in modes if m['band']==b) for b in Ctrue}
  eligible=[m for m in modes if used[m['band']]<np.sum(bands==m['band'])]
  if not eligible:break
  max(eligible,key=lambda m:m['val']/m['m'])['m']+=1
 W=[];power=np.mean(np.sum(abs(Y)**2,axis=-1),axis=0);used=set()
 for m in modes:
  idx=np.array([i for i in np.where(bands==m['band'])[0] if i not in used],dtype=int);q=power[idx]+1e-12;q=q/q.sum()
  picks=rng.choice(idx,m['m'],replace=False,p=q)
  for i in picks:
   used.add(int(i));c=np.sqrt(m['val']/m['m'])*m['vec']*scales
   # actual packed FP16 complex coefficients, no hidden spectral array at runtime
   c=c.real.astype(np.float16).astype(float)+1j*c.imag.astype(np.float16).astype(float)
   W.append((int(kx[i]),int(ky[i]),c,int(m['band'])))
 Cmodel={b:np.zeros((7,7),np.complex128) for b in Ctrue}
 for x,y,c,b in W:
  u=c/scales;Cmodel[b]+=u[:,None]*u[None,:].conj()
 denom=sum(np.linalg.norm(v,'fro') for v in Ctrue.values());cov_err=sum(np.linalg.norm(Ctrue[b]-Cmodel[b],'fro') for b in Ctrue)/max(denom,1e-15)
 energy=sum(np.trace(v).real for v in Ctrue.values());retained=sum(np.trace(v).real for v in Cmodel.values())/max(energy,1e-15)
 return W,{'waves':len(W),'band_cov_rel_frob':float(cov_err),'normalized_energy_fraction':float(retained),'physical':physical,'rank':rank}
def spectral_field(D,s,count=128):
 tiles=[d[y:y+s,x:x+s] for d in D for y in range(0,N,s) for x in range(0,N,s)]
 oldN=M.N;oldGrid=M.grid;M.N=s;M.grid=grid_scaled
 W,meta=fit_small(tiles,count,rank=3,physical=True,seed=47);W,_=M.wave_pack(W);K,C=M.wave_coeff(W)
 y,x=np.mgrid[:s,:s];xy=np.stack((x,y),-1).reshape(-1,2);phase=np.random.default_rng(192).uniform(0,2*np.pi,len(K))
 field=2*(np.exp(1j*(2*np.pi/s*(xy@K.T)+phase))@C).real
 M.N=oldN;M.grid=oldGrid
 return field.reshape(s,s,8),meta
def linear_model(F):
 # Fit scalar details on physically motivated H,p,q and one PCA residual coordinate.
 Y=F[:,:,:5].reshape(-1,5);G=F[:,:, [7,5,6]].reshape(-1,3);gs=np.maximum(np.sqrt(np.mean(G*G,0)),1e-12);ys=np.maximum(np.sqrt(np.mean(Y*Y,0)),1e-12);Gn=G/gs;Yn=Y/ys
 B=np.linalg.lstsq(Gn,Yn,rcond=None)[0];E=Yn-Gn@B;_,_,V=np.linalg.svd(E,full_matrices=False);z=E@V[0]
 raw=np.concatenate((G,z[:,None]),-1).reshape(len(F),len(F),4)
 W=np.concatenate((B/gs[:,None],V[:1]),0)*ys[None,:]
 W=W.astype(np.float16).astype(float);pred=raw.reshape(-1,4)@W;err=np.sqrt(np.mean((pred-Y)**2,0));return raw,W,{'scalar_relative_RMSE':(err/ys).tolist(),'matrix_bytes':40}
def encode_astc(a,bs):
 n=len(a)
 assert a.shape[-1]==4
 with tempfile.TemporaryDirectory() as td:
  p=Path(td);R.Image.fromarray(np.rint(np.clip(a,0,1)*255).astype(np.uint8)).save(p/'i.png')
  subprocess.run([str(R.ASTC),'-cl',str(p/'i.png'),str(p/'a.astc'),f'{bs}x{bs}','-thorough','-j','1','-silent'],check=True,capture_output=True)
  raw=(p/'a.astc').read_bytes();assert len(raw)==16+16*ceil(n/bs)**2
  subprocess.run([str(R.ASTC),'-dl',str(p/'a.astc'),str(p/'o.png'),'-j','1','-silent'],check=True,capture_output=True)
  q=np.asarray(R.Image.open(p/'o.png').convert('RGBA')).astype(float)/255
 return q,len(raw)-16,raw
def mip(a):
 n=len(a);return a.reshape(n//2,2,n//2,2,a.shape[-1]).mean((1,3))
def tile_codec(F,bs,rank1=False):
 # Direct8 stores [RGB,rough,AO,p,q,h], rank1 stores [h,p,q,z].
 if rank1:Z,W,meta=linear_model(F)
 else:Z=F.copy();W=None;meta={}
 D=Z.shape[-1];mu=Z.mean((0,1));Z=Z-mu;scale=np.maximum(abs(Z).max((0,1)),1e-8)
 scale=np.maximum(scale.astype(np.float16).astype(float),1e-8);Q=np.clip(Z/scale*.5+.5,0,1)
 mips=[Q];decoded=[];raws=[];bytes=0
 while len(mips[-1])>1:mips.append(mip(mips[-1]))
 for a in mips:
  maps=[];blocks=[]
  for j in range(0,D,4):
   q,b,raw=encode_astc(a[:,:,j:j+4],bs);maps.append(q);blocks.append(raw);bytes+=b
  d=(np.concatenate(maps,-1)*2-1)*scale;decoded.append(d);raws.append(blocks)
 # subtract same level0 mean in runtime, all mips; no free LOD-dependent metadata.
 mean=decoded[0].mean((0,1)).astype(np.float16).astype(float);decoded=[d-mean for d in decoded]
 bias=[d.mean((0,1)).tolist() for d in decoded]
 metadata=D*4+16+(40 if rank1 else 0) # FP16 scale and center, matrix FP16.
 return {'mips':decoded,'raws':raws,'matrix':W,'rank1':rank1,'scale':scale,'center':mean,'bytes':bytes+metadata,'payload_bytes':bytes,'metadata_bytes':metadata,'decoded_mip_bias':bias,'meta':meta,'bs':bs}
def unpack_shape(Q,W):
 if W is None:return Q
 F=Q@W;return np.concatenate((F,Q[...,1:3],Q[...,0:1]),-1)
def sample_tile(a,p,level=0):
 n=len(a);s=2.**level;P=(p+.5)/s-.5;i=np.floor(P).astype(int);f=P-i;x=i[:,0]%n;y=i[:,1]%n;xx=(x+1)%n;yy=(y+1)%n
 return (a[y,x]*(1-f[:,0,None])+a[y,xx]*f[:,0,None])*(1-f[:,1,None])+(a[yy,x]*(1-f[:,0,None])+a[yy,xx]*f[:,0,None])*f[:,1,None]
def sample_mips(C,p,lod):
 lod=np.clip(lod,0,len(C)-1);i=np.floor(lod).astype(int);f=lod-i;out=np.zeros((len(p),C[0].shape[-1]))
 for j in range(len(C)):
  q=i==j
  if q.any():out[q]=sample_tile(C[j],p[q],j)*(1-f[q,None])+sample_tile(C[min(j+1,len(C)-1)],p[q],min(j+1,len(C)-1))*f[q,None]
 return out
def axis(x,C,W):
 i=np.floor(x/C).astype(int);l=x-i*C;a=i.copy();b=i.copy();t=np.zeros_like(x,dtype=float);active=np.zeros_like(x,dtype=bool)
 left=l<W/2;right=l>C-W/2;a[left]=i[left]-1;b[left]=i[left];t[left]=(l[left]+W/2)/W;active|=left
 a[right]=i[right];b[right]=i[right]+1;t[right]=(l[right]-(C-W/2))/W;active|=right
 h=t**3*(10+t*(-15+6*t));dh=np.where(active,30*t*t*(t-1)**2/W,0.);h=np.where(active,h,0.)
 return a,b,1-h,h,-dh,dh
def hashes(x,y,seed):
 h=(np.int64(x)*0x9e3779b1 ^ np.int64(y)*0x85ebca77 ^ seed)&0xffffffff
 h=((h^(h>>16))*0x7feb352d)&0xffffffff;h=((h^(h>>15))*0x846ca68b)&0xffffffff;return h^(h>>16)
def blend_plan(coords,C,W,seed,s):
 x,y=coords[:,0],coords[:,1];a,b,wx0,wx1,dx0,dx1=axis(x,C,W);c,d,wy0,wy1,dy0,dy1=axis(y,C,W)
 weights=np.stack((wx0*wy0,wx1*wy0,wx0*wy1,wx1*wy1),-1);dx=np.stack((dx0*wy0,dx1*wy0,dx0*wy1,dx1*wy1),-1);dy=np.stack((wx0*dy0,wx1*dy0,wx0*dy1,wx1*dy1),-1)
 S=np.sqrt((weights*weights).sum(1));sx=(weights*dx).sum(1)/S;sy=(weights*dy).sum(1)/S;q=weights/S[:,None];qx=dx/S[:,None]-weights*sx[:,None]/S[:,None]**2;qy=dy/S[:,None]-weights*sy[:,None]/S[:,None]**2
 cells=[(a,c),(b,c),(a,d),(b,d)];offsets=[]
 for ix,iy in cells:
  h=hashes(ix,iy,seed);offsets.append(np.stack((h&(s-1),(h>>16)&(s-1)),-1).astype(float))
 return q,qx,qy,offsets
def blend_tile(T,coords,C,W,seed=631,lod=None,angle=None,ratio=1):
 # shader-shaped: weights frozen at footprint center, derivative of weights
 # corrected using sampled h. anisotropic proxy samples each tile 8 taps.
 shape=coords.shape[:-1];p=coords.reshape(-1,2);s=len(T['mips'][0]);q,qx,qy,offset=blend_plan(p,C,W,seed,s)
 D=T['mips'][0].shape[-1];out=np.zeros((len(p),D));extra=np.zeros((len(p),2));sample_count=np.zeros(len(p),int)
 if lod is None:lod=np.zeros(len(p))
 if angle is None:angle=np.zeros(len(p))
 direction=np.stack((np.cos(angle),np.sin(angle)),-1);width=(2**lod*ratio)[:,None];taps=np.array([0]) if ratio==1 else ((np.arange(8)+.5)/8-.5)
 for j in range(4):
  active=(q[:,j]!=0)|(qx[:,j]!=0)|(qy[:,j]!=0);sample_count+=active
  if not active.any():continue
  a=p[active]+offset[j][active];z=np.zeros((len(a),D))
  for t in taps:z+=sample_mips(T['mips'],a+t*direction[active]*width[active],lod[active])/len(taps)
  out[active]+=q[active,j,None]*z
  h=z[:,0] if T['rank1'] else z[:,7]
  extra[active,0]+=qx[active,j]*h;extra[active,1]+=qy[active,j]*h
 F=unpack_shape(out,T['matrix']);F[:,5:7]+=extra
 return F.reshape(shape+(8,)),sample_count.reshape(shape)
def compose_vec(base,D):
 shape=base.shape;Q=M.compose(base.reshape(-1,1,9),D.reshape(-1,1,7));return Q.reshape(shape)
def evaluated(A,T,C,W,seed,native=None):
 native=[R.astc(q,6,True) for q in R.chain(A)[2:]] if native is None else native;base=R.resize(native[0][0],N);basebytes=sum(x[1] for x in native)
 y,x=np.mgrid[:N,:N];xy=np.stack((x,y),-1);F,c=blend_tile(T,xy,C,W,seed);Q=M.compose(base,F[:,:,:7]);truth=M.residual(A)
 d=M.desc_error(M.descriptors(truth),M.descriptors(M.features(Q)-M.features(base)));f=M.feature_stats(A,Q);f.update(M.sampled_metrics(A,Q));f['detail_stats']=d;f['bytes']=basebytes+T['bytes'];f['base_bytes']=basebytes;f['tile_bytes']=T['bytes'];f['samples_mean']=float(c.mean());f['samples_max']=int(c.max());f['sample_rate_counts']=np.bincount(c.ravel(),minlength=5).tolist()
 # workgroup issue proxy: if any lane needs neighbor branch, assume all 32
 # lane sample opportunities. Not actual hardware dynamic execution.
 f['wave32_max_sample_proxy']=float(np.mean([c[y:y+4,x:x+8].max() for y in range(0,N,4) for x in range(0,N,8)]))
 f['decoded_mip_bias']=T['decoded_mip_bias'];f['packing_meta']=T['meta']
 return Q,f,native
def filtered_test(A,Q,T,C,W,seed,native):
 rng=np.random.default_rng(186);uv=rng.uniform(.17,.83,(2048,2));lod=rng.uniform(0,2,len(uv));angle=rng.uniform(0,2*np.pi,len(uv));p=uv*N-.5;ref=R.chain(A);oracle=R.chain(Q);D=np.stack((np.cos(angle),np.sin(angle)),-1)
 out={}
 for ratio in [1,4,8]:
  width=(2**lod*ratio/N)[:,None];taps=np.array([0]) if ratio==1 else (np.arange(8)+.5)/8-.5
  source=np.zeros((len(uv),9));ideal=source.copy();base=source.copy()
  for t in taps:
   u=uv+t*D*width;source+=R.tri(ref,u,lod)/len(taps);ideal+=R.tri(oracle,u,lod)/len(taps);base+=R.tri([v[0] for v in native],u,np.maximum(lod-2,0))/len(taps)
  F,_=blend_tile(T,p,C,W,seed,lod,angle,ratio);actual=compose_vec(base,F[:,:7])
  # Freeze weights for native texture filtering. Fade stochastic energy for footprint
  # comparable to overlap width (optional safety, compare as quality tradeoff).
  rho=2**lod*ratio;fade=np.clip((W-rho)/(W*.75),0,1);faded=compose_vec(base,F[:,:7]*fade[:,None])
  out[str(ratio)]={'source_vs_oracle':M.shade_stats(source,ideal),'source_vs_shader_shaped':M.shade_stats(source,actual),'source_vs_fade':M.shade_stats(source,faded),'oracle_vs_shaped':R.metrics(ideal,actual,R.ANGLES_V),'fraction_fade':float(np.mean(fade<1))}
 return out
def tile_physical_guard(T):
 # Compare sampled gradient channels to derivative of sampled height. Bilinear
 # interpolation of separate compressed channels is not exact derivative.
 rng=np.random.default_rng(281);s=len(T['mips'][0]);p=rng.uniform(-s,2*s,(4096,2));e=1e-4
 def full(q):return unpack_shape(sample_tile(T['mips'][0],q),T['matrix'])
 v=full(p);d=[]
 for j in [0,1]:
  shift=np.zeros(2);shift[j]=e;g=(full(p+shift)[:,7]-full(p-shift)[:,7])/(2*e);d.append(float(np.sqrt(np.mean((g-v[:,5+j])**2))/max(np.sqrt(np.mean(v[:,5+j]**2)),1e-12)))
 return {'height_gradient_relative_RMSE':d}
def gate(asset,train_diag,held,metric,low):
 # Same exploratory previous wave screen, authored stochastic only; not a new preregistered rule.
 d=metric['detail_stats'];ratio=metric['motion_delta_rms']/max(metric['motion_delta_rms_ref'],1e-12)
 return {'stationarity':held['stationary_rms_shift']<=.25,'peak':max(train_diag['max_peak10'],held['source_peak10'])<=.2,'rms':d['rms_rel_mean']<=.25,'corr':d['cross_corr_rmse']<=.15,'spectrum':d['spectral_shape_l1']<=.45,'shade':metric['shade_distribution']['quantile_mae']<=max(.001,.55*held['metrics']['low-native']['shade_distribution']['quantile_mae']),'aniso':metric['aniso8_distribution']['quantile_mae']<=1.1*low['aniso8_distribution']['quantile_mae'],'motion':.6<=ratio<=1.4,'physical':max(train_diag['mean_curl'],held['source_curl'])<=.1,'authored_stochastic':asset!='ToyCar'}
def run(asset,A,old,nativeold):
 train=[A[y:y+N,x:x+N] for x,y in [(0,0),(512,0),(0,512),(512,512)]];D=[M.residual(a) for a in train]
 tiles={};tilemeta={}
 for s in [32,64]:
  F,meta=spectral_field(D,s,count=128);tiles[('spectral',s)]=F;tilemeta[str(('spectral',s))]=meta
  tiles[('exemplar',s)]=exemplar_field(D,s)
  if s==64:
   V=F.copy();V[:,:,:5]=0;tiles[('normal-only',s)]=V
 # Native packed tile codec. Same tile reused across heldout surfaces.
 configs=[('spectral',64,8,True),('spectral',64,8,False),('spectral',64,6,True),('spectral',64,6,False),('spectral',64,4,True),('spectral',32,6,True),('spectral',32,6,False),('spectral',32,4,True),('spectral',32,4,False),('exemplar',64,8,True),('exemplar',64,8,False),('exemplar',64,6,False),('exemplar',32,6,False),('normal-only',64,8,True)]
 codecs={}
 for kind,s,b,rank in configs:
  T=tile_codec(tiles[(kind,s)],b,rank);key=f'{kind}-{s}-ASTC{b}-'+('rank1' if rank else 'direct8');codecs[key]=T
  tilemeta[key]={'bytes':T['bytes'],'native_payload':T['payload_bytes'],'metadata':T['metadata_bytes'],'matrix':T['matrix'].tolist() if T['matrix'] is not None else None,'scale':T['scale'].tolist(),'center':T['center'].tolist(),'physical_guard':tile_physical_guard(T),**T['meta']}
 out={'tile_models':tilemeta,'heldout':{}}
 for i,(x,y) in enumerate([(256,256),(768,768)]):
  source=A[y:y+N,x:x+N];native=[R.astc(q,6,True) for q in R.chain(source)[2:]];res={};held=old['heldout'][str(i)];low=nativeold[str(i)]['low-direct-native']
  for key,T in codecs.items():
   C=len(T['mips'][0]);widths=[.25]
   if key in ['spectral-64-ASTC6-rank1','spectral-64-ASTC6-direct8','spectral-64-ASTC8-rank1']:widths+=[.5,1.]
   for ratio in widths:
    W=C*ratio;Q,F,_=evaluated(source,T,C,W,631+i,native);g=gate(asset,old['train_diagnostics'],held,F,low)
    F['gate_pass']=all(g.values());F['gate_failed']=[k for k,v in g.items() if not v];res[key+'-overlap'+str(ratio)]=F
  # Also test no material synthesis on native authored texture and wave baseline;
  # archived results retained as paired heldout reference.
  out['heldout'][str(i)]={'candidates':res,'wave128_height':held['metrics']['wave128-r3-height-discrete-quintic'],'wave128_full':held['metrics']['wave128-r3-full-discrete-quintic'],'wave64':held['metrics']['wave64-r2-full-overlap'],'RPN':held['metrics']['RPN-train-exemplar'],'low_direct':low,'ASTC8_native':nativeold[str(i)]['ASTC8-authored'],'source_diagnostics':{k:held[k] for k in ['source_curl','source_peak10','stationary_rms_shift']}}
 # A strict both-holdout gate with cheapest texture samples (rank1 preferred).
 shared=[] 
 for key in out['heldout']['0']['candidates']:
  a=out['heldout']['0']['candidates'][key];b=out['heldout']['1']['candidates'][key]
  if a['gate_pass'] and b['gate_pass']:shared.append((key,a['bytes'],a['samples_mean']*(1 if 'rank1' in key else 2),.5*(a['shade_distribution']['quantile_mae']+b['shade_distribution']['quantile_mae'])))
 out['both_pass']=sorted(shared,key=lambda v:(v[2],v[1],v[3]))
 # Shader-shaped footprint and motion approximation for best eligible rank1 and direct8 modes.
 chosen=[]
 for mode in ['rank1','direct8']:
  opts=[q for q in shared if mode in q[0]]
  if opts:chosen.append(min(opts,key=lambda v:(v[2],v[1],v[3]))[0])
 if not chosen:
  chosen=[min(out['heldout']['0']['candidates'],key=lambda k:out['heldout']['0']['candidates'][k]['shade_distribution']['quantile_mae'])]
 out['shader_shaped']={}
 for key in chosen:
  name,ratio=key.rsplit('-overlap',1);T=codecs[name];C=len(T['mips'][0]);W=C*float(ratio);Rr={}
  for i,(x,y) in enumerate([(256,256),(768,768)]):
   source=A[y:y+N,x:x+N];native=[R.astc(q,6,True) for q in R.chain(source)[2:]];Q,_,_=evaluated(source,T,C,W,631+i,native)
   Rr[str(i)]=filtered_test(source,Q,T,C,W,631+i,native)
  out['shader_shaped'][key]=Rr
 return out
if __name__=='__main__':
 import sys
 old={}
 for f in ['corrected-wood','corrected-fabric','corrected-rock-ood']:
  for l in (HERE/(f+'.txt')).read_text().splitlines():
   if l.startswith('ROW='):old.update(json.loads(l[4:]))
 native={}
 for l in (HERE/'native-mips.txt').read_text().splitlines():
  if l.startswith('ROW='):native.update(json.loads(l[4:]))
 out={}
 for asset in ['wood_floor','fabric_leather_01','rock_04','denim_fabric','ToyCar']:
  if len(sys.argv)>1 and not any(k in asset for k in sys.argv[1:]):continue
  A=R.toy() if asset=='ToyCar' else R.public(asset);o=run(asset,A,old[asset],native[asset]);out[asset]=o
  print(asset,'both_pass',o['both_pass'],flush=True);print('ROW='+json.dumps({asset:o}),flush=True)
 print('RESULTS='+json.dumps(out))

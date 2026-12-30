import numpy as np,json,hashlib
from pathlib import Path
from math import ceil
import reference as R
import advanced as ADV
HERE=Path(__file__).resolve().parent
N=128
# Features R,G,B,rough,AO, slopeX, slopeY; normal slope = n.xy/n.z.
def features(a):
 xy=a[:,:,3:5]*2-1;z=np.sqrt(np.maximum(0,1-(xy*xy).sum(-1)));p=xy/np.maximum(z[:,:,None],.20);p[:,:,1]*=-1 # GL normal +Y corresponds to image row up, not row down
 return np.concatenate((a[:,:,:3],a[:,:,5:6],a[:,:,7:8],p),-1)
def compose(base,detail):
 F=features(base)+detail;out=base.copy();out[:,:,:3]=np.clip(F[:,:,:3],0,1);out[:,:,5]=np.clip(F[:,:,3],0,1);out[:,:,7]=np.clip(F[:,:,4],0,1)
 p=F[:,:,5:7].copy();p[:,:,1]*=-1;xy=p/np.sqrt(1+(p*p).sum(-1,keepdims=True));out[:,:,3:5]=(xy+1)/2
 return out
def source_base(a):
 return R.resize(R.mip(R.mip(a)),len(a))
def residual(a):return features(a)-features(source_base(a))
def grid(N):
 k=np.fft.fftfreq(N)*N;Y,X=np.meshgrid(k,k,indexing='ij');p=((Y>0)|((Y==0)&(X>0)))&(np.abs(X)<N/2)&(np.abs(Y)<N/2)
 kx=X[p].astype(int);ky=Y[p].astype(int);rad=np.sqrt(kx*kx+ky*ky);u=np.stack((kx/rad,ky/rad),-1);theta=np.mod(np.arctan2(ky,kx),np.pi)
 band=np.digitize(rad,[8,16,32,64])+5*np.minimum((theta/(np.pi/6)).astype(int),5)
 return p,kx,ky,rad,u,band
def spectra(D,window=True):
 n=len(D);F=D-D.mean((0,1))
 if window:
  w=np.outer(np.hanning(n),np.hanning(n));w/=np.sqrt(np.mean(w*w));F=F*w[:,:,None]
 f=np.fft.fft2(F,axes=(0,1))/(n*n);p,kx,ky,rad,u,band=grid(n);A=f[p];L=(A[:,5:7]*u).sum(-1);T=(A[:,5:7]*np.stack((-u[:,1],u[:,0]),-1)).sum(-1)
 v=np.concatenate((A[:,:5],L[:,None],T[:,None]),-1)
 return v,p,kx,ky,rad,u,band
def fit(D,limit,rank=3,physical=False,seed=41):
 F=np.stack([spectra(d)[0] for d in D]);_,_,kx,ky,rad,u,bands=spectra(D[0])
 scales=np.sqrt(2*np.mean(np.sum(abs(F)**2,axis=1),axis=0));scales=np.maximum(scales,1e-10);Y=F/scales
 if physical:Y[:,:,6]=0
 rng=np.random.default_rng(seed);modes=[];Ctrue={}
 for band in np.unique(bands):
  idx=np.where(bands==band)[0];Z=Y[:,idx,:].reshape(-1,7);C=Z.T@np.conj(Z)/len(D);C=(C+C.conj().T)/2;Ctrue[int(band)]=C
  eig,V=np.linalg.eigh(C)
  for j in np.argsort(-eig)[:rank]:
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
  idx=np.array([i for i in np.where(bands==m['band'])[0] if i not in used]);q=power[idx]+1e-12;q=q/q.sum()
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
def wave_coeff(W):
 K=np.array([[x,y] for x,y,_,_ in W]);C=np.stack([c for _,_,c,_ in W]);omega=2*np.pi*np.linalg.norm(K,axis=1)/N;u=K/np.linalg.norm(K,axis=1,keepdims=True)
 # Separate longitudinal gradient and transverse. Potential chosen so d/dx h yields L*u.x.
 H=C[:,5]/(1j*omega);px=C[:,5]*u[:,0]-C[:,6]*u[:,1];py=C[:,5]*u[:,1]+C[:,6]*u[:,0]
 return K,np.concatenate((C[:,:5],px[:,None],py[:,None],H[:,None]),-1)
def cell_seed(x,y,seed):return int((seed^(int(x)*0x9e3779b1)^(int(y)*0x85ebca77))&0xffffffff)
def wave_field(W,xy,seed=174,overlap=False,cell=64):
 K,C=wave_coeff(W);shape=xy.shape[:-1];X=xy.reshape(-1,2);out=np.zeros((len(X),7))
 def eval_at(P,ix,iy):
  rr=np.random.default_rng(cell_seed(ix,iy,seed));phase=rr.uniform(0,2*np.pi,len(K))
  E=np.exp(1j*(2*np.pi/N*(P@K.T)+phase));v=2*(E@C).real
  return v
 if not overlap:return eval_at(X,0,0)[:,:7].reshape(shape+(7,))
 cellxy=np.floor(X/cell).astype(int);t=X/cell-cellxy;H=t*t*(3-2*t);dH=6*t*(1-t)/cell
 ws=np.stack(((1-H[:,0])*(1-H[:,1]),H[:,0]*(1-H[:,1]),(1-H[:,0])*H[:,1],H[:,0]*H[:,1]),-1)
 dx=np.stack((-dH[:,0]*(1-H[:,1]),dH[:,0]*(1-H[:,1]),-dH[:,0]*H[:,1],dH[:,0]*H[:,1]),-1)
 dy=np.stack((-(1-H[:,0])*dH[:,1],-H[:,0]*dH[:,1],(1-H[:,0])*dH[:,1],H[:,0]*dH[:,1]),-1)
 S=np.sqrt((ws*ws).sum(1));dsx=(ws*dx).sum(1)/S;dsy=(ws*dy).sum(1)/S
 q=ws/S[:,None];qx=dx/S[:,None]-ws*dsx[:,None]/S[:,None]**2;qy=dy/S[:,None]-ws*dsy[:,None]/S[:,None]**2
 for j,off in enumerate([(0,0),(1,0),(0,1),(1,1)]):
  cells=cellxy+np.array(off)
  for ix,iy in np.unique(cells,axis=0):
   mask=(cells[:,0]==ix)&(cells[:,1]==iy)&((q[:,j]!=0)|(qx[:,j]!=0)|(qy[:,j]!=0))
   if not mask.any():continue
   v=eval_at(X[mask],ix,iy);out[mask]+=q[mask,j,None]*v[:,:7]
   # exact derivative of normalized blend for longitudinal height part; transverse
   # component is blended as a vector field, not asserted curl-free.
   out[mask,5]+=qx[mask,j]*v[:,7];out[mask,6]+=qy[mask,j]*v[:,7]
 return out.reshape(shape+(7,))
def phase_indices(cx,cy,w,seed):
 # Defined uint32 avalanche, same operation order as research GLSL.
 x=(np.int64(cx)[:,None]*0x9e3779b1)&0xffffffff
 y=(np.int64(cy)[:,None]*0x85ebca77)&0xffffffff
 z=(np.int64(w)[None,:]*0xc2b2ae35)&0xffffffff
 h=(x^y^z^seed)&0xffffffff;h=(h^(h>>16))*0x7feb352d&0xffffffff
 h=(h^(h>>15))*0x846ca68b&0xffffffff;h=h^(h>>16)
 return h&7
def wave_discrete(W,xy,seed=607,cell=64,diagnostic=False):
 # Eight equally-probable rotations preserve zero mean and second moment.
 # Quintic partition: normalized weights and derivatives. One sincos of
 # spatial phase per wave, combine four constant-complex phase roots.
 K,C=wave_coeff(W);shape=xy.shape[:-1];X=xy.reshape(-1,2);g=np.floor(X/cell).astype(int);t=X/cell-g
 H=t**3*(10+t*(-15+6*t));dH=30*t*t*(t-1)**2/cell
 ws=np.stack(((1-H[:,0])*(1-H[:,1]),H[:,0]*(1-H[:,1]),(1-H[:,0])*H[:,1],H[:,0]*H[:,1]),-1)
 dx=np.stack((-dH[:,0]*(1-H[:,1]),dH[:,0]*(1-H[:,1]),-dH[:,0]*H[:,1],dH[:,0]*H[:,1]),-1)
 dy=np.stack((-(1-H[:,0])*dH[:,1],-H[:,0]*dH[:,1],(1-H[:,0])*dH[:,1],H[:,0]*dH[:,1]),-1)
 S=np.sqrt((ws*ws).sum(1));sx=(ws*dx).sum(1)/S;sy=(ws*dy).sum(1)/S
 q=ws/S[:,None];qx=dx/S[:,None]-ws*sx[:,None]/S[:,None]**2;qy=dy/S[:,None]-ws*sy[:,None]/S[:,None]**2
 roots=np.array([1+0j,(1+1j)/np.sqrt(2),1j,(-1+1j)/np.sqrt(2),-1+0j,(-1-1j)/np.sqrt(2),-1j,(1-1j)/np.sqrt(2)])
 Z=np.zeros((len(X),len(K)),np.complex128);Zx=Z.copy();Zy=Z.copy();E=np.exp(1j*(2*np.pi/N*(X@K.T)))
 if diagnostic:ref=np.zeros((len(X),8))
 for j,(ix,iy) in enumerate([(0,0),(1,0),(0,1),(1,1)]):
  phase=roots[phase_indices(g[:,0]+ix,g[:,1]+iy,np.arange(len(K)),seed)]
  Z+=q[:,j,None]*phase;Zx+=qx[:,j,None]*phase;Zy+=qy[:,j,None]*phase
  if diagnostic:
   v=2*(E*phase@C).real;ref+=q[:,j,None]*v;ref[:,5]+=qx[:,j]*v[:,7];ref[:,6]+=qy[:,j]*v[:,7]
 v=2*(E*Z@C).real;v[:,5]+=2*np.sum(E*Zx*C[:,7][None,:],axis=1).real;v[:,6]+=2*np.sum(E*Zy*C[:,7][None,:],axis=1).real
 if diagnostic:return v.reshape(shape+(8,)),float(np.max(abs(v-ref)))
 return v[:,:7].reshape(shape+(7,))
def wave_pack(W):
 # 4B signed frequency pair + 28B seven complex FP16 components. Seed/header 32B.
 # For physical variant keep zero T in layout for portable shared decoder.
 b=bytearray()
 for x,y,c,_ in W:
  b.extend(np.array([x,y],dtype='<i2').tobytes())
  b.extend(np.stack((c.real,c.imag),-1).astype('<f2').tobytes())
 assert len(b)==32*len(W)
 Q=[]
 for i in range(len(W)):
  p=b[32*i:32*i+32];x,y=np.frombuffer(p[:4],'<i2');a=np.frombuffer(p[4:],'<f2').reshape(7,2);Q.append((int(x),int(y),a[:,0].astype(float)+1j*a[:,1].astype(float),W[i][3]))
 for t,u in zip(W,Q):assert t[:2]==u[:2] and np.array_equal(t[2],u[2])
 return Q,len(b)+32
def rpn(D,seed):
 # Shared phase of real random noise FFT: Hermitian, shared across all channels.
 n=len(D);rng=np.random.default_rng(seed);w=np.outer(np.hanning(n),np.hanning(n));w/=np.sqrt(np.mean(w*w));F=np.fft.fft2((D-D.mean((0,1)))*w[:,:,None],axes=(0,1));P=np.fft.fft2(rng.standard_normal((n,n)));P/=np.maximum(abs(P),1e-20);F[0,0]=0
 return np.fft.ifft2(F*P[:,:,None],axes=(0,1)).real
def normal_noise(D,seed):
 # Strong stationary radial spectrum detail-normal baseline, no albedo/rough/AO cross-correlations.
 n=len(D[0]);rng=np.random.default_rng(seed);k=np.fft.fftfreq(n)*n;Y,X=np.meshgrid(k,k,indexing='ij');r=np.sqrt(X*X+Y*Y)
 Fs=np.stack([np.fft.fft2(d[:,:,5:7]-d[:,:,5:7].mean((0,1)),axes=(0,1)) for d in D]);power=np.mean(abs(Fs)**2,axis=0);out=np.zeros((n,n,7))
 for c in range(2):
  P=np.fft.fft2(rng.standard_normal((n,n)));phase=P/np.maximum(abs(P),1e-20);amp=np.zeros((n,n))
  for lo,hi in zip([0,8,16,32,64],[8,16,32,64,100]):
   m=(r>=lo)&(r<hi);amp[m]=np.sqrt(power[:,:,c][m].mean())
  amp[0,0]=0;out[:,:,5+c]=np.fft.ifft2(amp*phase).real
 return out
def small_exemplar(D,size,seed):
 # Real training residual center crop, 8-bit signed per-channel with FP16 scales,
 # repeat with independent cell shifts and smooth variance-normalized overlap.
 p=D[(N-size)//2:(N+size)//2,(N-size)//2:(N+size)//2].copy();p-=p.mean((0,1));scale=np.maximum(abs(p).max((0,1)),1e-12).astype(np.float16).astype(float);scale=np.maximum(scale,1e-8);q=np.clip(np.rint(p/scale*127),-127,127).astype(np.int8);p=q.astype(float)/127*scale
 y,x=np.mgrid[:N,:N];X=np.stack((x,y),-1);cell=64;g=np.floor(X/cell).astype(int);t=X/cell-g;h=t*t*(3-2*t);out=np.zeros((N,N,7));W=np.stack(((1-h[:,:,0])*(1-h[:,:,1]),h[:,:,0]*(1-h[:,:,1]),(1-h[:,:,0])*h[:,:,1],h[:,:,0]*h[:,:,1]),-1);W/=np.sqrt((W*W).sum(-1,keepdims=True))
 for j,off in enumerate([(0,0),(1,0),(0,1),(1,1)]):
  C=g+np.array(off)
  for ix,iy in np.unique(C.reshape(-1,2),axis=0):
   mask=(C[:,:,0]==ix)&(C[:,:,1]==iy);rr=np.random.default_rng(cell_seed(ix,iy,seed));a,b=rr.integers(0,size,2)
   out[mask]+=W[:,:,j][mask,None]*p[(y[mask]+a)%size,(x[mask]+b)%size]
 return out,q.nbytes+16+32
def descriptors(D):
 F,p,kx,ky,rad,u,band=spectra(D);r=D-D.mean((0,1));rms=np.sqrt(np.mean(r*r,axis=(0,1)));std=np.maximum(rms,1e-12);z=r/std
 correlation=np.einsum('xyi,xyj->ij',z,z)/(len(D)**2)
 energy=np.array([2*np.sum(abs(F[band==b])**2,axis=0) for b in range(30)])
 curl=float(np.sum(abs(F[:,6])**2)/max(np.sum(abs(F[:,5:7])**2),1e-20))
 # channel standardized spectral peak share and kurtosis per channel.
 norm=(abs(F)**2)/(std**2)[None,:];power=norm.sum(-1);peaks=np.sort(power)[-10:].sum()/max(power.sum(),1e-20)
 return dict(rms=rms,cor=correlation,energy=energy,curl=curl,peak=float(peaks),kurt=np.mean(z**4,axis=(0,1)),skew=np.mean(z**3,axis=(0,1)))
def desc_error(ref,v):
 R0=ref['rms'];active=R0>1e-5
 rms=float(np.mean(abs(v['rms'][active]-R0[active])/R0[active])) if active.any() else 0
 C0=ref['cor'][np.ix_(active,active)];C=v['cor'][np.ix_(active,active)]
 # Compare band energies after per-feature total normalization (shape, not RMS).
 A=ref['energy'];B=v['energy'];ok=A.sum(0)>1e-10
 nA=A[:,ok]/np.maximum(A[:,ok].sum(0),1e-20);nB=B[:,ok]/np.maximum(B[:,ok].sum(0),1e-20)
 sp=float(np.mean(np.sum(abs(nA-nB),axis=0))) if ok.any() else 0
 return {'rms_rel_mean':rms,'cross_corr_rmse':float(np.sqrt(np.mean((C-C0)**2))) if C.size else 0,'spectral_shape_l1':sp,'curl_fraction':v['curl'],'peak10':v['peak'],'kurtosis_rel':float(np.mean(abs(v['kurt'][active]-ref['kurt'][active])/np.maximum(ref['kurt'][active],1))) if active.any() else 0,'rms':v['rms'].tolist()}
def shade_stats(A,B,angles=R.ANGLES_V):
 # Compare distributions rather than claiming point-matched generated features.
 p=np.array([.01,.05,.1,.25,.5,.75,.9,.95,.99]);d=[];std=[];mean=[]
 for phi in angles:
  x=R.shade(A,phi).reshape(-1,3);y=R.shade(B,phi).reshape(-1,3);d.append(np.mean(abs(np.quantile(x,p,axis=0)-np.quantile(y,p,axis=0))));std.append(np.mean(abs(x.std(0)-y.std(0))));mean.append(np.mean(abs(x.mean(0)-y.mean(0))))
 return {'quantile_mae':float(np.mean(d)),'std_mae':float(np.mean(std)),'mean_mae':float(np.mean(mean))}
def sampled_metrics(A,B):
 rng=np.random.default_rng(177);uv=rng.random((2048,2));lod=rng.uniform(0,3,len(uv));angle=rng.uniform(0,2*np.pi,len(uv));d=np.stack((np.cos(angle),np.sin(angle)),-1);M=R.chain(A);Q=R.chain(B)
 aa=R.tri(M,uv,lod);bb=R.tri(Q,uv,lod)
 result={'trilinear_distribution':shade_stats(aa,bb),'trilinear_point':R.metrics(aa,bb,R.ANGLES_V)}
 for ratio in [4,8]:
  x=np.zeros_like(aa);y=np.zeros_like(bb);width=(2**lod*ratio/N)[:,None]
  for t in (np.arange(8)+.5)/8-.5:
   x+=R.tri(M,uv+t*d*width,lod)/8;y+=R.tri(Q,uv+t*d*width,lod)/8
  result[f'aniso{ratio}_distribution']=shade_stats(x,y);result[f'aniso{ratio}_normal_std']=float(np.std(R.norm(y)[:,:2]))
 move=.17/N*d;A1=R.tri(M,uv+move,lod);B1=R.tri(Q,uv+move,lod);v=[];z=[]
 for phi in R.ANGLES_V:v.append(R.shade(A1,phi)-R.shade(aa,phi));z.append(R.shade(B1,phi)-R.shade(bb,phi))
 v=np.array(v);z=np.array(z);result['motion_delta_rms_ref']=float(np.sqrt(np.mean(v*v)));result['motion_delta_rms']=float(np.sqrt(np.mean(z*z)))
 return result
def anchor_scalar(D,f=4):
 # For even f, D U coarse stencil is [1/8,3/4,1/8] separable,
 # eigenvalues >=1/2 per axis. Project scalar detail onto kernel(D).
 n=len(D);m=n//f;Y=D[:,:,:5].reshape(m,f,m,f,5).mean((1,3));k=np.arange(m);lam=.75+.25*np.cos(2*np.pi*k/m);C=np.fft.ifft2(np.fft.fft2(Y,axes=(0,1))/(lam[:,None,None]*lam[None,:,None]),axes=(0,1)).real
 y,x=np.mgrid[:n,:n];u=(x+.5)/f-.5;v=(y+.5)/f-.5;ix=np.floor(u).astype(int);iy=np.floor(v).astype(int);fx=u-ix;fy=v-iy
 U=(C[iy%m,ix%m]*(1-fx[:,:,None])+C[iy%m,(ix+1)%m]*fx[:,:,None])*(1-fy[:,:,None])+(C[(iy+1)%m,ix%m]*(1-fx[:,:,None])+C[(iy+1)%m,(ix+1)%m]*fx[:,:,None])*fy[:,:,None]
 Q=D.copy();Q[:,:,:5]-=U;err=float(abs(Q[:,:,:5].reshape(m,f,m,f,5).mean((1,3))).max())
 assert err<1e-12
 return Q,{'anchor_max_error':err,'correction_max':float(abs(C).max()),'correction_F16_storage_bytes':C.size*2+16}
def feature_stats(A,B):
 true=features(A);pred=features(B);return {'point_rmse':float(np.sqrt(np.mean((true-pred)**2))),'shade_point':R.metrics(A.reshape(-1,9),B.reshape(-1,9),R.ANGLES_V)['shade'],'shade_distribution':shade_stats(A,B)}
def evaluate(asset,A):
 # Disjoint fixed 128 square source patches; 4 train, 2 heldout. No random
 # selection by success. Large source patch boundaries not assumed periodic.
 train=[A[y:y+N,x:x+N] for x,y in [(0,0),(512,0),(0,512),(512,512)]]
 test=[A[y:y+N,x:x+N] for x,y in [(256,256),(768,768)]]
 D=[residual(a) for a in train];train_desc=[descriptors(d) for d in D]
 # Train source diagnostics, no target high-res used for model.
 out={'train_diagnostics':{'mean_curl':float(np.mean([r['curl'] for r in train_desc])),'max_peak10':float(max(r['peak'] for r in train_desc)),'mean_kurt':np.mean([r['kurt'] for r in train_desc],0).tolist(),'rms':np.mean([r['rms'] for r in train_desc],0).tolist()},'models':{},'heldout':{}}
 y,x=np.mgrid[:N,:N];xy=np.stack((x,y),-1);models={}
 for W,rank,physical in [(64,2,False),(128,3,False),(128,3,True)]:
  waves,meta=fit(D,W,rank,physical);waves,nb=wave_pack(waves);key=f'wave{W}-r{rank}-'+('height' if physical else 'full');out['models'][key]={**meta,'bytes':nb};models[key]=waves
 for i,A in enumerate(test):
  M=R.chain(A);opaque=bool(np.all(A[:,:,8]==1));AST={b:[R.astc(a,b,opaque) for a in M] for b in [4,6,8]}
  native=AST[6][2:];base=R.resize(native[0][0],N);nb=sum(x[1] for x in native);truth=residual(A);ref=descriptors(truth)
  stats={}
  # Compare source-derived true coarse baseline and actual compressed base.
  choices={'low-native':(base,np.zeros_like(truth),nb),'normal-noise':(None,normal_noise(D,601+i),nb+128),'RPN-train-exemplar':(None,rpn(D[0],603+i),nb+N*N*7+16)}
  for s in [16,32]:
   d,b=small_exemplar(D[0],s,605+i);choices[f'exemplar{s}-overlap']=(None,d,nb+b)
  for key,W in models.items():
   for over in [False,True]:
    d=wave_field(W,xy,seed=607+i,overlap=over);k=key+('-overlap' if over else '-periodic');choices[k]=(None,d,nb+out['models'][key]['bytes'])
    # optional offline scalar anchor (cost if correction map stored; not free runtime)
    if over and 'wave128' in key and 'full' in key:
     q,anc=anchor_scalar(d);choices[k+'-scalar-anchor']=(None,q,nb+out['models'][key]['bytes']+anc['correction_F16_storage_bytes']);out['models'][k+'-anchor']=anc
  for key,W in models.items():
   if 'wave128' in key:
    d=wave_discrete(W,xy,seed=607+i);choices[key+'-discrete-quintic']=(None,d,nb+out['models'][key]['bytes'])
  # actual authored native formats as point-fidelity controls, different purpose.
  for b in [4,6,8]:
   q=AST[b][0][0];choices[f'ASTC{b}-authored']=(q,features(q)-features(base),sum(x[1] for x in AST[b]))
  # prior non-affine learned residual dictionary, same held-out authored material
  # available for compression and therefore not a synthesis baseline of unseen content.
  act=np.where(np.ptp(A.reshape(-1,9),axis=0)>1e-12)[0].tolist()
  if not act:act=[0]
  cfg=('vq',4,'product3',16,4,2);Q,I=ADV.candidate(M,AST[6][2:],act,cfg,shift=2,exact_alpha=False);choices['prior-authored-codec']=(Q[0],features(Q[0])-features(base),I['bytes'])
  for key,(Q,d,b) in choices.items():
   if Q is None:Q=compose(base,d)
   # Actual high-frequency residual after clamp relative to same base, role conversion.
   actual=features(Q)-features(base);v=descriptors(actual)
   # Feature-level distribution error of full materials; not point matching for synthesis.
   F=feature_stats(A,Q);F.update(sampled_metrics(A,Q))
   # Compare source low-frequency means and local block drift (scalars/slope separate).
   f=4;m=N//f;P=(features(Q)-features(base)).reshape(m,f,m,f,7).mean((1,3))
   F['coarse_scalar_mean_drift_rms']=float(np.sqrt(np.mean(P[:,:,:5]**2)));F['coarse_slope_mean_drift_rms']=float(np.sqrt(np.mean(P[:,:,5:]**2)));F['bytes']=b;F['detail_stats']=desc_error(ref,v)
   # Compare reference residual variance and shade distribution, explicitly not point fidelity.
   stats[key]=F
  # Domain shift/stationarity guard: train/test residual descriptors and coarse feature means.
  mean_ref=np.mean([d['rms'] for d in train_desc],0);active=mean_ref>1e-5;shift=float(np.mean(abs(ref['rms'][active]-mean_ref[active])/mean_ref[active])) if active.any() else 0
  out['heldout'][str(i)]={'reference_rms':ref['rms'].tolist(),'source_curl':ref['curl'],'source_peak10':ref['peak'],'source_kurt':ref['kurt'].tolist(),'stationary_rms_shift':shift,'metrics':stats}
 return out
if __name__=='__main__':
 import sys
 result={}
 for asset in ['wood_floor','fabric_leather_01','denim_fabric','rock_04','ToyCar']:
  if len(sys.argv)>1 and not any(k in asset for k in sys.argv[1:]):continue
  A=R.toy() if asset=='ToyCar' else R.public(asset);D=evaluate(asset,A);result[asset]=D
  print(asset,D['train_diagnostics'],flush=True)
  for i,rr in D['heldout'].items():print('held',i,[(k,v['bytes'],round(v['detail_stats']['spectral_shape_l1'],3),round(v['detail_stats']['cross_corr_rmse'],3),round(v['shade_distribution']['quantile_mae'],5)) for k,v in rr['metrics'].items()],flush=True)
  print('ROW='+json.dumps({asset:D}),flush=True)
 print('RESULTS='+json.dumps(result))

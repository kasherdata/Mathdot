import numpy as np,json
from microdetail_corrected import *
def fit_excluding(D,limit,excluded,rank=3,physical=False,seed=41):
 F=np.stack([spectra(d)[0] for d in D]);_,_,kx,ky,rad,u,bands=spectra(D[0])
 scales=np.sqrt(2*np.mean(np.sum(abs(F)**2,axis=1),axis=0));scales=np.maximum(scales,1e-10);Y=F/scales
 if physical:Y[:,:,6]=0
 Y[:,list(excluded),:]=0
 rng=np.random.default_rng(seed);modes=[];Ctrue={}
 for band in np.unique(bands):
  idx=np.array([i for i in np.where(bands==band)[0] if i not in excluded]);
  if not len(idx):continue
  Z=Y[:,idx,:].reshape(-1,7);C=Z.T@np.conj(Z)/len(D);C=(C+C.conj().T)/2;Ctrue[int(band)]=C
  eig,V=np.linalg.eigh(C)
  for j in np.argsort(-eig)[:rank]:
   if eig[j]>1e-12:modes.append({'band':int(band),'val':float(eig[j]),'vec':V[:,j],'m':1})
 modes=sorted(modes,key=lambda d:-d['val'])[:limit]
 for _ in range(limit-len(modes)):
  # Greedy energy spreading, do not exceed unique frequency capacity in each band.
  used={b:sum(m['m'] for m in modes if m['band']==b) for b in Ctrue}
  eligible=[m for m in modes if used[m['band']]<sum(i not in excluded for i in np.where(bands==m['band'])[0])]
  if not eligible:break
  max(eligible,key=lambda m:m['val']/m['m'])['m']+=1
 W=[];power=np.mean(np.sum(abs(Y)**2,axis=-1),axis=0);used=set()
 for m in modes:
  idx=np.array([i for i in np.where(bands==m['band'])[0] if i not in used and i not in excluded]);q=power[idx]+1e-12;q=q/q.sum()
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

def fit_carrier(D,limit=128,count=16,physical=False):
 F=np.stack([spectra(d)[0] for d in D]);_,_,kx,ky,rad,u,bands=spectra(D[0]);scales=np.maximum(np.sqrt(2*np.mean(np.sum(abs(F)**2,axis=1),axis=0)),1e-10);Y=F/scales
 if physical:Y[:,:,6]=0
 power=np.sum(abs(Y)**2,axis=-1);mean=power.mean(0);stability=power.min(0)/np.maximum(power.max(0),1e-20)
 ids=np.argsort(-mean);sel=[int(i) for i in ids if stability[i]>=.1][:count]
 W=[]
 for i in sel:
  Z=Y[:,i,:];C=Z.T@Z.conj()/len(D);eig,v=np.linalg.eigh((C+C.conj().T)/2);j=eig.argmax();c=np.sqrt(max(eig[j],0))*v[:,j]*scales;c=c.real.astype(np.float16).astype(float)+1j*c.imag.astype(np.float16).astype(float)
  W.append((int(kx[i]),int(ky[i]),c,int(bands[i])))
 B,meta=fit_excluding(D,limit-len(W),set(sel),physical=physical);W,wb=wave_pack(W);B,bb=wave_pack(B)
 return W,B,{'carrier_count':len(W),'noise_count':len(B),'carrier_energy_fraction':float(mean[sel].sum()/mean.sum()),'carrier_min_stability':float(stability[sel].min()),'parameter_bytes':wb+bb-16,'broad':meta}
def run():
 A=R.public('denim_fabric');train=[A[y:y+N,x:x+N] for x,y in [(0,0),(512,0),(0,512),(512,512)]];D=[residual(a) for a in train];y,x=np.mgrid[:N,:N];xy=np.stack((x,y),-1);O={}
 for count in [8,16,32]:
  W,B,meta=fit_carrier(D,128,count,physical=True);O[str(count)]={'meta':meta,'heldout':{}}
  for i,(x0,y0) in enumerate([(256,256),(768,768)]):
   A0=A[y0:y0+N,x0:x0+N];native=R.astc(R.mip(R.mip(A0)),6,True);base=R.resize(native[0],N);detail=wave_field(W,xy,seed=607,overlap=False)+wave_discrete(B,xy,seed=607+i);Q=compose(base,detail)
   d=desc_error(descriptors(residual(A0)),descriptors(features(Q)-features(base)));f=feature_stats(A0,Q);f.update(sampled_metrics(A0,Q));f['detail_stats']=d;O[str(count)]['heldout'][str(i)]=f
 print(json.dumps(O))
run()

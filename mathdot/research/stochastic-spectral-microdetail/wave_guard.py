import numpy as np,json
import microdetail_corrected as M
def orientation_diag():
 out={}
 for name in ['wood_floor','fabric_leather_01','denim_fabric','rock_04','ToyCar']:
  a=M.R.toy() if name=='ToyCar' else M.R.public(name);q=[]
  for x,y in [(0,0),(512,0),(0,512),(512,512),(256,256),(768,768)]:
   d=M.residual(a[y:y+128,x:x+128]);good=M.descriptors(d)['curl'];d[:,:,6]*=-1;bad=M.descriptors(d)['curl'];q.append({'xy':[x,y],'row_down_corrected':good,'unflipped':bad})
  out[name]=q
 return out
def test():
 rng=np.random.default_rng(331);a=M.R.public('fabric_leather_01');D=[M.residual(a[y:y+128,x:x+128]) for x,y in [(0,0),(512,0),(0,512),(512,512)]]
 W,_=M.fit(D,128,rank=3,physical=True);W,_=M.wave_pack(W)
 xy=rng.uniform(-64,320,(4096,2));# include exact cell borders / both sides
 xy[:64,0]=np.arange(64)%5*64.0;xy[64:128,1]=np.arange(64)%5*64.0
 V,e=M.wave_discrete(W,xy,diagnostic=True);max_grad=0;rel=0
 for dim in [0,1]:
  d=np.zeros(2);d[dim]=1e-4
  Q,_=M.wave_discrete(W,xy+d,diagnostic=True);P,_=M.wave_discrete(W,xy-d,diagnostic=True)
  g=(Q[:,7]-P[:,7])/(2e-4);err=g-V[:,5+dim];max_grad=max(max_grad,float(abs(err).max()));rel=max(rel,float(np.sqrt(np.mean(err**2))/max(np.sqrt(np.mean(g*g)),1e-12)))
 # seam derivatives on x=64 and y grid; smooth C2 quintic field and slope normal derivative.
 xy=np.stack((np.full(256,64.),rng.uniform(-16,144,256)),-1);h=1e-4;delta=np.array([h,0]);A=M.wave_discrete(W,xy-delta);B=M.wave_discrete(W,xy);C=M.wave_discrete(W,xy+delta)
 ds=float(np.max(abs((C-B)/h-(B-A)/h)));seam=float(np.max(abs(C-A)))
 # Repeat correlation at 128-pixel lattice increment, no screen-space reseeding.
 y,x=np.mgrid[:128,:128];xy=np.stack((x,y),-1)
 def corr(a,b):
  A=a.reshape(-1,7);B=b.reshape(-1,7);A-=A.mean(0);B-=B.mean(0)
  return (np.mean(A*B,axis=0)/np.maximum(A.std(0)*B.std(0),1e-12)).tolist()
 P=M.wave_field(W,xy,seed=73,overlap=False);Q=M.wave_field(W,xy+np.array([128,0]),seed=73,overlap=False)
 U=M.wave_discrete(W,xy,seed=73);T=M.wave_discrete(W,xy+np.array([128,0]),seed=73)
 # Exact spectral covariance of periodic sparse waves, before window/clamp.
 F,*_=M.spectra(P,window=False);_,_,kx,ky,_,_,bands=M.spectra(P,window=False)
 E={b:np.zeros((7,7),np.complex128) for b in range(30)}
 for x,y,c,b in W:E[b]+=c[:,None]*c[None,:].conj()
 err=0;den=0
 for b in E:
  z=F[bands==b];C=z.T@z.conj();err+=np.linalg.norm(C-E[b],'fro');den+=np.linalg.norm(E[b],'fro')
 # Coarse anchor separable inverse exact even-ratio stencil.
 anchor={}
 for f in (2,4,8):
  a=rng.standard_normal((128,128,7));q,I=M.anchor_scalar(a,f);anchor[f]=I
 # Periodic analytic rectangle average (unclamped material features only).
 K,C=M.wave_coeff(W);phase=np.random.default_rng(M.cell_seed(0,0,73)).uniform(0,2*np.pi,len(K))
 p=rng.uniform(0,128,(256,2));theta=rng.uniform(0,2*np.pi,len(p));u=np.stack((np.cos(theta),np.sin(theta)),-1);v=np.stack((-np.sin(theta),np.cos(theta)),-1)
 L=rng.uniform(.1,8,(len(p),2));t,q=np.polynomial.legendre.leggauss(24);xx,yy=np.meshgrid(t,t,indexing='ij');ww=np.outer(q,q).ravel()/4;errrect=0
 for j in range(len(p)):
  pts=p[j]+xx.ravel()[:,None]*u[j]*L[j,0]/2+yy.ravel()[:,None]*v[j]*L[j,1]/2
  exact=M.wave_field(W,pts,seed=73,overlap=False);num=ww@exact
  atten=np.sinc(K@u[j]*L[j,0]/128)*np.sinc(K@v[j]*L[j,1]/128)
  E0=np.exp(1j*(2*np.pi/128*(K@p[j])+phase));pred=2*((E0*atten)@C[:,:7]).real
  errrect=max(errrect,float(abs(pred-num).max()))
 # Uniform discrete roots (empirical hash, exact root set moment proof separately).
 phase=M.phase_indices(rng.integers(-10000,10000,8192),rng.integers(-10000,10000,8192),np.arange(128),71);hist=np.bincount(phase.ravel(),minlength=8)
 return {'combined_vs_naive_max':e,'gradient_queries':8192,'gradient_fd_max':max_grad,'gradient_relative_rms':rel,'seam_value_difference':seam,'seam_first_derivative_delta':ds,'repeat_corr_periodic':corr(P,Q),'repeat_corr_discrete_overlap':corr(U,T),'periodic_cov_relative_error':float(err/max(den,1e-20)),'anchor':anchor,'rectangle_queries':256,'rectangle_exact_sinc_max_error':errrect,'phase_histogram':hist.tolist()}
print(json.dumps({'orientation':orientation_diag(),'math':test()}))

from basis_grid import *
def energy_gradient(S,M,coords,B=6):
 # Log total sampled spectral response (uniform positive wavelength sum), exact path derivatives.
 params=as_params(coords);ib=np.minimum(B-1,np.floor(-M['d'][:,2]*B).astype(int));mask=np.eye(B)[ib].T
 energy=np.zeros((len(params),B));grad=np.zeros((len(params),B,3));spectra=[]
 for l in LAM:
  W0=scattering_weights(S,M,l);a=np.array([absorption(l,*p) for p in params]);m,o,d=pigments(l);Y=np.zeros((len(params),B))
  for j in range(0,len(params),12):
   A=a[j:j+12];W=W0[:,None]*np.exp(-(M['L']@A.T));z=(mask@W).T;Y[j:j+len(A)]=z
   epi=(mask@(W*M['L'][:,0,None])).T;derm=(mask@(W*M['L'][:,1,None])).T
   energy[j:j+len(A)]+=z
   grad[j:j+len(A),:,0]-=m*epi;grad[j:j+len(A),:,1]-=o*derm;grad[j:j+len(A),:,2]-=d*derm
  spectra.append(Y)
 return np.stack(spectra,axis=-1),np.log(np.maximum(1e-30,energy)),grad/np.maximum(1e-30,energy[:,:,None])
def atlas_logamp(ax,Q,coords):
 # Q shape grid x grid x grid x angular-bin x [value, three partials].
 out=[];bounds=[]
 for p in coords:
  ix=[np.clip(np.searchsorted(a,z)-1,0,len(a)-2) for a,z in zip(ax,p)]
  h=np.array([a[i+1]-a[i] for a,i in zip(ax,ix)]);t=(p-np.array([a[i] for a,i in zip(ax,ix)]))/h
  A=Q[ix[0]:ix[0]+2,ix[1]:ix[1]+2,ix[2]:ix[2]+2];Y=A[...,0];G=A[...,1:]
  U=(2**-11*np.abs(A)+2**-25)/(1-2**-11)
  W=np.einsum('i,j,k->ijk',*[np.array([1-z,z]) for z in t]);lin=np.einsum('ijk,ijkb->b',W,Y)
  delta=np.stack(np.meshgrid(*[np.array([t[i],t[i]-1])*h[i] for i in range(3)],indexing='ij'),-1)
  lower=np.max(Y-U[...,0]+np.sum(G*delta[...,None,:]-U[...,1:]*np.abs(delta[...,None,:]),axis=-1),axis=(0,1,2))
  upper=np.einsum('ijk,ijkb->b',W,Y+U[...,0])
  # Trilinear plus sum of one-coordinate cubic Hermite corrections, weighted linearly on other two coordinates.
  z=lin.copy()
  for d in range(3):
   r=t[d];v=np.array([2*r**3-3*r*r+1,-2*r**3+3*r*r])-np.array([1-r,r]);g=np.array([r**3-2*r*r+r,r**3-r*r])*h[d]
   weights=[np.array([1-z,z]) for z in t];weights[d]=v;Wv=np.einsum('i,j,k->ijk',*weights)
   weights[d]=g;Wg=np.einsum('i,j,k->ijk',*weights)
   z+=np.einsum('ijk,ijkb->b',Wv,Y)+np.einsum('ijk,ijkb->b',Wg,G[...,d])
  out.append(np.exp(np.clip(z,lower,upper)));bounds.append(np.stack([np.exp(lower),np.exp(upper)],-1))
 return np.stack(out),np.stack(bounds)
def run_amp():
 S=Skin();M=make_mis(S,.7,25000);ax=state_grid(5);G=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3)
 train,Y,grad=energy_gradient(S,M,G);shape=train/np.maximum(1e-20,train.sum(-1,keepdims=True));Q=np.concatenate([Y[...,None],grad],-1).reshape(5,5,5,*Y.shape[1:],4).astype(np.float16).astype(float)
 q=qmc.Sobol(3,scramble=True,seed=681).random_base2(6);params=np.array([.1,.15,.1])+q*np.array([7.9,2.55,.85]);coords=np.c_[params[:,0],params[:,1]*params[:,2],params[:,1]*(1-params[:,2])]
 test=spectrum_data(S,M,params);amp=test.sum(-1);P,B=atlas_logamp(ax,Q,coords);lin=np.exp(interp_grid(ax,Y.reshape(5,5,5,*Y.shape[1:]),coords,True))
 print('amplitude finite measure','L2 Hermite, linear log',np.linalg.norm(P-amp)/np.linalg.norm(amp),np.linalg.norm(lin-amp)/np.linalg.norm(amp),'mean rel',np.mean(abs(P-amp)/amp),np.mean(abs(lin-amp)/amp),'violations',np.sum((amp<B[...,0]-1e-10)|(amp>B[...,1]+1e-10)),'5% width',np.sum(B[...,1]/B[...,0]-1<=.05),'of',amp.size,flush=True)
 tr,te=lights();a,b=meta_lights(train[len(train)//2].sum(0));te.update({'metaA':a,'metaB':b});E=color(test,te)
 for K in [6,8,12]:
  H,C=positive_basis(shape,K);HP=H.astype(np.float16).astype(float)
  # Renormalize basis to unit spectral sum; coefficient becomes positive shape mixture.
  mass=HP.sum(1);HP=HP/mass[:,None];C=C*mass[None,None,:];C=C/np.maximum(1e-20,C.sum(-1,keepdims=True));C=C.reshape(5,5,5,*shape.shape[1:-1],K)
  coeff=interp_grid(ax,C,coords,True);coeff=np.maximum(0,coeff);coeff/=np.maximum(1e-20,coeff.sum(-1,keepdims=True))
  J=coeff@HP
  for name,p in [('oracleAmp',amp),('logAmp',lin),('HermiteAmp',P)]:
   R=J*p[...,None];eval_errors('normalized basis '+str(K)+name,color(R,te),E)
   print('normalized budget',K,name,'bytes',2*(C.size+HP.size+Q.size),'maximum summed exit bins',R.sum(1).max(),flush=True)
if __name__=='__main__':run_amp()

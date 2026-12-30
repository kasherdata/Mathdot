from pigment_lut import *
def run_pipeline():
 S=Skin();M=make_mis(S,.7,30000);B=6
 q=qmc.Sobol(3,scramble=True,seed=681).random_base2(5);ps=np.array([.1,.15,.1])+q*np.array([7.9,2.55,.85])
 R=spectrum_data(S,M,ps,B);tr,te=lights();a,b=meta_lights(R[0].sum(0));te.update({'metaA':a,'metaB':b});E=color(R,te)
 ib=np.minimum(B-1,np.floor(-M['d'][:,2]*B).astype(int));idxall=sorted(set(np.rint(np.linspace(0,len(LAM)-1,16)).astype(int))|set(np.rint(np.linspace(0,len(LAM)-1,31)).astype(int)))
 vals={};N=8
 for i in idxall:
  lam=LAM[i];W0=scattering_weights(S,M,lam);M0=np.zeros((len(ps),B,3))
  for j in range(B):
   sel=ib==j;L=M['L'][sel];W=W0[sel];ax,ay=axes(lam,N);Q,F0=log_grid(L,W,ax,ay);Q=Q.astype(np.float16).astype(float)
   M0[:,j]=np.array([eval_grid(ax,ay,Q,F0,*absorption(lam,*p),True)[:3] for p in ps])
  vals[i]=M0
 for K in [16,31]:
  idx=np.rint(np.linspace(0,len(LAM)-1,K)).astype(int);Y=np.stack([vals[i] for i in idx],axis=-1)
  z=basis(idx);Lw=np.stack(list(te.values()))[:,:,None]*cie(LAM)[None,:,:]
  BW=np.einsum('wk,lwc->klc',z,Lw)
  P,lo,hi=[np.einsum('...k,klc->...lc',Y[:,:,j,:],BW) for j in range(3)]
  Rk=np.einsum('...k,klc->...lc',R[...,idx],BW)
  # Convex interval bounds only the sampled-knot transport reconstruction, not spectral interpolation.
  violations=np.sum((Rk<lo-1e-10)|(Rk>hi+1e-10));delta=np.linalg.norm(np.maximum(abs(P-lo),abs(P-hi)),axis=-1)
  accept=delta<=.02/1.02*np.linalg.norm(P,axis=-1);false=np.sum(accept&(np.linalg.norm(P-Rk,axis=-1)>.02*np.linalg.norm(Rk,axis=-1)))
  eval_errors('pipeline '+str(K),P,E);eval_errors('knot-only '+str(K),Rk,E);eval_errors('absorption-only '+str(K),P,Rk)
  print('pipeline',K,'XYZ interval violations',violations,'2% admissions',accept.sum(),'of',accept.size,'false',false,'table bytes',K*B*(N*N*4*2+4),flush=True)
if __name__=='__main__':run_pipeline()

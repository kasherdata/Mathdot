from spectral import *
def run_angles():
 S=Skin();params=[(.2,.35,.8),(2.,1.,.65),(6.,2.2,.25)];tr,te=lights()
 refs={}
 for mu in [.25,.7,.95]:
  M=make_mis(S,mu,20000);refs[mu]=spectrum_data(S,M,params,6)
 reference=refs[.7];norm=reference/np.maximum(1e-20,reference.sum(-1,keepdims=True))
 for mu in [.25,.95]:
  E=refs[mu];P=norm*E.sum(-1,keepdims=True) # oracle correct amplitude, shape borrowed from other incident cosine.
  eval_errors('fixed .7 shape, oracle amplitude at '+str(mu),color(P,te),color(E,te))
  eval_errors('fixed .7 full pigment response at '+str(mu),color(reference,te),color(E,te))
  print('shape angle',mu,'energy error',np.linalg.norm(reference.sum(-1)-E.sum(-1))/np.linalg.norm(E.sum(-1)),'min/max energy per bin ratio',np.min(E.sum(-1)/reference.sum(-1)),np.max(E.sum(-1)/reference.sum(-1)),flush=True)
if __name__=='__main__':run_angles()

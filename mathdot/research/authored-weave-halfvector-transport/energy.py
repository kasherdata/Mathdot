from model import *
def energy():
 for kind in ['silk','linen','velvet','narrow','flat']:
  E=fabric(kind);S=grid(E,64);U=qmc.Sobol(2,scramble=True,seed=99).random_base2(10);D=np.array([dvec(np.rad2deg(np.arccos(z)),360*p) for z,p in U if z>1e-5]);A=np.stack([direction_factor(E,S,d,visibility(E,S,d,.012)) for d in D])
  for th in [0,30,60,78,85]:
   for az in [0,45]:
    v=dvec(th,az);av=direction_factor(E,S,v);out=np.mean([render_pair(E,S,v,l,av,a).mean(0) for l,a in zip(D,A)],0)*2*np.pi
    # unit uniform radiance over hemisphere; directional hemispherical reflectance by reciprocity; physical model single scatter.
    print('energy model',kind,th,az,'RGB',out,flush=True)
if __name__=='__main__':energy()

from model import *
def compare(s,m,anchor,view,a):
 configs=[(8,4,1),(8,4,4),(16,4,1),(16,8,1),(16,8,2),(16,8,8)]
 tests=[('anchor',s,anchor,view,a),('near .02',s,[1.12,1.62,0],view,a),('near .10',s,[1.2,1.62,0],view,a),('moving bench',m,anchor,view,a),('rough negative',s,anchor,view,.35)]
 U=qmc.Sobol(4,scramble=True,seed=508).random_base2(16)
 Y=[paths(t,p,v,r,U)[0] for _,t,p,v,r in tests]
 for b1,b2,reps in configs:
  C=cache(s,anchor,view,a,b1,b2,reps);i,j=ids(U,b1,b2)
  for (name,*_),y in zip(tests,Y):
   var=y.var(0).sum()
   print('training',b1,b2,reps,name,[(k,round(float((y-C[k][i,j]).var(0).sum()/var),4)) for k in ['row','r1','r2','r4','full']],flush=True)
 # Repeat actual low-spp QMC estimates on independently scrambled net; same path count per method.
 b1,b2,reps=16,4,1;C=cache(s,anchor,view,a,b1,b2,reps)
 for name,ss,p,v,r in tests:
  ref=paths(ss,p,v,r,qmc.Sobol(4,scramble=True,seed=127).random_base2(18))[0].mean(0)
  for pow2 in [2,4,6]:
   batch=np.concatenate([qmc.Sobol(4,scramble=True,seed=by+771).random_base2(pow2) for by in range(256)])
   Y,ray,_,_=paths(ss,p,v,r,batch);i,j=ids(batch,b1,b2);A=Y.reshape(256,2**pow2,3).mean(1);base=np.mean(np.sum((A-ref)**2,1))
   z={}
   for k in ['row','r1','r2','r4','full']:
    B=C[k];control=B[i,j];est=(Y-control).reshape(256,2**pow2,3).mean(1)+B.mean((0,1));z[k]=np.mean(np.sum((est-ref)**2,1))/base
   print('QMC',name,'spp',2**pow2,'base MSE',base,'ratio',z,flush=True)
if __name__=='__main__':
 s=make_scene();m=make_scene(.12);compare(s,m,[1.1,1.62,0.],[-.85,.05,.526],.18)

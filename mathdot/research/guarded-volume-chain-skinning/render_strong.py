import numpy as np,subprocess,json,glob
from study import mesh,Ref,Native,cor_table,native_eval,jac,cofactor_norm,geomnormal,unit
from controls import poses
def side_recalc(P,F):
 # Preserve authored side-rim smoothing separate from end-cap centers.
 X=P[F];A=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]);N=np.zeros_like(P);side=np.all(F<len(P)-2,axis=1)
 for i in range(3):np.add.at(N,F[side,i],A[side])
 for i in [-2,-1]:N[i]=A[(F==len(P)+i).any(1)].sum(0)
 return unit(N)
for k in ['elbow','shoulder','twist']:
 P,N,F,S=mesh(k);COR=cor_table(k);D={}
 for fn in sorted([f for f in glob.glob(k+'.*.npz')if f.count('.')==2]):
  z=int(fn.split('.')[1]);d=np.load(fn);r=Ref(k,*poses[k][z]);nat=Native(r);out={'ref':(d['refP'],d['refN']),'chain_volume':(d['chain_volumeP'],d['chain_volumeN'])}
  for m,ideal in [('lbs','lbs_ideal'),('dqs_native','dqs_ideal'),('cor','cor')]:
   f=lambda X,m=ideal:native_eval(nat,X,m,COR(X[:,2]+.5)if m=='cor'else None)[0]
   dd=cofactor_norm(jac(f,P),N);out[m+'_differential']=(d[m+'P'],dd);out[m+'_side_recalc']=(d[m+'P'],side_recalc(d[m+'P'],F))
  D[z]=out
 for angle in [0,.85,1.75]:
  frames=[]
  for z,d in D.items():
   R=d['ref'][0];center=R.mean(0);eye=center+np.array([1.55*np.cos(angle),1.55*np.sin(angle),.35]);Z=unit(center-eye);X=unit(np.cross(Z,[0,0,1]));Y=np.cross(X,Z);B=np.stack([X,Y,Z],1);fn=f'{k}.{z}.strong{angle}.txt';frames.append(fn)
   with open(fn,'w')as f:
    f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
    for m,(p,n)in d.items():
     f.write(f'{m} {len(p)} {len(F)}\n');np.savetxt(f,np.concatenate([p,n],1),fmt='%.12g');np.savetxt(f,F[:,[0,2,1]],fmt='%d')
  with open(k+f'.cam{angle}.strong_raster.log','w')as f:subprocess.run(['./raster',*frames],stdout=f,check=True)


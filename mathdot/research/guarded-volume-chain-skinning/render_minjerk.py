import numpy as np,subprocess,glob
from study import unit,mesh
for k in ['elbow','shoulder','twist']:
 for a in [0,.85,1.75]:
  frames=[]
  for p in sorted([f for f in glob.glob(k+'.*.npz')if f.count('.')==2]):
   z=int(p.split('.')[1]);d=np.load(p);m=np.load(f'{k}.{z}.minjerk.npz');P=d['refP'];F=d['F'];center=P.mean(0);eye=center+np.array([1.55*np.cos(a),1.55*np.sin(a),.35]);Z=unit(center-eye);X=unit(np.cross(Z,[0,0,1]));Y=np.cross(X,Z);B=np.stack([X,Y,Z],1);fn=f'{k}.{z}.minjerk.cam{a}.txt';frames.append(fn)
   with open(fn,'w')as f:
    f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
    for lab,pp,nn in [('ref',P,d['refN']),('chain_C2',d['chain_volumeP'],d['chain_volumeN']),('chain_C3_minjerk',m['P'],m['N']),('native_DQ',d['dqs_nativeP'],d['dqs_nativeN']),('CoR',d['corP'],d['corN'])]:
     f.write(f'{lab} {len(pp)} {len(F)}\n');np.savetxt(f,np.concatenate([pp,nn],1),fmt='%.12g');np.savetxt(f,F[:,[0,2,1]],fmt='%d')
  with open(k+f'.cam{a}.minjerk.raster.log','w')as f:subprocess.run(['./raster',*frames],stdout=f,check=True)


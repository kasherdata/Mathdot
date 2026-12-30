import numpy as np,subprocess,json,glob
from study import geomnormal,unit
for k in ['elbow','shoulder','twist']:
 files=[];poses=sorted([f for f in glob.glob(k+'.*.npz')if f.count('.')==2])
 for a in [0,.85,1.75]:
  frames=[]
  for p in poses:
   d=np.load(p);R=d['refP'];F=d['F'];center=R.mean(0);eye=center+np.array([1.55*np.cos(a),1.55*np.sin(a),.35]);Z=unit(center-eye);X=unit(np.cross(Z,[0,0,1]));Y=np.cross(X,Z);B=np.stack([X,Y,Z],1)
   fn=p.replace('.npz',f'.cam{a}.txt');frames.append(fn)
   with open(fn,'w')as f:
    f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
    methods=['ref','lbs','lbs_ideal','dqs_native','dqs_ideal','cor','chain_uncorrected','chain_volume','guarded']
    for m in methods:
     if m+'P' not in d:continue
     P=d[m+'P'];N=d[m+'N'];f.write(f'{m} {len(P)} {len(F)}\n');np.savetxt(f,np.concatenate([P,N],1),fmt='%.12g');np.savetxt(f,F[:,[0,2,1]],fmt='%d')
     # Strong actual posed-area normal recreation control, same positions as native baseline.
     if m in ['lbs','dqs_native','cor']:
      m+='g';N=geomnormal(P,F);f.write(f'{m} {len(P)} {len(F)}\n');np.savetxt(f,np.concatenate([P,N],1),fmt='%.12g');np.savetxt(f,F[:,[0,2,1]],fmt='%d')
   files.append(fn)
  # Fixed camera per animation sequence. Angles separate; motion reference independent.
  with open(k+f'.cam{a}.raster.log','w')as f:subprocess.run(['./raster',*frames],stdout=f,check=True)


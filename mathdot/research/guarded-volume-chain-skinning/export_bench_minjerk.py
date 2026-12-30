import numpy as np,struct
from study import Ref,Native,weights,cor_table
for k,z,amp,tw in [('elbow',3,1.35,4.5),('shoulder',4,1.45,3),('twist',5,2.6,7.5)]:
 d=np.load(f'{k}.{z}.minjerk.table.npz');P=d['P'];N=d['N'];s=P[:,2].astype(float)+.5;# reconstruct original authored axial weights before fp32 position round.
 from study import mesh
 _,_,_,S=mesh(k);W=weights(S);I=np.argsort(-W,axis=1)[:,:4];w=np.take_along_axis(W,I,1);assert np.max(abs(w.sum(1)-1))<1e-12
 # Native shader order original ascending bone ID; reorder paired arrays.
 order=np.argsort(I,axis=1);I=np.take_along_axis(I,order,1);w=np.take_along_axis(w,order,1)
 native=Native(Ref(k,amp,tw));C=cor_table(k)(S)
 a=np.load(f'{k}.{z}.npz')
 with open(k+'.minjerk.bench.bin','wb')as f:
  f.write(struct.pack('<III',len(P),len(d['T']),len(native.R)))
  for q,t in [(P,'<f4'),(N,'<f4'),(d['I'],'<u2'),(I,'<u2'),(np.floor(w*65535),'<u2'),(C,'<f4'),(d['T'],'<f4'),(native.R,'<f4'),(native.t,'<f4'),(native.q,'<f4'),(native.d,'<f4'),(d['refP'],'<f4'),(d['refN'],'<f4'),(a['lbsP'],'<f4'),(a['lbsN'],'<f4'),(a['dqs_nativeP'],'<f4'),(a['dqs_nativeN'],'<f4')]:f.write(np.asarray(q,dtype=t).tobytes())


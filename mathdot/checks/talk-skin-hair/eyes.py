# eyes.py out ref test... : crops of both eyes beside each other, and score
import sys
from lib import *
B=(slice(459,556),slice(980,1199))
from scipy.ndimage import binary_erosion
m=np.load('masks.npz')['eye'][B]; R=exr('out/'+sys.argv[2]+'.exr')[B]
O=[]
for n in sys.argv[3:]+[sys.argv[2]]:
    x=exr('out/'+n+'.exr')[B]*(1 if n[0] in 'ec' else 10); X,Y=tone(x).astype('f'),tone(R).astype('f'); d=np.abs(X-Y).max(-1)[m]
    white=m&(R.max(-1)/np.maximum(R.min(-1),1e-4)<1.6)&(R.mean(-1)>.12*np.percentile(R[m],95))
    print('%-14s eyes %5.1f %5.1f%%  mean ratio %s'%(n,d.mean(),100*(d>20).mean(),np.round(x[m].mean(0)/R[m].mean(0),2))); O.append(tone(x))
a=np.concatenate(O,1); Image.fromarray(a).resize((a.shape[1]*3,a.shape[0]*3),3).save(sys.argv[1])

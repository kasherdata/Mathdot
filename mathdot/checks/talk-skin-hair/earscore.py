import sys
from lib import *
B=(slice(100,430),slice(380,640))
for k in 'dl':
    for ref in('c1','c2'):
        R=exr(f'out/rc_{k}{ref[1]}.exr')[B]; N=exr(f'out/rd_none.exr')[B]; m=(R.max(-1)/np.maximum(R.min(-1),1e-5)>1.35)
        print(k,ref,end=' ')
        for n in sys.argv[1:]:
            x=exr(f'out/r{k}_{n}.exr')[B]*10; d=np.abs(tone(x).astype('f')-tone(R).astype('f')).max(-1)
            dark=m&(R[...,1]<np.percentile(R[m][:,1],25)); print('| %s %.1f folds %.1f ratio %.2f'%(n,d[m].mean(),d[dark].mean(),x[dark].mean()/R[dark].mean()),end=' ')
        print()

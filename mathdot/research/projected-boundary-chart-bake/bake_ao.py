import numpy as np
from scipy.ndimage import distance_transform_edt
from chart import cross2
for k in ['carved','torus','lobes']:
 AO=np.fromfile(k+'.ao',dtype='<f4')
 for R in [8,16,32]:
  q=np.load(f'{k}.{R}.charts.npz',allow_pickle=True);C=q['charts']
  for c in C:
   if 'tex'not in c:continue
   S=c['s'];p=c['p'];bounds=c['bounds'];a=(p[:,:2]-bounds[0])/(bounds[1]-bounds[0])*R-.5;im=np.zeros((R,R));valid=np.zeros((R,R),bool)
   for t in S:
    x,b,d=a[t];det=cross2(b-x,d-x)
    if abs(det)<1e-20:continue
    x0,y0=np.maximum(np.ceil(a[t].min(0)).astype(int),0);x1,y1=np.minimum(np.floor(a[t].max(0)).astype(int),R-1)
    if x1<x0 or y1<y0:continue
    X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1));xy=np.stack([X,Y],-1);u=cross2(xy-x,d-x)/det;v=cross2(b-x,xy-x)/det;w=1-u-v;m=np.minimum(np.minimum(u,v),w)>=-1e-10
    Q=np.stack([w,u,v],-1);im[Y[m],X[m]]=Q[m]@AO[t];valid[Y[m],X[m]]=True
   assert np.array_equal(valid,c['tex'][:,:,4]>0)
   ind=distance_transform_edt(~valid,return_distances=False,return_indices=True);im=im[ind[0],ind[1]]
   c['tex']=np.concatenate([c['tex'],np.rint(np.clip(im,0,1)*255).astype(np.uint8)[...,None]],-1)
  np.savez(f'{k}.{R}.chartsao.npz',P=q['P'],N=q['N'],F=q['F'],charts=C)


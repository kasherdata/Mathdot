import numpy as np,json,struct
from scipy.ndimage import distance_transform_edt
from chart import boundary,project,simple,cross2
from generate import unit
def packgrid(p,N,S,R):
 bounds=np.stack([p[np.unique(S),:2].min(0),p[np.unique(S),:2].max(0)])
 zlo=p[np.unique(S),2].min();zhi=p[np.unique(S),2].max()
 q=(p[:,:2]-bounds[0])/(bounds[1]-bounds[0])*R-.5
 im=np.zeros((R,R,4));valid=np.zeros((R,R),bool)
 for t in S:
  a,b,c=q[t];det=cross2(b-a,c-a)
  if abs(det)<1e-20:continue
  x0,y0=np.maximum(np.ceil(q[t].min(0)).astype(int),0);x1,y1=np.minimum(np.floor(q[t].max(0)).astype(int),R-1)
  if x1<x0 or y1<y0:continue
  X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1));xy=np.stack([X,Y],-1);u=cross2(xy-a,c-a)/det;v=cross2(b-a,xy-a)/det;w=1-u-v
  m=(np.minimum(np.minimum(u,v),w)>=-1e-10)
  Q=np.stack([w,u,v],-1)
  im[Y[m],X[m],:3]=unit(Q[m]@N[t]);im[Y[m],X[m],3]=Q[m]@p[t,2];valid[Y[m],X[m]]=True
 if not valid.any():return None
 # normal/height texture with conservative authored-domain mask; pad for normal map filtering only.
 ind=distance_transform_edt(~valid,return_distances=False,return_indices=True)
 im=im[ind[0],ind[1]]
 # oct signed normal encode 2x8 bit and 16 bit height. mask extra 8 bit.
 a=im[:,:,:3];a=a/np.abs(a).sum(-1,keepdims=True);xy=a[:,:,:2].copy();m=a[:,:,2]<0;xy[m]=(1-np.abs(xy[m,::-1]))*np.where(xy[m]>=0,1,-1)
 oct=np.rint(np.clip(xy*.5+.5,0,1)*255).astype(np.uint8)
 qz=np.rint(np.clip((im[:,:,3]-zlo)/max(zhi-zlo,1e-20),0,1)*65535).astype('<u2')
 tex=np.empty((R,R,5),np.uint8);tex[:,:,:2]=oct;tex[:,:,2:4]=qz.view(np.uint8).reshape(R,R,2);tex[:,:,4]=valid*255
 return bounds,zlo,zhi,tex
def build(k,R):
 d=np.load(k+'.npz');P,N,F=d['P'],d['N'],d['F'];H=json.load(open(k+'.hierarchy.json'));L=json.load(open(k+'.leaves.json'))
 src=[];selected=[]
 def add(s,t):
  if len(t)>=.9*len(s):return None
  b=boundary(s);c=boundary(t)
  if b is None or c is None or set(zip(b,np.roll(b,-1)))!=set(zip(c,np.roll(c,-1))):return None
  pp=project(P,s,t,b)
  if pp is None:return None
  p,B,o=pp;g=packgrid(p,N,s,R)
  if g is None:return None
  bounds,zlo,zhi,tex=g
  return dict(s=s,t=t,B=B,o=o,b=b,p=p,bounds=bounds,zlo=zlo,zhi=zhi,tex=tex)
 for j,n in enumerate(H['nodes']):
  t=np.array(n['tri']).reshape(-1,3);s=np.concatenate([src[i]for i in n['children']])if n['children']else t;src.append(s)
 def visit(j):
  n=H['nodes'][j];s=src[j];t=np.array(n['tri']).reshape(-1,3)
  if not n['children']:t=np.array(L[j]['tri']).reshape(-1,3)
  q=add(s,t)
  if q is not None:selected.append(q)
  elif n['children']:
   for x in n['children']:visit(x)
  else:selected.append(dict(s=s,t=s))
 visit(H['root'])
 assert sum(len(c['s'])for c in selected)==len(F)
 # no changed boundary in each chart, and exact partition of original.
 def key(t):
  q=np.sort(t,axis=1);return q[np.lexsort((q[:,2],q[:,1],q[:,0]))]
 assert np.array_equal(key(np.concatenate([c['s']for c in selected])),key(F))
 np.savez(f'{k}.{R}.charts.npz',P=P,N=N,F=F,charts=np.array(selected,dtype=object))
 print(k,R,'charts',len(selected),'eligible',sum('tex'in c for c in selected),'tris',len(F),sum(len(c['t'])for c in selected),'texture',sum(c['tex'].nbytes for c in selected if 'tex'in c))
if __name__=='__main__':
 for k in ['carved','torus','lobes']:
  for R in [8,16,32]:build(k,R)


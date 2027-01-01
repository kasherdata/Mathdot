import numpy as np,json
from scipy.spatial.transform import Rotation
from pathlib import Path
rng=np.random.default_rng(0x21e4ac71)
def unit():
 a=rng.normal(size=3);return a/np.linalg.norm(a)
def grid(xvals,yvals,zoffset):
 x,y=np.meshgrid(xvals,yvals,indexing='xy')
 z=.025*np.sin(np.pi*x)*np.cos(np.pi*y)+zoffset
 p=np.stack([.3*(x-.5),.22*(y-.5),z],-1).reshape(-1,3)
 nx=len(xvals);ny=len(yvals);ids=[]
 for j in range(ny-1):
  for i in range(nx-1):
   a=j*nx+i;ids.extend([a,a+1,a+nx,a+1,a+nx+1,a+nx])
 return p,x.ravel(),y.ravel(),np.array(ids)
def quant(w):
 q=np.floor(w*65535).astype(int)
 for i in np.argsort(-(w*65535-q))[:65535-q.sum()]:q[i]+=1
 return q
rows=[]
for f in range(7):
 for seed in range(3):
  labels=[];links=[]
  if f==2:
   p0,x0,y0,i0=grid(np.linspace(0,1,12),np.linspace(0,1,12),0)
   p1,x1,y1,i1=grid(np.linspace(0,1,12),np.linspace(0,1,12),.002)
   p=np.vstack([p0,p1]);x=np.r_[x0,x1];y=np.r_[y0,y1];ind=np.r_[i0,i1+len(p0)];labels=np.r_[np.zeros(len(p0),int),np.ones(len(p1),int)]
  elif f==6:
   p0,x0,y0,i0=grid(np.linspace(0,.5,7),np.linspace(0,1,12),0)
   p1,x1,y1,i1=grid(np.linspace(.5,1,7),np.linspace(0,1,12),0)
   p=np.vstack([p0,p1]);x=np.r_[x0,x1];y=np.r_[y0,y1];ind=np.r_[i0,i1+len(p0)];labels=np.zeros(len(p),int)
   links=[[j*7+6,len(p0)+j*7] for j in range(12)] # explicit paired weld identity, not proximity inference
  else:
   p,x,y,ind=grid(np.linspace(0,1,12),np.linspace(0,1,12),0);labels=(x>=.5).astype(int) if f==1 else np.zeros(len(p),int)
  centers=np.linspace(0,1,4)
  w=np.exp(-((x[:,None]-centers[None,:])/.23)**2)
  w*=1+.1*np.sin(2*np.pi*y[:,None]+np.arange(4));w/=w.sum(1,keepdims=True)
  if f==1:
   w[:]=.025;w[labels==0,0]=.925;w[labels==1,3]=.925
  if f==2:
   w[labels==0]=w[labels==0]*np.array([1,1,.0,.0]);w[labels==1]=w[labels==1]*np.array([0,0,1,1]);w/=w.sum(1,keepdims=True)
  if f==5:
   checker=(np.floor(x*11+.01).astype(int)+np.floor(y*11+.01).astype(int))%2
   w[:]=.025;w[checker==0,1]=.925;w[checker==1,2]=.925
  q=np.array([quant(v) for v in w])
  noise_sigma=np.full(len(p),.004)
  if f==3:noise_sigma=np.where((x>.35)&(x<.7),.012,.001)
  # Known synthetic confidence ratio capped; not auto-estimated from heldout.
  conf=np.clip((.004/noise_sigma)**2,.1,16.)
  noise=np.zeros((9,len(p),3));noise[:4]=rng.normal(size=(4,len(p),3))*noise_sigma[None,:,None]
  piv=np.column_stack([np.linspace(-.12,.12,4),np.zeros(4),np.zeros(4)])
  axes=np.array([unit() for _ in range(4)]);rots=[];trs=[]
  for j in range(9):
   r=np.array([Rotation.from_rotvec(ax*np.deg2rad(rng.uniform(-90,90))).as_matrix() for ax in axes])
   t=piv-np.einsum('bij,bj->bi',r,piv)+rng.normal(scale=.01,size=(4,3))
   if f==4 and j<4:r[1]=r[0];t[1]=t[0]
   rots.append(r.tolist());trs.append(t.tolist())
  rows.append({'family':f,'seed':seed,'vertices':p.tolist(),'indices':ind.tolist(),'labels':labels.tolist(),'links':links,'q':q.tolist(),'confidence':conf.tolist(),'noise':noise.tolist(),'rot':rots,'trans':trs})
Path('fixture.json').write_text(json.dumps({'rows':rows},separators=(',',':')))

import numpy as np, json
from witness import *
def phase(N=128):
 y,x=np.mgrid[:N,:N];u=(x+.5)/N;v=(y+.5)/N
 t=np.sin(2*np.pi*(27*u+3*np.sin(2*np.pi*4*v)));s=np.cos(2*np.pi*(27*u+3*np.sin(2*np.pi*4*v)));a=.5+.5*t
 rgb=np.stack((.12+.68*a,.2+.5*a,.16+.6*a),-1);nx=.35*s;ny=.2*s;rough=.8-.6*(.5+.5*np.sin(2*np.pi*(27*u+3*np.sin(2*np.pi*4*v))+np.pi/3));alpha=np.ones_like(a)
 return np.rint(np.clip(np.concatenate((rgb,(nx[...,None]+1)*.5,(ny[...,None]+1)*.5,rough[...,None],alpha[...,None]),-1),0,1)*255).astype(np.uint8).astype(float)/255
def oracle(a,sz,rank,bits,mode):
 h=len(a);s=min(h,sz);out=np.empty_like(a);B=0
 for y in range(0,h,s):
  for x in range(0,h,s):
   X=a[y:y+s,x:x+s].reshape(-1,7);k=min(len(X),(1<<bits)-1)
   if mode=='pca':
    mu=X.mean(0);_,_,V=np.linalg.svd((X-mu)*W,full_matrices=False);R=V[:rank]
    q=np.clip(mu+(((X-mu)*W)@R.T)@R/W,0,1)
   elif mode=='vq':
    # deterministic farthest-first k-means initialization, quantized 7-byte palette entries
    C=[X.mean(0)]
    for i in range(1,k):
     e=(((X[:,None,:]-np.array(C)[None,:,:])*W)**2).sum(-1).min(-1);C.append(X[e.argmax()])
    C=np.array(C)
    for j in range(12):
     C=np.rint(np.clip(C,0,1)*255)/255
     ix=(((X[:,None,:]-C[None,:,:])*W)**2).sum(-1).argmin(-1)
     for i in range(k):
      if np.any(ix==i):C[i]=X[ix==i].mean(0)
    C=np.rint(np.clip(C,0,1)*255)/255
    ix=(((X[:,None,:]-C[None,:,:])*W)**2).sum(-1).argmin(-1);q=C[ix]
    # 7*k bytes padded to word, fixed index count rounded to word, even for mip tail
    B+=((7*k+3)//4)*4+((s*s*bits+31)//32)*4
   out[y:y+s,x:x+s]=q.reshape(s,s,7)
 return out,B
def run():
 D={}
 for kind in ['correlated','wood','weave','stone','leaf','painted-metal','independent','phase-shifted']:
  a=phase() if kind=='phase-shifted' else make(kind)
  m=chain(a); uv=rng.random((4096,2));lod=rng.uniform(0,4,4096);tar=trilinear(m,uv,lod);V={}
  for r in [1,2]:
   q,_=oracle(a,16,r,4,'pca');V['ideal_continuous_pca'+str(r)]={'point':stats(a,q)}
  for size in [8,16]:
   items=[oracle(A,size,1,4,'vq') for A in m]
   V[f'vq{size}-4bit']={'bytes':sum(x[1] for x in items),'point':stats(a,items[0][0]),'trilinear':stats(tar,trilinear([x[0] for x in items],uv,lod))}
  if kind=='phase-shifted':
   for name,items,shift in [('bc-full',[bc(A) for A in m],0),('bc-half',[bc(A) for A in m[1:]],1),('rank1',[codec(A,16,1,4) for A in m],0),('rank2',[codec(A,8,2,4) for A in m],0)]:
    c=[x[0] for x in items];f=c[0] if not shift else sample(c[0],((np.indices((128,128))[[1,0]].transpose(1,2,0)+.5)/128).reshape(-1,2)).reshape(128,128,7)
    V[name]={'bytes':sum(x[1] for x in items),'point':stats(a,f),'trilinear':stats(tar,trilinear(c,uv,np.maximum(lod-shift,0)))}
  D[kind]=V;print(kind,[(k,round(v['point']['shaded_rmse'],4),round(v['point']['normal_mean_deg'],2)) for k,v in V.items()],flush=True)
 print('RESULTS='+json.dumps(D))
run()

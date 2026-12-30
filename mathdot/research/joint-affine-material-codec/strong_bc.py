import numpy as np, io,json,struct
from PIL import Image
from witness import *
def bc4_block(v):
 # Endpoint search on a deterministic, broad candidate set, both modes.
 v=np.rint(v*255).astype(np.int16).reshape(-1)
 lo=int(v.min());hi=int(v.max())
 ep=np.unique(np.clip(np.concatenate((np.unique(v), np.arange(lo-8,lo+9),np.arange(hi-8,hi+9),[0,255])),0,255))
 a,b=np.meshgrid(ep,ep,indexing='ij');a=a.ravel();b=b.ravel()
 P=np.empty((len(a),8));P[:,0]=a;P[:,1]=b
 for k in range(2,8):
  P[:,k]=np.where(a>b, ((8-k)*a+(k-1)*b)/7, ((6-k)*a+(k-1)*b)/5 if k<6 else (0 if k==6 else 255))
 # arithmetic decoded palette UNORM8 differs across hardware; encode valid BC4 then use actual Pillow decode
 E=((v[None,:,None]-P[:,None,:])**2);ind=E.argmin(-1);err=E.min(-1).sum(-1);i=err.argmin()
 code=sum(int(x)<<(3*j) for j,x in enumerate(ind[i]));return bytes((int(a[i]),int(b[i])))+code.to_bytes(6,'little')
def pack565(v):
 q=np.rint(np.clip(v,0,1)*np.array([31,63,31])).astype(int);return int(q[0]*2048+q[1]*32+q[2])
def rgb565(a):
 return np.array([(a>>11)&31,(a>>5)&63,a&31])/np.array([31,63,31])
def bc1_block(v):
 X=v.reshape(16,3);m=X.mean(0);_,_,V=np.linalg.svd(X-m,full_matrices=False);t=(X-m)@V[0]
 seeds=[(X[t.argmax()],X[t.argmin()]),(X.max(0),X.min(0))]
 qset=set()
 for hi,lo in seeds:
  for j in range(4):
   e0,e1=sorted((pack565(hi),pack565(lo)),reverse=True)
   if e0==e1:e0=min(65535,e0+1);e1=max(0,e0-1)
   c0,c1=rgb565(e0),rgb565(e1);P=np.array([c0,c1,(2*c0+c1)/3,(c0+2*c1)/3])
   idx=((X[:,None,:]-P[None,:,:])**2).sum(-1).argmin(-1)
   weights=np.array([1,0,2/3,1/3])[idx]
   C=np.linalg.lstsq(np.column_stack((weights,1-weights)),X,rcond=None)[0];hi,lo=C
   for e in [e0,e1]:
    qset.add(e); cr=(e>>11)&31;cg=(e>>5)&63;cb=e&31
    for dr,dg,db in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]:
     qset.add(int(np.clip(cr+dr,0,31)*2048+np.clip(cg+dg,0,63)*32+np.clip(cb+db,0,31)))
 ep=np.array(sorted(qset));a,b=np.meshgrid(ep,ep,indexing='ij');sel=a>b;a=a[sel];b=b[sel]
 if not len(a):a=np.array([1]);b=np.array([0])
 c0=np.array([rgb565(e) for e in a]);c1=np.array([rgb565(e) for e in b]);P=np.stack((c0,c1,(2*c0+c1)/3,(c0+2*c1)/3),1)
 E=((X[None,:,None,:]-P[:,None,:,:])**2).sum(-1);ind=E.argmin(-1);err=E.min(-1).sum(-1);i=err.argmin()
 code=sum(int(x)<<(2*j) for j,x in enumerate(ind[i]));return struct.pack('<HHI',int(a[i]),int(b[i]),code)
def opt_bc(a):
 h,w,_=a.shape;p=max(4,h);im=np.pad(a,((0,p-h),(0,p-w),(0,0)),mode='edge');v=np.rint(im*255).astype(np.uint8)
 def buf(v,fmt):
  b=io.BytesIO();Image.fromarray(v).save(b,format='DDS',pixel_format=fmt);return b.getvalue()
 c0=buf(v[:,:,[0,1,2,6]],'DXT5');n0=buf(v[:,:,[3,4,4]],'BC5');r0=buf(v[:,:,[5,5,5]],'BC5')
 c=bytearray(c0[:128]);n=bytearray(n0[:148]);r=bytearray(r0[:148])
 for y in range(0,p,4):
  for x in range(0,p,4):
   T=im[y:y+4,x:x+4];c.extend(bc4_block(T[:,:,6])+bc1_block(T[:,:,:3]));n.extend(bc4_block(T[:,:,3])+bc4_block(T[:,:,4]));q=bc4_block(T[:,:,5]);r.extend(q+q)
 def decode(d):return np.asarray(Image.open(io.BytesIO(d))).astype(float)/255
 new=np.concatenate((decode(c)[:,:,:3],decode(n)[:,:,:2],decode(r)[:,:,0:1],decode(c)[:,:,3:4]),-1)
 old,nb=bc(a);old=np.pad(old,((0,p-h),(0,p-w),(0,0)),mode='edge')
 # best of two valid encodings per BC subblock, using actual decoded error
 out=old.copy()
 for y in range(0,p,4):
  for x in range(0,p,4):
   T=im[y:y+4,x:x+4];O=old[y:y+4,x:x+4];N=new[y:y+4,x:x+4]
   for g in [[0,1,2],[3],[4],[5],[6]]:
    if np.sum((T[:,:,g]-N[:,:,g])**2)<np.sum((T[:,:,g]-O[:,:,g])**2):out[y:y+4,x:x+4,g]=N[:,:,g]
 return out[:h,:w],nb
if __name__=='__main__':
 out={}
 for kind in ['correlated','wood','weave','stone','leaf','painted-metal','independent']:
  M=chain(make(kind));uv=rng.random((4096,2));lod=rng.uniform(0,4,len(uv));target=trilinear(M,uv,lod)
  # Reconstruct same test point ordering as witness. Both generators use rng only for independent.
  methods={'bc-opt-full':[opt_bc(a) for a in M],'bc-opt-half':[opt_bc(a) for a in M[1:]]}
  stats_out={}
  for name,items in methods.items():
   mc=[x[0] for x in items];shifted=1 if name=='bc-opt-half' else 0
   full=mc[0] if not shifted else sample(mc[0],((np.indices((128,128))[[1,0]].transpose(1,2,0)+.5)/128).reshape(-1,2)).reshape(128,128,7)
   p=trilinear(mc,uv,np.maximum(lod-shifted,0))
   stats_out[name]={'bytes':sum(x[1] for x in items),'bpt_base':items[0][1]*8/(len(mc[0])**2),'point':stats(M[0],full),'trilinear':stats(target,p)}
  out[kind]=stats_out
  print(kind,[(k,round(v['point']['shaded_rmse'],4),round(v['point']['normal_mean_deg'],2)) for k,v in stats_out.items()],flush=True)
 print('RESULTS='+json.dumps(out))

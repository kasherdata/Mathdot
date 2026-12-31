import numpy as np,json,sys,os,hashlib
from normal_study import *
for k in ("ornate","ornate_chip"):
 u,v,B,D,P,F,ob=source(k);ref,_=geomnormal(P,F);qv,I,sc=qs(D,16)
 q16=(I&65535).astype('<u2')
 uv=np.stack([u,v],-1).astype(np.float32)
 base=np.concatenate([(uv-.5)*np.array([W,H],np.float32),np.zeros((M,M,1),np.float32)],-1)
 y=(I.astype(np.float32)/np.float32(32767))*sc.astype(np.float32);V=(base+y).astype(float);nn,_=geomnormal(V,F)
 z=oct_encode(nn);q0=np.rint((z*.5+.5)*255).astype(np.int32)
 qref=np.rint((oct_encode(ref)*.5+.5)*255).astype(np.int32)
 score=np.full(M*M,-np.inf);Q=q0.copy();N0=np.zeros_like(nn)
 for origin in [q0,qref]:
  for i,j in [(0,0),(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]:
   q=np.clip(origin+[i,j],0,255);z=q.astype(np.float32)/255*2-1;a=oct_decode(z)
   s=np.minimum(np.sum(a*nn,axis=-1),np.sum(a*ref,axis=-1));ok=s>score
   Q[ok]=q[ok];N0[ok]=a[ok];score[ok]=s[ok]
 packed=np.c_[q16.reshape(-1,3),(Q[:,0]|(Q[:,1]<<8)).astype(np.uint16)].astype('<u2')
 b=packed.tobytes();open(os.path.join(OUT,k+'.ordinary.rgba16'),'wb').write(b)
 row=dict(kind=k,method='ordinary_rgba16_one_fetch',texture_bytes=len(b),scale=sc.tolist(),position=metrics(P,V,F),normal=summary(ref,nn,N0),sha256=hashlib.sha256(b).hexdigest())
 json.dump(row,open(os.path.join(OUT,k+'.ordinary.json'),'w'));print(json.dumps(row),flush=True)

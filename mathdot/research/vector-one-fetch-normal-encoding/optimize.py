import numpy as np,json,sys,os
from normal_study import *
# Strong nearest-code refinement on the same chart/metadata: no extra runtime cost.
def run(k):
 u,v,h,P,V,F,ob,c,code,meta,rb=packed_input(k);ref,_=geomnormal(P,F);n,_=geomnormal(V,F);R=basis([ob[0],ob[1],1])
 best={}
 for typ in ['oct','hemioct','lambert','stereo']:
  r=R if typ!='oct' else np.eye(3,dtype=np.float32)
  for T0 in [0,4,8,16,32]:
   T=(M+T0-1)//T0 if T0 else 1
   ids=(((np.indices((M,M))[0]//T0)*T+(np.indices((M,M))[1]//T0)).ravel() if T0 else np.zeros(M*M,np.int32))
   z=chart_encode(n,r,typ).astype(np.float32);lo=np.full((T*T,2),np.inf,np.float32);hi=np.full((T*T,2),-np.inf,np.float32)
   np.minimum.at(lo,ids,z);np.maximum.at(hi,ids,z);hi=np.maximum(hi,np.nextafter(lo,np.full_like(lo,np.float32(np.inf))))
   ql=lo[ids];span=hi[ids]-ql
   for bits in ([14,20] if k=='ornate' else [12]):
    for bu in range(max(4,bits-12),min(12,bits-4)+1):
     bv=bits-bu;qmax=np.array([(1<<bu)-1,(1<<bv)-1],np.float32)
     q0=np.rint((z-ql)/span*qmax).astype(np.int32);qref=np.rint(np.clip((chart_encode(ref,r,typ).astype(np.float32)-ql)/span*qmax,0,qmax)).astype(np.int32)
     q0=np.clip(q0,0,qmax).astype(np.int32);qref=np.clip(qref,0,qmax).astype(np.int32)
     score=np.full(M*M,-np.inf);Q=q0.copy();N0=np.zeros_like(n)
     # search both represented and source-nearest neighborhoods, select minimax angular discrepancy
     for origin in [q0,qref]:
      for i,j in [(0,0),(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]:
       q=np.clip(origin+np.array([i,j],np.int32),0,qmax).astype(np.int32)
       zz=q.astype(np.float32)/qmax*span+ql;nn=chart_decode(zz,r,typ)
       a=np.sum(ref*nn,axis=-1);b=np.sum(n*nn,axis=-1);s=np.minimum(a,b)
       good=s>score;Q[good]=q[good];N0[good]=nn[good];score[good]=s[good]
     row=dict(kind=k,method=typ,B=T0,T=T,total=bits,bu=bu,bv=bv,metadata_bytes=T*T*16+48,**summary(ref,n,N0),minimax_max=float(np.degrees(np.arccos(np.clip(score.min(),-1,1)))))
     print(json.dumps(row),flush=True)
     key=(bits,T0)
     if key not in best or row['minimax_max']<best[key][0]['minimax_max']:best[key]=(row,Q,np.c_[lo,hi],r)
 for (bits,B),(row,Q,bd,r) in best.items():
  print(json.dumps(dict(**row,best=True)),flush=True)
  v=code.ravel().astype(np.uint32)|(Q[:,0].astype(np.uint32)<<(12+2*rb))|(Q[:,1].astype(np.uint32)<<(12+2*rb+row['bu']))
  v.astype('<u4').tofile(os.path.join(OUT,k+'.optimized'+str(B)+'.'+str(bits)+'.rgba8'))
  with open(os.path.join(OUT,k+'.optimized'+str(B)+'.'+str(bits)+'.json'),'w')as f:json.dump(dict(row=row,bounds=bd.tolist(),basis=r.tolist(),meta=meta.tolist()),f)
if __name__=='__main__':
 for k in ('ornate','ornate_chip'):run(k)

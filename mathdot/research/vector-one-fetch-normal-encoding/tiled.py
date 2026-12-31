import numpy as np,json,sys,os
from normal_study import *
def run(k):
 u,v,h,P,V,F,ob,c,code,meta,rb=packed_input(k);ref,_=geomnormal(P,F);n,_=geomnormal(V,F)
 R=basis([ob[0],ob[1],1]);a,b,d=effective_frame(u,v,h,c);den=np.sum(n*d,axis=-1);s=-np.stack([np.sum(n*a,axis=-1),np.sum(n*b,axis=-1)],-1)/den[:,None]
 best={};rows=[]
 for total in [10,12,14,16]:
  if total+12+2*rb>32:continue
  for B in [4,8,16,32,64]:
   T=(M+B-1)//B;tile_ids=((np.indices((M,M))[0]//B)*T+(np.indices((M,M))[1]//B)).ravel()
   for method in ['oct','hemioct','lambert','stereo','local_lambert','local_stereo','effective']:
    for bu in range(max(4,total-10),min(10,total-4)+1):
     bv=total-bu;typ=method.replace('local_','');bases=np.tile(R,(T*T,1,1));refusals=0
     if method=='oct':bases[:]=np.eye(3,dtype=np.float32)
     if method.startswith('local'):
      means=np.zeros((T*T,3));np.add.at(means,tile_ids,n)
      bases=np.stack([basis(m)for m in means]);r=bases[tile_ids]
      dot=np.einsum('ni,ni->n',n,r[:,:,2]);bad=np.unique(tile_ids[dot<=0]);bases[bad]=R;refusals=len(bad)
     r=bases[tile_ids];nn=np.einsum('ni,nij->nj',n,r)
     z=np.arcsinh(s/.3)if method=='effective' else chart_encode(nn,np.eye(3,dtype=np.float32),typ)
     z=z.astype(np.float32);lo=np.full((T*T,2),np.inf,np.float32);hi=np.full((T*T,2),-np.inf,np.float32)
     np.minimum.at(lo,tile_ids,z);np.maximum.at(hi,tile_ids,z);hi=np.maximum(hi,np.nextafter(lo,np.full_like(lo,np.float32(np.inf))))
     l=lo[tile_ids];a0=hi[tile_ids]-l;qmax=np.array([(1<<bu)-1,(1<<bv)-1],np.float32)
     Q=np.clip(np.rint((z-l)/a0*qmax),0,qmax).astype(np.uint32);x=Q.astype(np.float32)/qmax*a0+l
     if method=='effective':Z=derivative_decode(a,b,d,np.sinh(x)*.3)
     else:Z=unit(np.einsum('ni,nji->nj',chart_decode(x,np.eye(3,dtype=np.float32),typ),r))
     bounds=np.c_[lo,hi]
     row=dict(kind=k,method=method,B=B,T=T,total=total,bu=bu,bv=bv,axis_refusals=refusals,metadata_bytes=T*T*(64 if method.startswith('local') else 16),**summary(ref,n,Z))
     # Adjacent edge jump error across metadata tile boundaries: compare angle of baseline vs encoded neighboring normals.
     N0=n.reshape(M,M,3);Z0=Z.reshape(M,M,3);errors=[]
     for j in range(B,M,B):
      errors.extend(abs(angle(N0[j-1],N0[j])-angle(Z0[j-1],Z0[j])))
      errors.extend(abs(angle(N0[:,j-1],N0[:,j])-angle(Z0[:,j-1],Z0[:,j])))
     row['seam_neighbor_angle_delta_max']=float(max(errors));rows.append(row)
     # Store minima within storage tiers, prefer no extra basis arrays unless real error wins.
     key=(total,B)
     if key not in best or row['source_max']<best[key][0]['source_max']:best[key]=(row,Q,np.array(bounds,np.float32),np.array(bases,np.float32),Z)
 for row in rows:print(json.dumps(row),flush=True)
 for (total,B),(row,Q,bounds,bases,Z) in sorted(best.items()):
  print(json.dumps(dict(**row,best=True)),flush=True)
  q=code.ravel().astype(np.uint32)|(Q[:,0]<<(12+2*rb))|(Q[:,1]<<(12+2*rb+row['bu']))
  assert np.array_equal((q>>(12+2*rb))&((1<<row['bu'])-1),Q[:,0])
  assert np.array_equal(q>>(12+2*rb+row['bu']),Q[:,1])
  q.astype('<u4').tofile(os.path.join(OUT,k+'.tile'+str(B)+'.'+str(total)+'.rgba8'))
  with open(os.path.join(OUT,k+'.tile'+str(B)+'.'+str(total)+'.json'),'w')as f:json.dump(dict(row=row,bounds=bounds.tolist(),bases=bases.tolist(),meta=meta.tolist()),f)
if __name__=='__main__':
 for k in ['ornate','ornate_chip']:run(k)

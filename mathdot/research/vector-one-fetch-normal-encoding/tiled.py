import numpy as np,json,sys,os
from study import *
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
     bv=total-bu;Q=np.zeros((M*M,2),np.uint32);Z=np.zeros_like(n);bounds=[];bases=[];refusals=0
     for i in range(T*T):
      ix=np.flatnonzero(tile_ids==i);nn=n[ix];r=R
      if method.startswith('local'):
       r=basis(nn.mean(0))
       if (nn@r[:,2]).min()<=0:r=R;refusals+=1
      if method=='oct':r=np.eye(3,dtype=np.float32)
      typ=method.replace('local_','')
      z=np.arcsinh(s[ix]/.3)if method=='effective' else chart_encode(nn,r,typ)
      q,x,lo,hi=quant(z,bu,bv,True);Q[ix]=q
      Z[ix]=derivative_decode(a[ix],b[ix],d[ix],np.sinh(x)*.3)if method=='effective' else chart_decode(x,r,typ)
      bounds.append(np.r_[lo,hi]);bases.append(r)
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

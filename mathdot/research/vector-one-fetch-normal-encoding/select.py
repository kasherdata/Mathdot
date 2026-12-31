import numpy as np,json,sys,os,hashlib
from normal_study import *
def select(k):
 u,v,h,P,V,F,ob,c,code,meta,rb=packed_input(k);ref,_=geomnormal(P,F);n,_=geomnormal(V,F)
 # only original globally bounded shader chart choices, no independent local basis arrays
 candidates=[]
 for f in os.listdir(OUT):
  if not f.startswith(k+'.optimized')or not f.endswith('.json'):continue
  d0=json.load(open(os.path.join(OUT,f)));row=d0['row'];B=row['B'];T=row['T'];total=row['total']
  if total+12+2*rb>32 or row['metadata_bytes']>8300:continue
  q=np.fromfile(os.path.join(OUT,f.replace('.json','.rgba8')),dtype='<u4');assert q.size==M*M
  posbits=12+2*rb
  assert np.array_equal(q&((1<<posbits)-1),code.ravel())
  bu,bv=row['bu'],row['bv'];qmax=np.array([(1<<bu)-1,(1<<bv)-1],np.float32)
  xy=np.stack([(q>>posbits)&((1<<bu)-1),(q>>(posbits+bu))&((1<<bv)-1)],-1).astype(np.float32)/qmax
  tile_ids=(((np.indices((M,M))[0]//B)*T+(np.indices((M,M))[1]//B)).ravel() if B else np.zeros(M*M,np.int32))
  bounds=np.array(d0['bounds'],np.float32)[tile_ids]
  z=xy*(bounds[:,2:]-bounds[:,:2])+bounds[:,:2]
  R=np.array(d0['basis'],np.float32)
  a=chart_decode(z,R,row['method'])
  E=summary(ref,n,a)
  # Explicit same topology author and represented smooth normal limits.
  ok=E['source_max']<=2 and E['decoded_max']<=2
  row0=dict(**row,actual_decode=E,safe=bool(ok),texture_bytes=q.nbytes,filename=f)
  print(json.dumps(row0),flush=True)
  if ok:candidates.append((max(E['source_max'],E['decoded_max']),row['metadata_bytes'],d0,q,row0))
 if not candidates:
  print(json.dumps(dict(kind=k,method='select',safe=False,fallback='stored oct normals')),flush=True);return
 # Choose lowest maximum error subject to practical metadata budget; larger tex count identical.
 best=min(a[0] for a in candidates)
 z,mb,d0,q,row=min([a for a in candidates if a[0]<=best+.1],key=lambda a:(a[1],a[0]))
 b=q.astype('<u4').tobytes();d0['selected']=row;d0['sha256']=hashlib.sha256(b).hexdigest()
 open(os.path.join(OUT,k+'.fused.rgba8'),'wb').write(b);json.dump(d0,open(os.path.join(OUT,k+'.fused.json'),'w'))
 print(json.dumps(dict(kind=k,method='select',safe=True,selection=row,sha256=d0['sha256'])),flush=True)
if __name__=='__main__':
 for k in ('ornate','ornate_chip'):select(k)

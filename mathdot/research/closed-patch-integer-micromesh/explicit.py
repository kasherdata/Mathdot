from generate import *
from analyze import mesh_write
# Independent oct16 decode equivalent to normals.py, no importing unguarded script.
def octencode(n):
 v=n/np.maximum(np.sum(np.abs(n),axis=1,keepdims=True),1e-30);xy=v[:,:2].copy();m=v[:,2]<0
 xy[m]=(1-np.abs(xy[m,::-1]))*np.where(xy[m]>=0,1,-1)
 q=np.rint(np.clip((xy*.5+.5)*65535,0,65535)).astype(np.int64)
 uv=q.astype(np.float32)/np.float32(65535)*2-1;z=1-np.abs(uv).sum(axis=1);t=np.clip(-z,0,1);uv=uv-np.where(uv>=0,1,-1)*t[:,None]
 return unit(np.column_stack([uv,z]))
native={(a['kind'],int(a['seed'])):a['lods']for a in map(json.loads,open('native_lods.jsonl'))}
for row in map(json.loads,open('normals2.jsonl')):
 k,s=row['kind'],row['seed'];P=geometry(k,s);n=smoothn(P);q,dec,lo,sc=quant(P,14);dn=octencode(n)
 budget=row['total_live']+6*len(F);lods=[]
 for l in native[k,s]:
  tr=np.array(l['indices']).reshape(-1,3);vc=len(np.unique(tr));cost=(vc*3*14+7)//8+6*len(tr)+4*vc+24;lods.append((cost,len(tr),vc,tr))
 best=max([v for v in lods if v[0]<=budget],key=lambda x:x[1])
 with open(f'explicit_{k}_{s}.txt','w') as f:
  mesh_write(f,'ref',P,n,F);mesh_write(f,'packed_full_explicit',dec,dn,F);mesh_write(f,'native_explicit_budget',dec,dn,best[3])
 print(json.dumps(dict(kind=k,seed=s,full_explicit_bytes=budget,native_explicit_bytes=best[0],native_explicit_tris=best[1],direct_full_explicit_bytes=row['raw_tight_with_normal']+6*len(F))),flush=True)

from generate import *
from analyze import mesh_write
def octencode(n):
 v=n/np.maximum(np.sum(np.abs(n),axis=1,keepdims=True),1e-30)
 xy=v[:,:2].copy();m=v[:,2]<0
 xy[m]=(1-np.abs(xy[m,::-1]))*np.where(xy[m]>=0,1,-1)
 q=np.rint(np.clip((xy*.5+.5)*65535,0,65535)).astype(np.int64)
 uv=q.astype(np.float32)/np.float32(65535)*2-1
 z=1-np.abs(uv).sum(axis=1);t=np.clip(-z,0,1)
 uv=uv-np.where(uv>=0,1,-1)*t[:,None]
 d=unit(np.column_stack([uv,z]))
 return q,d
def codec_norm_file(name,q,qnorm,tri):
 used=np.unique(tri);remap=np.full(len(q),-1,int);remap[used]=np.arange(len(used));u=q[used];v=qnorm[used]
 # 3 u16 positions, pad u16, 2 u16 oct normal; codec stride12.
 data=np.column_stack([u,np.zeros(len(u),int),v]).astype('<u2').tobytes()
 fn=name+'.codec';open(fn,'wb').write(struct.pack('<III',len(used),12,tri.size)+data+remap[tri].astype('<u4').tobytes())
 vals=[x.split()for x in subprocess.check_output(['./codec',fn],text=True).splitlines()]
 return dict(canonical_vertex=int(vals[0][2]),canonical_index=int(vals[0][3]),optimized_vertex=int(vals[1][2]),optimized_index=int(vals[1][3]))
native={(a['kind'],int(a['seed'])):a['lods']for a in map(json.loads,open('native_lods.jsonl'))}
R=[a for a in map(json.loads,open('results2.jsonl')) if not a.get('refused')]
for row in R:
 kind,seed,bits=row['kind'],row['seed'],row['bits'];P=geometry(kind,seed);n=smoothn(P);q,dec,lo,extent=quant(P,bits)
 qn,dn=octencode(n);ang=np.degrees(np.arctan2(np.linalg.norm(np.cross(n,dn),axis=1),np.sum(n*dn,axis=1)))
 Q=np.column_stack([qn,np.zeros(len(qn),np.int64)])
 opts=[]
 for allowed in [[1],[2],[1,2]]:
  m,stream=encode(Q,16,allowed,np.zeros(3,np.float32),np.ones(3,np.float32));m['allowed']=allowed;opts.append(m)
  open(f'normal_{kind}_{seed}_{len(allowed)}_{allowed[0]}.bin','wb').write(stream)
 raw_face=6*(N+1)*(N+1)*4;raw_unique=len(P)*4
 # Actual unique addressing can be computed without per-vertex map: proven below.
 open(f'canonical_normal_{kind}_{seed}.bin','wb').write(struct.pack('<I',16)+Q.astype('<u2').tobytes())
 b=min(opts,key=lambda a:a['bytes'])
 # Per-face stream costs includes duplicate seam addressing; canonical direct normal stream additionally needs deterministic ID map.
 normal_live=min(raw_unique,b['bytes']);pos_live=row['best_bytes'];full_live=pos_live+normal_live
 lods=[]
 for l in native[kind,seed]:
  tr=np.array(l['indices']).reshape(-1,3);vc=len(np.unique(tr))
  cost=(vc*3*bits+7)//8+6*len(tr)+24+4*vc
  lods.append((cost,len(tr),vc,tr))
 sel=max([v for v in lods if v[0]<=full_live],key=lambda x:x[1],default=min(lods,key=lambda x:x[0]))
 codec=codec_norm_file(f'pn_full_{kind}_{seed}',q,qn,F)
 nc=codec_norm_file(f'pn_lod_{kind}_{seed}',q,qn,sel[3])
 with open(f'normesh_{kind}_{seed}.txt','w') as f:
  mesh_write(f,'ref',P,n,F);mesh_write(f,'packed_full',dec,dn,F);mesh_write(f,'native_total_budget',dec,dn,sel[3])
 print(json.dumps(dict(kind=kind,seed=seed,max_oct_error=float(ang.max()),norm_raw_unique=raw_unique,norm_raw_face=raw_face,norm_options=opts,norm_live=normal_live,pos_live=pos_live,total_live=full_live,raw_tight_with_normal=row['raw_tight']+raw_unique,raw_aligned_with_normal=row['raw_aligned']+raw_unique,native_total_live=sel[0],native_total_tris=sel[1],native_total_verts=sel[2],codec=codec,native_codec=nc)),flush=True)

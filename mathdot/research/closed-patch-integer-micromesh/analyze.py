from generate import *
def mesh_write(f,label,P,n,tri):
 used=np.unique(tri);remap=np.full(len(P),-1,int);remap[used]=np.arange(len(used))
 f.write(f'{label} {len(used)} {len(tri)}\n');np.savetxt(f,np.column_stack([P[used],n[used]]),fmt='%.10g');np.savetxt(f,remap[tri],fmt='%d')
def main():
 native={(a['kind'],int(a['seed'])):a['lods']for a in map(json.loads,open('native_lods.jsonl'))}
 # Verify closed topological manifold and geometry orientation.
 edge={}
 for t in F:
  for a,b in zip(t,np.roll(t,-1)):
   k=tuple(sorted([int(a),int(b)]));edge[k]=edge.get(k,0)+1
 assert all(v==2 for v in edge.values())
 for kind in ['armor','sculpt','fold','rough','rough_safe']:
  for seed in range(2):
   P=geometry(kind,seed);n=smoothn(P)
   allq=[]
   for bits in [10,12,14,16]:
    q,dec,lo,extent=quant(P,bits);e,a,p=quality(P,dec);allq.append(dict(bits=bits,e=e,n=a,n95=p))
   # strict geometry thresholds for source: 0.08mm and 1.5deg facet max.
   ok=[a for a in allq if a['e']<=.00008 and a['n']<=1.5]
   if not ok:print(json.dumps(dict(kind=kind,seed=seed,refused=True,quant=allq)));continue
   bits=ok[0]['bits'];q,dec,lo,extent=quant(P,bits)
   opts=[]
   for allowed in [[1],[2],[1,2]]:
    m,stream=encode(q,bits,allowed,lo,extent);m['allowed']=allowed;opts.append(m)
    open(f'patch_{kind}_{seed}_{len(allowed)}_{allowed[0]}.bin','wb').write(stream)
   best=min(opts,key=lambda a:a['bytes'])
   # Conventional tight direct bitstream (global byte-packed xyz, random-access) and aligned GPU stream.
   tight=(len(q)*3*bits+7)//8+24
   aligned=len(q)*(4 if bits<=10 else 8)+24
   base=codec_file(f'full_{kind}_{seed}',q,bits,F)
   raw_stream=payload(q,[bits]*3)
   open(f'canonical_{kind}_{seed}.bin','wb').write(struct.pack('<I',bits)+q.astype('<u2').tobytes())
   # Face-to-canonical vertex mapping is test-only; production deterministic cube-grid addressing.
   open('face_map.bin','wb').write(FACE.astype('<u4').tobytes())
   # Native reduced mesh compact explicit u16 index buffer + packed coordinates at same source quantization.
   loddata=[]
   for l in native[kind,seed]:
    tr=np.array(l['indices']).reshape(-1,3);nused=len(np.unique(tr));live=(nused*3*bits+7)//8+6*len(tr)+24
    loddata.append((live,len(tr),tr,nused,l['distance']))
   selected=max([v for v in loddata if v[0]<=min(best['bytes'],tight)],key=lambda x:x[1],default=min(loddata,key=lambda x:x[0]))
   live,nt,tr,nused,lod_distance=selected
   lodcodec=codec_file(f'lod_{kind}_{seed}',q,bits,tr)
   # Store mesh input for independent visual raster.
   with open(f'mesh_{kind}_{seed}.txt','w') as f:
    mesh_write(f,'ref',P,n,F)
    mesh_write(f,'qfull',dec,n,F)
    mesh_write(f,'native_budget',dec,n,tr)
    # Next larger native LOD for context, not equal bytes.
    bigger=[v for v in loddata if v[1]>nt]
    if bigger:
     b=min(bigger,key=lambda x:x[1]);mesh_write(f,'native_next',dec,n,b[2])
   out=dict(kind=kind,seed=seed,verts=len(P),tris=len(F),bits=bits,quant=allq,raw_tight=tight,raw_aligned=aligned,raw_zlib=len(zlib.compress(raw_stream,9))+24,patches=opts,best_bytes=best['bytes'],codec=base,native_budget_live=live,native_budget_tris=nt,native_budget_verts=nused,native_lod_distance=lod_distance,native_codec=lodcodec,native_all_lods=[(v[0],v[1]) for v in loddata])
   print(json.dumps(out),flush=True)
if __name__=='__main__':main()

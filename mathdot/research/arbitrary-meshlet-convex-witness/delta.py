import numpy as np,json,zlib,struct,subprocess
def key(t):
 t=list(map(int,t));j=t.index(min(t));return tuple(t[j:]+t[:j]),j
def codec(t,nv):
 if len(t)==0:return 0
 open('tmp.idx','wb').write(struct.pack('<II',nv,3*len(t))+np.array(t,dtype='<u4').tobytes())
 return int(subprocess.check_output(['./indexcodec','tmp.idx'],text=True))
for kind in ['carved','torus','lobes']:
 H=json.load(open(kind+'.safehier.json'));nv=len(np.load(kind+'.npz')['P']);rows=[]
 for i,n in enumerate(H['nodes']):
  if not n['children']:continue
  P=np.array(n['tri']).reshape(-1,3);children=[np.array(H['nodes'][j]['tri']).reshape(-1,3)for j in n['children']];C=np.concatenate(children)
  lookup={key(t)[0]:j for j,t in enumerate(P)}
  assert len(lookup)==len(P)
  mask=bytearray((len(C)+7)//8);refs=[];rot=[];new=[];reconstructed=[]
  for j,t in enumerate(C):
   k,r=key(t)
   if k in lookup:
    a=lookup[k];pkey,pr=key(P[a]);assert pkey==k
    # rotate actual parent triangle to exact actual child order
    rr=(pr-r)%3;refs.append(a);rot.append(rr);mask[j//8]|=1<<(j%8)
    reconstructed.append(np.roll(P[a],-rr))
   else:
    new.append(t);reconstructed.append(t)
  assert np.array_equal(np.array(reconstructed),C)
  offsets=np.array([len(c)for c in children],dtype='<u4').tobytes()
  # Exact child sequence reconstruction incl original cyclic index order.
  rotbits=bytearray((2*len(rot)+7)//8)
  for j,v in enumerate(rot):rotbits[(2*j)//8]|=v<<((2*j)%8)
  delta=offsets+bytes(mask)+np.array(refs,dtype='<u2').tobytes()+bytes(rotbits)+np.array(new,dtype='<u2').tobytes()
  direct=offsets+C.astype('<u2').tobytes()
  childcodec=sum(codec(c,nv)for c in children)+len(offsets)
  addcodec=codec(new,nv)
  # Delta additions codec may rotate added tris: include 2bit/original order allowance if codec used.
  deltacodec=len(offsets)+len(mask)+2*len(refs)+len(rotbits)+addcodec+((2*len(new)+7)//8)
  # Strong direct child codec also requires cyclic order bits if needed; compare opaque geometry (no provoking vertex semantic) with no extra rotation bits for direct.
  rows.append(dict(node=i,parent=len(P),children=len(C),common=len(refs),delta=len(delta),direct=len(direct),delta_zlib=len(zlib.compress(delta,9)),direct_zlib=len(zlib.compress(direct,9)),childcodec=childcodec,deltacodec=deltacodec))
 print(json.dumps(dict(kind=kind,nodes=len(rows),parent_triangles=sum(r['parent']for r in rows),refinement_triangles=sum(r['children']for r in rows),common=sum(r['common']for r in rows),delta=sum(r['delta']for r in rows),direct=sum(r['direct']for r in rows),delta_zlib=sum(r['delta_zlib']for r in rows),direct_zlib=sum(r['direct_zlib']for r in rows),childcodec=sum(r['childcodec']for r in rows),deltacodec=sum(r['deltacodec']for r in rows),rows=rows)),flush=True)

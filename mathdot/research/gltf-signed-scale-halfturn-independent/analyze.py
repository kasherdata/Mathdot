import json,numpy as np,collections
f=json.load(open('fixture.json'));j=json.load(open('native.json'));fr={r['name']:r for r in f['rows']};nat={(r['name'],r['remove']):r for r in j['rows']}
assert not j['failures'] and len(nat)==96
def ref_pts(r,ref):
 P=np.asarray(r['vertices']);P=np.c_[P,np.ones(len(P))]
 ids=np.array(r['bones']);w=np.array(r['weights'])
 J=np.array(ref)@np.array(r['bind'])
 vals=np.einsum('tvik,vk->tvi',J[:,ids[:,0]],P)*w[:,0][None,:,None]
 for k in range(1,4):vals+=np.einsum('tvik,vk->tvi',J[:,ids[:,k]],P)*w[:,k][None,:,None]
 return vals[:,:,:3]
st=collections.defaultdict(list)
for key,r in nat.items():
 case=fr[r['name']];ref=np.array(case['reference']);order=[int(n.replace('Bone','')) for n in r['bind_names']];ref=ref[:,order]
 pose=np.array(r['poses']);p=np.array(r['native_points']);pr=ref_pts(r,ref)
 pe=float(np.max(abs(pose-ref)));de=float(np.max(np.linalg.norm(p-pr,axis=-1)))
 end=float(np.max(abs(pose[[0,4,8]]-ref[[0,4,8]])))
 st[(case['kind'],case['variant'])].append((pe,de,end))
print('kind/variant count; global matrix max, point max, keyframe matrix max ranges')
for k,v in sorted(st.items()):
 a=np.array(v);print(*k,len(v),'min',np.min(a,axis=0),'max',np.max(a,axis=0))
bad=0;bad_ref=collections.Counter();maxp=0.;maxe=0.;same_meta=0
for i in range(16):
 for rem in [True,False]:
  a=nat[(f'pair{i:02d}_paired',rem)];b=nat[(f'pair{i:02d}_canonical',rem)]
  for name in ['vertices','ids','bones','weights','bind','bind_names','parents']:
   assert a[name]==b[name],(i,name)
  same_meta+=1
  aa=np.array(a['poses']);bb=np.array(b['poses'])
  e=float(np.max(abs(aa-bb)));eend=float(np.max(abs(aa[[0,4,8]]-bb[[0,4,8]])))
  p=float(np.max(np.linalg.norm(np.array(a['native_points'])-np.array(b['native_points']),axis=-1)))
  maxp=max(maxp,p);maxe=max(maxe,e)
  if e>1e-3:bad+=1
  if i<12 or e>1e-3:print('pair',i,'remove',rem,'stored_dot',fr[a['name']]['dot64'],'pair_max_matrix',e,'keys_max_matrix',eend,'point_max',p,'track_counts',len(a['tracks']),len(b['tracks']))
print('divergent paired vs canonical',bad,'of32; exact metadata parity',same_meta,'max matrix',maxe,'max point',maxp)

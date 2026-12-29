import json,numpy as np
from collections import defaultdict
from pathlib import Path
out=[]
for suite,fn,count_expected in [('coincident','native.json',68),('rest_gap','native-gap.json',20)]:
 R=json.load(open(fn));assert len(R)==count_expected;stats=defaultdict(lambda:{'lod_buffers':0,'triangles':0,'bridge_triangles':0,'wrong_side_label_aliases':0,'max_posed_z_span_m':0.,'max_area_stretch':0.,'max_posed_total_area_increase_m2':0.,'max_rest_area_change_m2':0.});packed=0;weights_checked=0;surfaces=0
 for r in R:
  for s in r['surfaces']:
   surfaces+=1;assert s['source_indices_equal'] and s['source_vertices_equal'];assert s['packed_lod_count']==len(s['lods']);P=np.array(s['p']);labels=np.array(s['labels']);base=np.array(s['base_indices']).reshape(-1,3);Q=P.copy()
   if s['bones']:
    b=np.array(s['bones']);w=np.array(s['weights']);q=np.rint(w*65535).astype(int);assert np.all(q.sum(1)==65535);weights_checked+=len(w)
    if r['mode']=='skin_mixed':assert np.all(q[:,0]==np.where(labels==0,49151,16384)) and np.all(q[:,1]==65535-q[:,0]);assert np.all(b[:,0]==0) and np.all(b[:,1]==1)
    else:assert np.all(q[:,0]==65535) and np.all(b[:,0]==(0 if r['mode']=='skin_shared' else labels))
    # Independent CPU pose on actual native packed input; not actual GPU skinning.
    Q[:,2]+=np.sum(np.where(b==0,-.1,.1)*q/65535.,axis=1)
   elif s['delta']:
    delta=np.array(s['delta']);assert np.max(abs(delta[:,2]-np.where((labels==1)|(r['mode']=='morph_shared'),.06,-.06)))<1e-7;Q+=delta
   assert np.max(np.ptp(Q[base][:,:,2],axis=1))<1e-7
   def area(A,I):T=A[I];return np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2
   ar0=area(P,base).sum()
   for L in s['lods']:
    assert L['indices']==L['packed_indices'];packed+=1;I=np.array(L['indices']).reshape(-1,3);assert I.min()>=0 and I.max()<len(P) and len(I)<len(base);span=np.ptp(Q[I][:,:,2],axis=1);mixed=int(np.count_nonzero(span>1e-6));x=P[I][:,:,0]
    seamwrong=int(np.count_nonzero(((x.min(1)>=-1e-9)&(x.max(1)>1e-9)&np.any(labels[I]==0,axis=1))|((x.max(1)<=1e-9)&(x.min(1)<-1e-9)&np.any(labels[I]==1,axis=1)))) if suite=='coincident' else 0
    ar=area(P,I);aq=area(Q,I);assert ar.min()>1e-12;ratio=(aq/ar).max();key=(r['mode'],r['variant']);c=stats[key];c['lod_buffers']+=1;c['triangles']+=len(I);c['bridge_triangles']+=mixed;c['wrong_side_label_aliases']+=seamwrong;c['max_posed_z_span_m']=max(c['max_posed_z_span_m'],float(span.max()));c['max_area_stretch']=max(c['max_area_stretch'],float(ratio));c['max_posed_total_area_increase_m2']=max(c['max_posed_total_area_increase_m2'],float(aq.sum()-ar.sum()));c['max_rest_area_change_m2']=max(c['max_rest_area_change_m2'],float(abs(ar.sum()-ar0)))
    affected=(suite=='coincident' and r['mode'] in ['skin_exclusive','skin_mixed','morph_distinct'] and r['variant'] in ['merged','identity_pose']) or (suite=='rest_gap' and r['variant']=='collision_pose')
    if not affected:assert mixed==0 and ratio<1.000001 and abs(ar.sum()-ar0)<1e-7,(suite,r['mode'],r['variant'],ratio)
 assert packed==(220 if suite=='coincident' else 62),(suite,packed)
 if suite=='coincident':
  for mode in ['skin_exclusive','skin_mixed','morph_distinct']:
   assert stats[(mode,'merged')]['bridge_triangles']==222
   assert all(stats[(mode,variant)]['triangles']==2176 for variant in ['merged','separate','uv2_split'])
  for mode in ['skin_shared','morph_shared']:assert stats[(mode,'merged')]['wrong_side_label_aliases']==88 and stats[(mode,'merged')]['bridge_triangles']==0
  for mode in ['skin_exclusive','skin_mixed']:assert stats[(mode,'identity_pose')]['bridge_triangles']==123 and stats[(mode,'split_pose')]['bridge_triangles']==0
 else:assert stats[('skin_exclusive','collision_pose')]['bridge_triangles']==245 and stats[('skin_exclusive','collision_pose')]['max_rest_area_change_m2']>.0076
 print(suite,'cases',len(R),'surfaces',surfaces,'packed exact LOD indices',packed,'exact integer weight rows',weights_checked)
 for k,v in stats.items():print(k,v)
 out.append({'suite':suite,'cases':len(R),'surfaces':surfaces,'packed_lod_buffers':packed,'packed_weight_rows':weights_checked,'rows':{str(k):v for k,v in stats.items()}})
print('PASS actual native LOD index and packed deformation-source checks, not rendered skinning or engine fix')
Path('results.json').write_text(json.dumps(out,separators=(',',':')))

import json,numpy as np
from pathlib import Path
rows=json.load(open('native.json'));assert len(rows)==48;bad=0;good=0;missing_target=0;max_good=0.;max_common=0.;max_bad=0.;max_snap=0.;local_ok=0;report=[]
for r in rows:
 affected=r['global'] and r['target_leaf'] and r['profile_leaf'] and not r['source_leaf']
 maxerr=0.;maxbasis=0.;maxloc=0.;common=0.
 for x in r['samples']:
  assert x['processed_delta']==1
  S=np.array(x['source']);T=np.array(x['target']);delta=np.max(abs(T[:2]-S[:2]));common=max(common,delta);max_common=max(max_common,delta);assert delta<5e-7
  if not r['target_leaf']:
   assert len(T)==2 and x['target_leaf_local']==[];missing_target+=1;good+=1;continue
  authored=np.array(x['authored_local'] if r['author_pose'] else x['leaf_rest']);mapped=r['profile_leaf'] and r['source_leaf'];exp=S[2] if mapped else S[r['parent']]@authored
  err=float(np.linalg.norm(T[2,:3,3]-exp[:3,3]));basis=float(np.max(abs(T[2,:3,:3]-exp[:3,:3])));maxerr=max(maxerr,err);maxbasis=max(maxbasis,basis)
  if affected:
   snap=float(np.linalg.norm(T[2,:3,3]));max_snap=max(max_snap,snap);max_bad=max(max_bad,err);bad+=1;assert snap<1e-7 and err>.2
  else:
   max_good=max(max_good,err);good+=1;assert err<2e-7 and basis<5e-7
   if not mapped:
    loc=float(np.max(abs(np.array(x['target_leaf_local'])-authored)));maxloc=max(maxloc,loc);assert loc<3e-7;local_ok+=1
 row={k:v for k,v in r.items() if k!='samples'};row.update(affected=affected,max_origin_error_m=maxerr,max_basis_component_error=maxbasis,max_unmapped_local_error=maxloc,max_common_matrix_error=common);report.append(row);print(row)
assert (bad,good,missing_target,local_ok)==(16,176,64,80),(bad,good,missing_target,local_ok)
print('PASS',len(rows),'cases;',bad,'affected native snapshots;',good,'unaffected snapshots;',missing_target,'absent-target;',local_ok,'unmapped local rest/author controls;',max_bad,'max missing-source snap error;',max_snap,'max snap position residual;',max_good,'max unaffected position error;',max_common,'max common bone matrix error')
Path('results.json').write_text(json.dumps(report,separators=(',',':')))

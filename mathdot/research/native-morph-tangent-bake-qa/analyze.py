import json,numpy as np
from collections import Counter,defaultdict
from pathlib import Path
R=json.load(open('native.json'));assert len(R)==840
D=defaultdict(list);refused=[];summary=defaultdict(lambda:Counter());maxp=0.;maxn=0.;inactive=0;wrong_clear=0;rows=[]
def angle(a,b):return np.rad2deg(np.arctan2(np.linalg.norm(np.cross(a,b),axis=1),np.sum(a*b,axis=1)))
for r in R:
 w=np.array(r['weights']);active=abs(w)>0.0001;w=w*active;f=1 if r['relative'] else 1-w.sum();B={k:np.array(v) for k,v in r['base'].items()};S={k:np.array([v[k] for v in r['shapes']]) for k in B};A={k:np.array(v) for k,v in r['actual'].items()}
 ref={k:B[k]*f+np.einsum('i,ijk->jk',w,S[k]) for k in B};maxp=max(maxp,float(np.max(abs(A['p']-ref['p']))));assert np.max(abs(A['p']-ref['p']))<1e-7
 degenerate=min(float(np.min(np.linalg.norm(ref['n'],axis=1))),float(np.min(np.linalg.norm(ref['t'][:,:3],axis=1))))<.005
 if 'refused' in r['control']:
  assert degenerate;refused.append({k:r[k] for k in ['relative','theta','sign_mode','tilt','weights']});continue
 assert not degenerate
 C={k:np.array(v) for k,v in r['control'].items()};e=angle(A['t'][:,:3],ref['t'][:,:3]);c=angle(C['t'][:,:3],ref['t'][:,:3]);n=angle(A['n'],ref['n']);sign=A['t'][:,3]!=B['t'][:,3];cs=C['t'][:,3]!=B['t'][:,3]
 assert c.max()<.02 and n.max()<.02 and not cs.any();maxn=max(maxn,float(n.max()))
 # Exact CPU error mechanism: normalized full lerp adds one extra base tangent per active shape.
 pred=ref['t'][:,:3]+(active.sum()*B['t'][:,:3] if not r['relative'] else 0);p=angle(A['t'][:,:3],pred);assert p.max()<.02
 pw=B['t'][:,3]+np.einsum('i,ij->j',w,S['t'][:,:,3])+(0 if r['relative'] else np.sum(active-w)*B['t'][:,3]);wrong_sign=np.where(pw>=0,1,-1);wrong_clear+=np.count_nonzero((A['t'][:,3]!=wrong_sign)&(abs(pw)>1e-5))
 # Separate nonnegative convex weight controls from extrapolated/negative calls.
 conventional=bool(np.all(np.array(r['weights'])>=0) and sum(r['weights'])<=1)
 label='relative' if r['relative'] else 'normalized';D[label].append((e,c,n,sign,cs,p));st=summary[(label,conventional)];st['vertices']+=3;st['angular_gt_0.1deg']+=int(np.count_nonzero(e>.1));st['sign_flip']+=int(sign.sum());st['clear_sign_flip']+=int(np.count_nonzero(sign&(abs(pw)>1e-5)));st['tie_sign_flip']+=int(np.count_nonzero(sign&(abs(pw)<=1e-5)));st['cpu_sign_tie']+=int(np.count_nonzero(abs(pw)<=1e-5))
 if not active.any():inactive+=1;assert not sign.any() and e.max()<.02
 rows.append({k:r[k] for k in ['relative','theta','sign_mode','tilt','weights','weight_request']}|{'angular_errors_deg':e.tolist(),'native_control_angular_errors_deg':c.tolist(),'sign_mismatch':sign.tolist(),'cpu_pred_angular_errors_deg':p.tolist(),'cpu_w_pred':pw.tolist(),'normal_angular_errors_deg':n.tolist()})
assert len(refused)==6 and inactive==180 and wrong_clear==0;out={}
for k,v in D.items():
 es=np.array([x[0] for x in v]);cs=np.array([x[1] for x in v]);ns=np.array([x[2] for x in v]);sign=np.array([x[3] for x in v]);p=np.array([x[5] for x in v]);out[k]={'rows':len(v),'vertices':es.size,'rms_deg':float(np.sqrt(np.mean(es**2))),'max_deg':float(es.max()),'native_packed_reference_max_deg':float(cs.max()),'normal_peak_deg':float(ns.max()),'sign_mismatch':int(sign.sum()),'old_cpu_source_angle_prediction_max_deg':float(p.max()),'angular_gt_0.1deg':int(np.count_nonzero(es>.1))};print(k,out[k])
assert out['normalized']['angular_gt_0.1deg']==774 and out['normalized']['sign_mismatch']==40 and out['relative']['angular_gt_0.1deg']==0 and out['relative']['sign_mismatch']==69
for k,v in summary.items():print(k,dict(v))
print('native safe',sum(x['rows'] for x in out.values()),'near-degenerate refused',len(refused),'inactive rows',inactive,'position max',maxp,'normal max angle',maxn,'clear old CPU predicted sign mismatch',wrong_clear)
print('PASS expected CPU bake discrepancy and strong actual packed source-math controls; no engine fix/GPU result')
Path('results.json').write_text(json.dumps({'metrics':out,'rows':rows,'summary':{str(k):dict(v) for k,v in summary.items()},'refused':refused},separators=(',',':')))

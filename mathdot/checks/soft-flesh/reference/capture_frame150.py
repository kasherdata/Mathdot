"""Instrument pinned original driver without changing its arithmetic or accepting any extra frame."""
import pathlib, hashlib, json, numpy as np
P=pathlib.Path(__file__).parent
src=(P/'neutral_dynamic_support_reference_strict_newton.py').read_bytes()
def blob_hash(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
assert blob_hash(src)=='56dbea83dc06c0adf50c92773cd4e308b2913808'
assert blob_hash((P/'frozen_active_set_newton.py').read_bytes())=='4d645d494cb61c96b9298e3f49fb893bd2fca568'
assert blob_hash((P/'strict_frame_gate.py').read_bytes())=='58bffd74138da88f610f5b0939ede3874ec31eaf'
def capture(q):
    d=q['d'];res=q['res'];trial=q['trial'];pred=q['pred'];gravity=q['gravity'];bounds=q['bounds']
    f,g=d.objective(trial.ravel().copy(),pred,gravity)
    out={k:np.asarray(q[k]).copy() for k in ('trial','old','olddev','prev','vel','prev_vel','prev_dev','pred','gravity','center','ids','weights','margin')}
    out.update(axis=scope['a'],catalog_ids=q['cids'],catalog_weights=q['cw'],objective=f,gradient=g,lo=np.array([np.nan if a is None else a for a,b in bounds]),hi=np.array([np.nan if b is None else b for a,b in bounds]),optimizer_multipliers=np.asarray(getattr(res,'multipliers',[])),gate_json=json.dumps(q['gate'],allow_nan=False))
    out.update({k:np.asarray(getattr(d,k)).copy() for k in ('active_inertial','active_rate','active_c','active_slide')})
    np.savez_compressed(P/'strict-frame150.npz',**out)
line="                newton_report,repaired=newton_attempt("
assert src.count(line.encode())==1
patched=src.decode().replace(line,"                if i==150: capture(locals())\n"+line)
scope={'__name__':'capture_only','capture':capture}
exec(compile(patched,str(P/'neutral_dynamic_support_reference_strict_newton.py'),'exec'),scope)
result=scope['run'](2,60,2.5,'cylinder',1e-7)
(P/'capture-run.json').write_text(json.dumps(result,allow_nan=False,indent=2))
prior=json.loads((P/'prior.json').read_text())
equal=[a==b for a,b in zip(result['rows'],prior['rows'])]
print(json.dumps({'exact_rows':sum(equal),'total':len(equal),'mismatch_rows':[i+1 for i,e in enumerate(equal) if not e],'valid_frames':result['valid_frames'],'captured':(P/'strict-frame150.npz').exists()}))

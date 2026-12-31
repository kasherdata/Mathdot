import json,collections
j=json.loads(next(l for l in open('native.log') if l.startswith('[')))
c=collections.Counter()
for r in j:
 k='transformed' if r['transformed'] else 'identity'
 c[(k,'queries')]+=1
 if r['inverse_exact']:c[(k,'inverse_exact')]+=1
 if not r['seg0'] and not r['seg1']:c[(k,'both_segment_miss')]+=1
 if not r['ray0'] and not r['ray1']:c[(k,'both_ray_miss')]+=1
 if not r['physics']:c[(k,'physics_miss')]+=1
 if bool(r['physics'])!=(r['seg0'] or r['seg1']):c[(k,'physics_vs_helpers_mismatch')]+=1
 if not r['front_expected'] and r['front_physics']:c[(k,'backface_unexpected')]+=1
 if r['front_expected'] and bool(r['front_physics'])!=bool(r['physics']):c[(k,'front_mismatch')]+=1
 if not r['winding'] and r['cyclic']==0 and not r['reverse'] and not r['physics']:c[(k,'original_miss')]+=1
for k,v in sorted(c.items()):print(*k,v)
print('total',len(j),'front_expected',sum(r['front_expected'] for r in j),'front_hit',sum(r['front_physics'] for r in j),'backface_false_hit',sum((not r['front_expected']) and r['front_physics'] for r in j),'front expected miss due edge',sum(r['front_expected'] and not r['front_physics'] for r in j),'exact inverse',sum(r['inverse_exact'] for r in j))
print('max returned physics point error',max(r['physics_err'] for r in j))
assert len(j)==480 and c[('identity','physics_miss')]==44 and c[('transformed','physics_miss')]==44
assert all(r['inverse_exact'] and bool(r['physics'])==(r['seg0'] or r['seg1']) for r in j)
k=json.loads(next(l for l in open('native_controls.log') if l.startswith('[')))
print('ordinary offsets',len(k),'interior hits',sum(abs(r['offset'])<1 and r['physics'] for r in k),'outside hits',sum(abs(r['offset'])>=1 and r['physics'] for r in k))
assert all(bool(r['physics'])==(abs(r['offset'])<1) for r in k)

import json,numpy as np
f={r['name']:r for r in json.load(open('fixture.json'))['rows']};j=json.load(open('native.json'))
assert not j['failures']
maxpose=0.;maxdiff=0.;maxp=0.;nat={(r['name'],r['remove']):r for r in j['rows']}
for r in j['rows']:
 ref=np.array(f[r['name']]['reference'])[:,[int(x.replace('Bone','')) for x in r['bind_names']]]
 maxpose=max(maxpose,float(np.max(abs(np.array(r['poses'])-ref))))
for i in range(12):
 for rem in [True,False]:
  a=nat[(f'pair{i:02d}_paired',rem)];b=nat[(f'pair{i:02d}_canonical',rem)]
  maxdiff=max(maxdiff,float(np.max(abs(np.array(a['poses'])-np.array(b['poses'])))))
  maxp=max(maxp,float(np.max(np.linalg.norm(np.array(a['native_points'])-np.array(b['native_points']),axis=-1))))
print('split known exact nonzero authored arc',len(j['rows']),'native imports no failures, max pose vs represented original ref',maxpose,'max paired/canonical matrix difference',maxdiff,'max point difference',maxp)
assert maxpose<1e-5 and maxdiff<1e-5 and maxp<1e-5

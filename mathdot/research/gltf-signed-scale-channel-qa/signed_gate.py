import json,numpy as np
total=0;affected=0;geometry_checks=0;worst_original=0;worst_good=0
for directory,mixed in [('signed-first',[2,3,5]),('signed-extra',list(range(1,7)))]:
    R=json.load(open(directory+'/results.json'));N=json.load(open(directory+'/native.json'))
    assert N['failures']==0 and len(R)==len(N['rows'])
    lookup={(r['name'],r['remove']):r for r in N['rows']}
    for r in R:
        total+=1
        assert r['initial']<1e-6 and r['rest']<1e-6 and r['ibm']<1e-6
        if r['variant']=='original' and r['pattern'] in mixed and r['mode'] in ('rotation','scale'):
            affected+=1;assert r['native']>.05;worst_original=max(worst_original,r['max'])
            prefix=r['name'].removesuffix('original')
            for method in ['paired','canonical']:
                x=next(x for x in R if x['name']==prefix+method and x['remove']==r['remove'])
                assert x['max']<1e-6 and len(x['tracks'])==(1 if method=='canonical' else 2)
        else:
            assert r['max']<1e-6;worst_good=max(worst_good,r['max'])
        if r['variant']=='original':
            prefix=r['name'].removesuffix('original');a=lookup[(r['name'],r['remove'])]
            for method in ['paired','canonical']:
                b=lookup[(prefix+method,r['remove'])]
                for field in ['vertices','ids','bones','weights','bind','bind_names']:assert a[field]==b[field]
                geometry_checks+=1
    for r in N['rows']:
        q=np.rint(np.array(r['weights'])*65535).astype(int);assert np.all(q.sum(1)==65535)
print('signed native runs',total,'affected original runs',affected,'exact geometry/weights/IBM parity checks',geometry_checks,'max affected m',worst_original,'max good m',worst_good,'PASS')

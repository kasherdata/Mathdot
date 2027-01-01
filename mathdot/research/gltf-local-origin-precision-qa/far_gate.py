import json,numpy as np
R=json.load(open('far-only/results.json'));N=json.load(open('far-only/native.json'))
assert N['failures']==0 and len(R)==24
for x in R:
    if x['variant']=='local':
        assert x['max']<1e-6 and x['roottrack']
    elif x['offset']>=1e5:
        assert x['post']>.001 and x['roottrack']==(not x['remove'])
for r in N['rows']:
    q=np.rint(np.array(r['weights'])*65535).astype(int);assert np.all(q.sum(1)==65535)
    p=np.array(r['vertices'])[np.argsort(r['ids'])]
    tri=p.reshape(-1,3,3);area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    if not r['remove']:continue
    print(r['name'],'distinct native positions',len(np.unique(p,axis=0)),'zero triangles',np.count_nonzero(area==0))
print('far native cases',len(R),'PASS separate local precision/refusal controls')

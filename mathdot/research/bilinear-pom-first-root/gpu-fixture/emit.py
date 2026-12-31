import json
f=json.load(open('pre-fixture.json'))
print('struct Row { Ray r; int layer;bool use,legal; };\nstatic const Row rows[]={')
for r in f['rows']:
 v=r['input'];print('{{'+','.join('%.9ef'%x for x in v[:4])+',%.9ef},%d,%s,%s},'%(v[5],v[4],'true' if v[6] else 'false','true' if v[7] else 'false'))
print('};')

import json
f=json.load(open('fixture.json'))
print('struct Row { F p[4]; bool poly,strict; int status; D expected; double uvx,uvy,clipped;};')
print('static const Row rows[]={')
for r in f['rows']:
 v=r['input'];p=['{'+','.join('%.9ef'%v[i+j] for j in range(3))+'}' for i in range(0,16,4)]
 e=r['expected'] or [0,0,0];u=r.get('uv') or [0,0]
 print('{{'+','.join(p)+'},'+('true' if r['type']=='polygon' else 'false')+','+('true' if r.get('strict') else 'false')+','+str(r.get('status',0))+',{'+','.join('%.17g'%x for x in e)+'},%.17g,%.17g,%.17g},'%(u[0],u[1],r.get('clipped') or 0))
print('};')

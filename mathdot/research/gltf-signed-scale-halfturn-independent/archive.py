import json,numpy as np,hashlib,base64,io
raw=open('native.json','rb').read();j=json.loads(raw)
r={(x['name'],x['remove']):x for x in j['rows']}
rows=[x for x in j['rows'] if x['remove']]
for a in rows:
 b=dict(r[(a['name'],False)]);c=dict(a);b.pop('remove');c.pop('remove');assert b==c
keys_float=['vertices','weights','bind','rest','local_rest','initial','poses','local_poses','native_points','skeleton_global','mesh_global']
keys_int=['ids','bones','parents']
data={k:np.array([x[k] for x in rows],dtype=np.float32) for k in keys_float}
data.update({k:np.array([x[k] for x in rows],dtype=np.int32) for k in keys_int})
data['names']=np.array([x['name'] for x in rows]);data['metadata']=np.array(json.dumps([dict(name=x['name'],bind_names=x['bind_names'],tracks=x['tracks']) for x in rows],separators=(',',':')))
buf=io.BytesIO();np.savez_compressed(buf,**data)
z=buf.getvalue();s=base64.b64encode(z).decode('ascii')
for i in range(0,len(s),30000):open(f'native.f32.npz.b64.part{i//30000:02d}','w').write(s[i:i+30000]+'\n')
print('all 48 remove true/false rows identical except flag; compact f32 receipt',len(z),'bytes',len(s),'base64 chars')
print('SHA256 native.json',hashlib.sha256(raw).hexdigest())
print('SHA256 fixture.json',hashlib.sha256(open('fixture.json','rb').read()).hexdigest())
print('SHA256 compact npz',hashlib.sha256(z).hexdigest())

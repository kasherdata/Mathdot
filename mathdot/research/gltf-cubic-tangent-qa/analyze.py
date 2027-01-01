import numpy as np,json
from pathlib import Path
D=json.load(open('fixture.json'));N=json.load(open('native.json'));rows={r['name']:r for r in D['rows']}
assert N['failures']==0;P=np.array(D['p']); source_w=np.array(D['weights']);source_b=np.array(D['joints']); ids=np.arange(len(P));assert len(N['rows'])==72
w0=np.zeros((len(P),3))
for i in range(4):np.add.at(w0,(ids,source_b[:,i]),source_w[:,i])
def points(J,IB,p,w):return np.einsum('pbik,vk,vb->pvi',J@IB,np.column_stack([p,np.ones(len(p))]),w)[:,:,:3]
def metrics(e):return [float(np.sqrt(np.mean(np.sum(e*e,axis=-1)))),float(np.max(np.linalg.norm(e,axis=-1)))]
report=[];max_raw=0;parity={};track_checks=0;geometry_checks=0
for r in N['rows']:
 m=rows[r['name']];idx=np.argsort(r['ids']);bi=np.array([int(x[-1]) for x in r['bind_names']]);s=np.argsort(bi);p=np.array(r['vertices'])[idx];b=bi[np.array(r['bones'])[idx]];ww=np.array(r['weights'])[idx];w=np.zeros_like(w0)
 for j in range(4):np.add.at(w,(ids,b[:,j]),ww[:,j])
 q=np.rint(w*65535).astype(int);assert np.all(q.sum(1)==65535);assert np.max(abs(w-w0))<1e-7
 J=np.array(r['poses'])[:,s];IB=np.array(r['bind'])[s];ref=points(np.array(m['reference']),np.array(m['ibm']),P,w0);actual=np.array(r['native_points'])[:,idx];raw=points(J,IB,p,w);max_raw=max(max_raw,np.max(abs(actual-raw)))
 assert np.max(abs(actual-raw))<4e-7
 assert np.max(abs(p-P))<4e-8 and np.max(abs(IB-np.array(m['ibm'])))<5e-7
 key=(m['kind'],m['shape']);value=(p.tobytes(),q.tobytes(),IB.tobytes())
 if key in parity:assert parity[key]==value;geometry_checks+=1
 else:parity[key]=value
 track=any('Bone1' in a[0] for a in r['tracks']);expected=not (r['remove'] and (m['shape']=='constant' or (m['shape']=='closed' and m['variant']!='linear_dense')))
 assert track==expected,(r['name'],r['remove'],r['tracks']);track_checks+=1
 rms,peak=metrics(actual-ref);out={**{k:m[k] for k in ['name','kind','shape','variant']},'remove':r['remove'],'track':track,'rms_m':rms,'peak_m':peak}
 report.append(out);print(m['name'],r['remove'],'track',track,'rms_mm',round(1000*rms,5),'peak_mm',round(1000*peak,5))
for x in report:
 good=x['variant']=='linear_dense' or x['shape']=='constant' or (x['kind']!='rotation' and x['variant']=='cubic' and not(x['shape']=='closed' and x['remove']))
 if good:assert x['peak_m']<3e-4,x  # author-declared 0.3mm off-grid heldout gate, not aligned gate
 elif x['shape']=='closed' or x['variant']=='cubic':assert x['peak_m']>1e-3,x
print('PASS',len(report),'native imports;',track_checks,'target track checks;',geometry_checks,'geometry/weight/IBM parity;',max_raw,'max raw CPU reconstruction coordinate deviation')
Path('results.json').write_text(json.dumps(report,separators=(',',':')))

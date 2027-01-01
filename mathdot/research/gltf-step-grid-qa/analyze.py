import numpy as np,json
D=json.load(open('fixture.json'));N=json.load(open('native.json'));M={r['name']:r for r in D['rows']};T=np.array(D['times']);P=np.array(D['p']);source_w=np.array(D['weights']);source_b=np.array(D['joints']);ids=np.arange(len(P));w0=np.zeros((len(P),3))
for j in range(4):np.add.at(w0,(ids,source_b[:,j]),source_w[:,j])
assert N['failures']==0 and len(N['rows'])==18
report=[];geo={};max_direct=0.;max_raw=0.
for r in N['rows']:
 m=M[r['name']];idx=np.argsort(r['ids']);bi=np.array([int(x[-1]) for x in r['bind_names']]);s=np.argsort(bi);p=np.array(r['vertices'])[idx];b=bi[np.array(r['bones'])[idx]];raw_w=np.array(r['weights'])[idx];w=np.zeros_like(w0)
 for j in range(4):np.add.at(w,(ids,b[:,j]),raw_w[:,j])
 q=np.rint(w*65535).astype(int);assert np.all(q.sum(1)==65535);J=np.array(r['poses'])[:,s];IB=np.array(r['bind'])[s];assert np.max(abs(p-P))<4e-8 and np.max(abs(IB-np.array(m['ibm'])))<5e-7
 pack=(p.tobytes(),q.tobytes(),IB.tobytes());key=m['shape'];assert key not in geo or geo[key]==pack;geo[key]=pack
 def points(J,IB,p,w):return np.einsum('pbik,vk,vb->pvi',J@IB,np.column_stack([p,np.ones(len(p))]),w)[:,:,:3]
 native=np.array(r['native_points'])[:,idx];raw=points(J,IB,p,w);max_raw=max(max_raw,np.max(abs(native-raw)));assert np.max(abs(native-raw))<4e-7
 refpoints=points(np.array(m['reference']),np.array(m['ibm']),P,w0);peak=np.max(np.linalg.norm(native-refpoints,axis=-1))
 K=np.array(m['knots']);V=np.array(m['values']);ref=V[np.searchsorted(K,T,side='right')-1];direct=np.array(r['direct_values']);actual=np.array(r['actual_values']);max_direct=max(max_direct,np.max(abs(direct-ref)));assert np.max(abs(direct-ref))<1e-7
 keys=np.array([x[0] for x in r['actual_keys']]);A=np.array([x[1] for x in r['actual_keys']]);ch=np.r_[True,np.any(np.diff(A,axis=0)!=0,axis=1)];e=np.linalg.norm(actual-ref,axis=1);bad=int(np.count_nonzero(e>1e-5));expected={'aligned_30':8,'aligned_60':0,'aligned_120':0,'offgrid_30':10,'offgrid_60':8,'offgrid_120':6,'narrow_pulse_30':2,'narrow_pulse_60':2,'narrow_pulse_120':2}[m['name']];assert bad==expected
 if m['shape']=='narrow_pulse':assert np.count_nonzero(ch)==1
 row={'name':m['name'],'remove':r['remove'],'key_count':len(keys),'bad_queries':bad,'max_track_error_m':float(e.max()),'max_skin_error_m':float(peak),'actual_change_times':keys[ch].tolist(),'source_knots':K.tolist()};report.append(row);print(row)
print('PASS',len(report),'imports;',len(T)*len(report),'query pairs;',max_direct,'max direct native track coordinate error;',max_raw,'max independent CPU reconstruction coordinate error')
open('results.json','w').write(json.dumps(report,separators=(',',':')))

import json,math
from pathlib import Path
# Importing shared analyzer also reruns static native data; this is intentional and cheap.
from analyze import controls,exact_root,ten,derivative_min
R=json.load(open('native-edge.json'));assert len(R)==18;rows=[];parity=0.;max_jump=0.;max_true_jump=0.;max_ordinary=0.
for r in R:
 x,y=controls(r);assert derivative_min(x)>=0;trace=r['trace'];assert len(trace)==10
 for s in trace:
  assert s['finite'];parity=max(parity,abs(s['direct']-s['playing_value']));assert s['direct']==s['playing_value']
  t=s['time'];eps=max(1e-5,abs(t)*1e-5)
  if abs(t-r['key_end'])<eps:assert s['direct']==1.
  if t==r['key_end']:assert s['direct']==1.
 a,b=trace[3],trace[4];times=[q['time']-r['keys'][0][0] for q in [a,b]];ref=[exact_root(x,y,t)[0] for t in times];legacy=[ten(x,y,t) for t in times];j=b['direct']-a['direct'];rt=ref[1]-ref[0];duration=b['time']-a['time'];assert j>=0 and duration>0
 if r['family']=='right_stationary':max_jump=max(max_jump,j);max_true_jump=max(max_true_jump,rt);assert j>.02
 else:max_ordinary=max(max_ordinary,j);assert j<.001
 row={'family':r['family'],'start':r['start'],'span':r['span'],'actual_jump':j,'true_jump':rt,'legacy10_jump':legacy[1]-legacy[0],'delta_time':duration,'actual_before':a['direct'],'actual_after':b['direct'],'true_before':ref[0],'true_after':ref[1]};rows.append(row);print(row)
print('PASS native direct vs actual AnimationPlayer',parity,'max stationary jump',max_jump,'max true crossing jump',max_true_jump,'max ordinary',max_ordinary)
Path('results-edge.json').write_text(json.dumps(rows,separators=(',',':')))

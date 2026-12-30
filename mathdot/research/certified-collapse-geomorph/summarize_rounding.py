import json,collections
for a in map(json.loads,open('rounding.jsonl')):
 q={}
 for x in a['rows']:
  k=(x['method'],x['t']);r=q.setdefault(k,{z:0 for z in ['affected','suspect','nonpositive','intended_removed','surviving_nonpositive','negative','end_mismatch','max_remaining_m']})
  for z in r:
   if z=='max_remaining_m':r[z]=max(r[z],x[z])
   else:r[z]+=x[z]
 for (method,t),r in q.items():print(json.dumps(dict(kind=a['kind'],tier=a['tier'],method=method,t=t,**r)))


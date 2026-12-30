import json
with open('decode_jobs.txt','w') as f:
 for r in map(json.loads,open('results2.jsonl')):
  if r.get('refused'):continue
  a=min(r['patches'],key=lambda x:x['bytes'])['allowed'];base=f"{r['kind']}_{r['seed']}"
  print(f'patch_{base}_{len(a)}_{a[0]}.bin canonical_{base}.bin',file=f)
with open('normal_jobs.txt','w') as f:
 for r in map(json.loads,open('normals2.jsonl')):
  b=min(r['norm_options'],key=lambda x:x['bytes']);a=b['allowed'];base=f"{r['kind']}_{r['seed']}"
  if b['bytes']<r['norm_raw_unique']:print(f'normal_{base}_{len(a)}_{a[0]}.bin canonical_normal_{base}.bin',file=f)

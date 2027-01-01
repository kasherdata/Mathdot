import numpy as np,json
D=json.load(open('native.json'));rows=D['rows'];tot={};winners={};stats={}
families={}
for row in rows:
 c=row['candidates'];baseline=c[0]
 options={}
 for k in c:
  if k['accepted'] and k['bytes']<row['raw_bytes']:
   if k['mode'] not in options or k['bytes']<options[k['mode']]['bytes']:options[k['mode']]=k
  tot.setdefault(k['mode'],[0,0]);tot[k['mode']][0]+=k['accepted'];tot[k['mode']][1]+=1
 best=min(options.values(),key=lambda x:x['bytes']) if options else {'mode':'raw','bytes':row['raw_bytes'],'fps':0}
 winners[best['mode']]=winners.get(best['mode'],0)+1
 fam=row['family'];families.setdefault(fam,[]).append((row,options,best))
 print(row['name'],'raw',row['raw_bytes'],'raw roundtrip dense',[x['dense'] for x in row['raw_roundtrip']['tracks']],'default',baseline['bytes'],baseline['accepted'],'dense',[x['dense'] for x in baseline['tracks']],'dups',[x['duplicates'] for x in baseline['tracks']], 'best',best['mode'],best['fps'],best['bytes'],'accepted modes',{k:(v['fps'],v['bytes']) for k,v in options.items()})
for fam,r in families.items():
 print('family',fam,'raw bytes total',sum(x[0]['raw_bytes'] for x in r),'selected bytes',sum(x[2]['bytes'] for x in r),'default pass',sum(x[0]['candidates'][0]['accepted'] for x in r),'selected nonraw',sum(x[2]['mode']!='raw' for x in r))
E=[r for r in rows if r['mode']=='linear']
for k in ['original','bracket','uniform','opt_original','opt_bracket','opt_raw','rdp_original','rdp_bracket','rdp_raw','mdopt_original','mdopt_bracket','mdopt_raw']:
 rr=[min([x for x in r['candidates'] if x['mode']==k and x['accepted'] and x['bytes']<r['raw_bytes']],key=lambda x:x['bytes'],default={'bytes':r['raw_bytes'],'mode':'raw'}) for r in E]
 print('method',k,'accepted smaller clips',sum(x['mode']!='raw' for x in rr),'sum bytes incl raw fallback',sum(x['bytes'] for x in rr))
print('accepted configs/total',tot,'final winners',winners)
print('all eligible raw source bytes',sum(r['raw_bytes'] for r in E),'adaptive chosen bytes',sum(x[2]['bytes'] for f,rr in families.items() if f!=6 for x in rr),'default accepted',sum(r['candidates'][0]['accepted'] for r in E))
# GPU/render not involved: exact-real line model plus empirical native sample residual.
maxmodel=max(x['model_residual'] for r in E for c in r['candidates'] if c['accepted'] for x in c['tracks']+c['original_tracks'])
maxknot_over=max(x['dense']-x['knot'] for r in E for c in r['candidates'] if c['accepted'] for x in c['tracks']+c['original_tracks'])
print('accepted native model residual max',maxmodel,'dense over union knot max',maxknot_over,'raw diagnostic above1e-7',D['raw_roundtrip_over_tiny'])

print('total configurations',sum(len(r['candidates']) for r in rows),'reversal control',D['optimizer_reversal_control'])

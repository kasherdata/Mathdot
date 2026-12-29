import csv,json,hashlib
r=list(csv.DictReader(open('shadow.csv')));ints=['N','shape','style','lod','old_tri','old_unique','hull','candidate_tri','candidate_unique','strong_tri','strong_unique','strong_cert','old_cert','ideal_mask','float_mask','float_D16','float_D24','float_D32','receiver1','receiver4','covered','clamp_D24']
for q in r:
 for k in q:q[k]=int(q[k]) if k in ints else float(q[k])
def cohort(q):
 q=[a for a in q if a['old_cert']]
 s={k:sum(a[k]for a in q)for k in ['old_tri','old_unique','candidate_tri','candidate_unique','strong_tri','strong_unique','strong_cert','ideal_mask','float_mask','float_D16','float_D24','float_D32','receiver1','receiver4','covered','clamp_D24']}
 s.update({k:max(a[k]for a in q)for k in ['ideal_maxdepth','float_maxdepth','clamp_maxdepth']})
 s['rows']=len(q);s['strong_same_min']=sum(a['strong_cert'] and a['strong_tri']==a['candidate_tri']for a in q);return s
sweep=list(csv.DictReader(open('shadow-strong.csv')));sweep_result={}
for lim in sorted(set(a['target_error']for a in sweep)):
 for opts in sorted(set(a['opts']for a in sweep)):
  q=[a for a in sweep if a['target_error']==lim and a['opts']==opts];sweep_result[f'{lim}:{opts}']={'rows':len(q),'valid':sum(int(a['cert'])for a in q),'new_tri':sum(int(a['new_tri'])for a in q),'reached_min':sum(int(a['new_tri'])==int(a['min_tri'])for a in q)}
out={'raw_sha256':{p:hashlib.sha256(open(p,'rb').read()).hexdigest()for p in ['shadow.csv','shadow-strong.csv']},'all':cohort(r),'lod0':cohort([a for a in r if a['lod']==0]),'last':cohort([max([a for a in r if (a['N'],a['shape'],a['style'])==g],key=lambda a:a['lod'])for g in set((a['N'],a['shape'],a['style'])for a in r)]),'strong_sweep':sweep_result}
print(json.dumps(out,indent=2))

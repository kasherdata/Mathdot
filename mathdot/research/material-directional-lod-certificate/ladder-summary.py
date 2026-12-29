import csv,statistics,json
r=list(csv.DictReader(open('ladder.csv')))
for q in r:
 for k in ['warp','seed','material','mode','target','triangles','unique_vertices','common_samples']:q[k]=int(q[k])
 for k in ['screen_rmse','texture_rmse','silhouette_mismatch','lod_error']:q[k]=float(q[k])
groups={}
for q in r:groups.setdefault((q['warp'],q['seed'],q['material']),{}).setdefault(q['mode'],{})[q['target']]=q
for baseline in [0,1,2,3]:
 for target in [1024,512,256]:
  wins=reject=work=verts=bwork=bverts=0
  for g in groups.values():
   b=g[baseline][target];eligible=[x for x in g[4].values() if x['screen_rmse']<=b['screen_rmse']+1e-10 and x['texture_rmse']<=b['texture_rmse']+1e-10 and x['triangles']<=b['triangles'] and x['silhouette_mismatch']<=b['silhouette_mismatch'] and x['common_samples']==b['common_samples']]
   bwork+=b['triangles'];bverts+=b['unique_vertices']
   c=min(eligible,key=lambda x:x['triangles']) if eligible else b
   reject+=not eligible;wins+=c['triangles']<b['triangles'];work+=c['triangles'];verts+=c['unique_vertices']
  print(baseline,target,'N',len(groups),'fallback',reject,'fewer',wins,'tri reduction',round(1-work/bwork,4),'unique reduction',round(1-verts/bverts,4))
print('strong Pareto: compared to best isotropic/normal candidate at target (lowest screen RMSE)')
for target in [1024,512,256]:
 wins=reject=work=verts=bwork=bverts=0
 for g in groups.values():
  b=min((g[m][target] for m in range(4)),key=lambda x:x['screen_rmse'])
  eligible=[x for x in g[4].values() if x['screen_rmse']<=b['screen_rmse']+1e-10 and x['texture_rmse']<=b['texture_rmse']+1e-10 and x['triangles']<=b['triangles'] and x['silhouette_mismatch']<=b['silhouette_mismatch'] and x['common_samples']==b['common_samples']]
  bwork+=b['triangles'];bverts+=b['unique_vertices'];c=min(eligible,key=lambda x:x['triangles']) if eligible else b
  reject+=not eligible;wins+=c['triangles']<b['triangles'];work+=c['triangles'];verts+=c['unique_vertices']
 print(target,len(groups),reject,wins,round(1-work/bwork,4),round(1-verts/bverts,4))

import csv,hashlib,io,json,statistics
from pathlib import Path
def parse(path):
 r=list(csv.DictReader(open(path)))
 ints={'geom','warp','seed','material','mode','stage','triangles','common','valid','tested_pairs','overlay_points','observed_violation'}
 for a in r:
  for k,v in a.items():a[k]=int(v) if k in ints else float(v)
 return r
def hash_nontiming(path):
 src=list(csv.DictReader(open(path))); fields=[x for x in src[0] if x!='import_ms']; out=io.StringIO();w=csv.DictWriter(out,fields,lineterminator='\n');w.writeheader();w.writerows([{k:x[k] for k in fields}for x in src]);return hashlib.sha256(out.getvalue().encode()).hexdigest()
def report(path,held):
 r=parse(path);D={(a['geom'],a['warp'],a['seed'],a['material'],a['stage'],a['mode']):a for a in r}; out={'rows':len(r),'deterministic_metrics_sha256_excluding_import_ms':hash_nontiming(path),'cohorts':{}}
 cohorts=[('all',lambda a:True),('warped_stripe_plane',lambda a:a['geom']==0 and a['warp']>0 and a['material']<3),('warped_stripe_curved',lambda a:a['geom']>0 and a['warp']>0 and a['material']<3),('warped_cross',lambda a:a['warp']>0 and a['material']==3),('warped_constant',lambda a:a['warp']>0 and a['material']==4),('affine',lambda a:a['warp']==0)]
 for label,test in cohorts:
  qq=[a for a in r if test(a) and a['mode']==4]
  if not qq:continue
  o={'mode_stats':{},'paired_candidate':{}}
  for mode in range(5):
   q=[a for a in r if test(a) and a['mode']==mode]
   o['mode_stats'][str(mode)]={'N':len(q),**{k:statistics.mean(a[k]for a in q)for k in ['triangles','texture_rmse','screen_rmse','normal_vec_rmse','spec_rmse','depth_rmse','silhouette_mismatch','lod_error','import_ms']}}
   if mode==4:continue
   p=[(a,D[(a['geom'],a['warp'],a['seed'],a['material'],a['stage'],mode)])for a in qq]
   o['paired_candidate'][str(mode)]={'same_triangles':sum(a['triangles']==b['triangles']for a,b in p),'screen_better':sum(a['screen_rmse']<b['screen_rmse']-1e-7 for a,b in p),'screen_worse':sum(a['screen_rmse']>b['screen_rmse']+1e-7 for a,b in p)}
  out['cohorts'][label]=o
 if held:
  out['source_selector_average_triangles']={}
  for w in [48,96,192,512,1080,1920]:
   by={}
   for mode in range(5):
    sel={}
    for a in r:
     if a['geom'] or a['warp']==0 or a['material']>=3 or a['mode']!=mode:continue
     k=(a['warp'],a['seed'],a['material']);sel.setdefault(k,2048)
     if a['lod_error']<=2.75/w:sel[k]=a['triangles']
    by[str(mode)]=statistics.mean(sel.values())
   out['source_selector_average_triangles'][str(w)]=by
 return out
def overlay_report(path):
 r=parse(path);D={(a['warp'],a['seed'],a['material'],a['stage'],a['mode']):a for a in r};o={'rows':len(r),'deterministic_metrics_sha256':hash_nontiming(path),'violations_total':sum(a['observed_violation']for a in r),'mode_stats':{},'paired_candidate':{}}
 for m in range(5):
  q=[a for a in r if a['mode']==m]
  o['mode_stats'][str(m)]={'N':len(q),'valid':sum(a['valid']for a in q),**{k:statistics.mean(a[k]for a in q)for k in ['max_dominant_uv','max_uv','max_tex_lipschitz_bound','max_observed_tex','tested_pairs','overlay_points']}}
  if m==4:continue
  p=[(a,D[(a['warp'],a['seed'],a['material'],a['stage'],m)])for a in r if a['mode']==4]
  o['paired_candidate'][str(m)]={metric:{'better':sum(a[metric]<b[metric]-1e-9 for a,b in p),'worse':sum(a[metric]>b[metric]+1e-9 for a,b in p)}for metric in ['max_tex_lipschitz_bound','max_observed_tex','max_uv']}
 return o
print(json.dumps({'primary':report('results.csv',False),'heldout':report('heldout.csv',True),'overlay':overlay_report('overlay.csv')},indent=2))

"""Strong same-mean draw count ordinary late abrupt switch (fine for every morph-active frame)."""
from pathlib import Path
import json,numpy as np
import run as r
from morph import build
ROOT=Path(__file__).parent
def main():
 src=json.loads((ROOT/'results/results.json').read_text());data,_=build();fine=r.setmesh(2,data,'fine');coarse=r.setmesh(0,data,'coarse');n=src['sample_size'];aa=int(np.sqrt(src['AA']));prev=None;records=[]
 for i,p in enumerate(src['path']):
  s=r.alpha(p[2]);F=r.down(r.render(2,p,n,aa,True),n,aa)
  A=F if s>0 else r.down(r.render(0,p,n,aa,True),n,aa);m=r.metric(A,F);d=r.tone(A[0])-r.tone(F[0]);m['motion_error_RMS']=float(np.sqrt(np.mean((d-prev)**2))) if prev is not None else None;prev=d
  records.append({'alpha':s,'metric':m,'triangles':fine['triangles'] if s>0 else coarse['triangles']})
 rows=[z['metric'] for z in records];tr=[i for i,z in enumerate(records) if 0<z['alpha']<1];mo=[i for i in range(1,len(records)) if records[i]['alpha']!=records[i-1]['alpha'] and (i in tr or i-1 in tr)]
 summary={'mean_RGB_RMS':float(np.mean([x['rgb_RMS'] for x in rows])),'mean_coverage_IoU':float(np.mean([x['coverage_IoU'] for x in rows])),'transition_mean_RGB_RMS':float(np.mean([rows[i]['rgb_RMS'] for i in tr])),'transition_motion_RMS':float(np.mean([rows[i]['motion_error_RMS'] for i in mo])),'transition_motion_max':float(np.max([rows[i]['motion_error_RMS'] for i in mo])),'triangle_mean':float(np.mean([z['triangles'] for z in records]))}
 assert summary['triangle_mean']==src['summary']['morph']['triangle_mean']
 result={'summary':summary,'records':records,'note':'Identical triangle draw count per frame as geomorph. Always fine until the transition completes, then abrupt low geometry; no additional parent vertex streams.'}
 (ROOT/'results/equal-work.json').write_text(json.dumps(result,indent=2));print(result['summary'])
if __name__=='__main__':main()

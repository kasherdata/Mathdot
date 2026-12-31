"""Independent closure of preflight, FP32 signed-area sampled checks, and standard QEM fade comparison."""
from pathlib import Path
import json,numpy as np,time
import run as r
from morph import build,merge,gate,indices,mapped,reframe,rings
from author import shape,norm
ROOT=Path(__file__).parent
def preflight(fine_id,coarse_id,fine_tag,coarse_tag,F,L):
 # Explicit authored provenance, material and ordered nested parameter chart, not geometric nearest match.
 if fine_id!=coarse_id or fine_tag!=coarse_tag:return False
 if F.ndim!=3 or L.ndim!=3 or F.shape[-1]!=6 or L.shape[-1]!=6:return False
 if F.shape[0]!=2*L.shape[0] or F.shape[1]!=2*L.shape[1]:return False
 return bool(np.isfinite(F).all() and np.array_equal(F[::2,::2],L))
def main():
 src=json.loads((ROOT/'results/results.json').read_text());t,ids,_=shape(2);raw=rings(t,ids,16)
 controls={'positive':0,'wrong_id_refused':0,'wrong_material_tag_refused':0,'wrong_order_refused':0,'wrong_sample_refused':0,'wrong_dimensions_refused':0}
 for k,x in raw.items():
  F,_=reframe(x);L=F[::2,::2].copy();tag=(k%4,'closed_tube_chart_v1')
  tests=[preflight(k,k,tag,tag,F,L),not preflight(k,k+4,tag,tag,F,L),not preflight(k,k,tag,((k+1)%4,'closed_tube_chart_v1'),F,L),not preflight(k,k,tag,tag,F,np.roll(L,1,axis=1)),not preflight(k,k,tag,tag,F,L+1e-7),not preflight(k,k,tag,tag,F,L[:-1])]
  assert all(tests)
  for n,ok in zip(controls,tests):controls[n]+=int(ok)
 data,meta=build();count=0;bad=0;worst=np.inf
 for k,A,B,c,Q in data:
  A0=A[...,:3];B0=B[...,:3];C0=np.cross(A0[:,1]-A0[:,0],A0[:,2]-A0[:,0]);Ce=np.cross(B0[:,1]-B0[:,0],B0[:,2]-B0[:,0]);N=norm(norm(C0)+norm(Ce));scale=np.maximum(1e-12,1e-5*np.maximum(np.sum(C0*N,-1),np.sum(Ce*N,-1)))
  for s in np.linspace(0,1,33):
   # Actual quantized FP32 position samples, cross evaluated in FP64 to isolate stored-coordinate rounding.
   P=(A0*(1-s)+B0*s).astype(np.float32).astype(float);C=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);q=np.sum(C*N,-1);count+=len(q);bad+=int(np.sum(q<=0));worst=min(worst,float(np.min(q/scale)))
 print('independent preflight',controls,'sampled area',count,bad,worst,flush=True)
 fine=r.setmesh(2,data,'fine');qem=r.setmesh(3,data,'qem');n=src['sample_size'];aa=int(np.sqrt(src['AA']));prev={};records=[]
 for i,p in enumerate(src['path']):
  s=r.alpha(p[2]);F=r.render(2,p,n,aa,True);Q=r.render(3,p,n,aa,True);ref=r.down(F,n,aa);rec={}
  for mode in ('dither','temporal_dither','linear'):
   im=r.down(r.fade(Q,F,s,n,aa,mode,i),n,aa);met=r.metric(im,ref);d=r.tone(im[0])-r.tone(ref[0])
   met['motion_error_RMS']=float(np.sqrt(np.mean((d-prev[mode])**2))) if mode in prev else None;prev[mode]=d;rec[mode]=met
  records.append({'alpha':s,'metrics':rec});print('QEMFADE',i,round(s,3),[(k,round(v['rgb_RMS'],5)) for k,v in rec.items()],flush=True)
 summary={}
 for mode in ('dither','temporal_dither','linear'):
  rows=[z['metrics'][mode] for z in records];tr=[i for i,z in enumerate(records) if 0<z['alpha']<1];mo=[i for i in range(1,len(records)) if records[i]['alpha']!=records[i-1]['alpha'] and (i in tr or i-1 in tr)]
  summary[mode]={'mean_RGB_RMS':float(np.mean([x['rgb_RMS'] for x in rows])),'mean_coverage_IoU':float(np.mean([x['coverage_IoU'] for x in rows])),'transition_mean_RGB_RMS':float(np.mean([rows[i]['rgb_RMS'] for i in tr])),'transition_motion_RMS':float(np.mean([rows[i]['motion_error_RMS'] for i in mo])),'transition_motion_max':float(np.max([rows[i]['motion_error_RMS'] for i in mo]))}
 result={'preflight_negative_tests':controls,'FP32_quantized_position_area_samples':count,'nonpositive_sample_count':bad,'min_margin_ratio':worst,'QEM_fade_summary':summary,'QEM_fade_records':records}
 (ROOT/'results/strong-controls.json').write_text(json.dumps(result,indent=2));print('SUMMARY',summary,flush=True)
if __name__=='__main__':main()

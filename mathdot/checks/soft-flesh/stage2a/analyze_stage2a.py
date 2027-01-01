#!/usr/bin/env python3
'''Compare real native display traces for opt-in planar-interface study.
Do not certify synchronous GPU or exact surface from asynchronous frames.
'''
import argparse,json,hashlib,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'project'))
from soft_body_stage1_metrics import load_case

def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(p.read_text())
def compare_zero(a,b):
 ma,fa,ra,va,ha=load_case(a);mb,fb,rb,vb,hb=load_case(b);identical_rest=digest(a/'cage_points.f32')==digest(b/'cage_points.f32');identical_trace=digest(a/'moves.f32')==digest(b/'moves.f32');matching_shape=va.shape==vb.shape and ra.shape==rb.shape
 out={'rest_byte_identical':identical_rest,'trace_byte_identical':identical_trace,'matching_shape':matching_shape,'candidate_sha':digest(a/'moves.f32'),'legacy_sha':digest(b/'moves.f32'),'scope':'observed asynchronous native display frames; source frame IDs unavailable'}
 if matching_shape:
  per_frame=[float(np.max(np.abs(va[i].astype(np.float64)-vb[i]))) for i in range(len(va))];out.update(max_observed_component_delta_m=max(per_frame),exact_observed_frames=sum(x==0. for x in per_frame),frames=len(per_frame),loaded_delta_m=per_frame[round(2.8*ma['fps'])])
 return out

def optin(folder,baseline=None):
 m,rows,rest,moves,h=load_case(folder);pre=read(folder/'stage2_preflight.json');final=read(folder/'stage2_final.json');ids=np.asarray(pre['glide_indices'],np.int64);assert len(ids)==len(set(ids.tolist())) and all((0<=ids)&(ids<len(rest)))
 out={'requested':pre['glide'],'part_neck':pre['glide_neck'],'recipe':pre['recipe'],'expect':pre['expect'],'initial':{k:v for k,v in pre['info'].items() if k.startswith('glide_')},'final':{k:v for k,v in final['info'].items() if k.startswith('glide_')},'selected_points':len(ids),'scope':'display displacement in rest plane coordinates, not physical interface contact certification'}
 steps=[r.get('glide_dispatched_steps',0) for r in rows];out['monotonic_submitted_glide_steps']=all(b>=a for a,b in zip(steps,steps[1:]));out['submitted_glide_steps_first_last']=[steps[0],steps[-1]]
 if pre['expect']=='active':assert steps[-1]>steps[0] and out['monotonic_submitted_glide_steps'] and not out['final'].get('glide_refused',False)
 if pre['expect'] in ['off','refused']:assert max(steps)==0
 if pre['expect']=='later_refused':
  first=next((i for i,r in enumerate(rows) if r.get('glide_refused',False)),None);out['refusal_first_observed_frame']=first;assert first is not None and all(r.get('glide_refused',False) for r in rows[first:]);out['post_refusal_submissions_after_two_observed_frames']=max(steps[first+2:],default=steps[-1])-steps[min(first+2,len(steps)-1)]
  assert out['post_refusal_submissions_after_two_observed_frames']==0
 if len(ids):
  x=np.asarray(moves[:,ids,:],np.float64);normal=x[:,:,2];tangent=np.linalg.norm(x[:,:,:2],axis=2);travel=np.linalg.norm(x,axis=2);k=round(2.8*m['fps']);out.update(normal_max_abs_m=float(np.abs(normal).max()),normal_min_m=float(normal.min()),normal_max_m=float(normal.max()),tangent_peak_m=float(tangent.max()),total_travel_peak_m=float(travel.max()),loaded_normal_rms_m=float(np.sqrt(np.mean(normal[k]**2))),loaded_tangent_rms_m=float(np.sqrt(np.mean(tangent[k]**2))))
  if baseline is not None:
   bm,br,bp,bv,bh=load_case(baseline)
   if np.array_equal(rest,bp) and moves.shape==bv.shape:
    bx=np.asarray(bv[:,ids,:],np.float64);bn=bx[:,:,2];bt=np.linalg.norm(bx[:,:,:2],axis=2);out['same_cage_baseline']={'normal_max_abs_m':float(np.abs(bn).max()),'tangent_peak_m':float(bt.max()),'loaded_normal_rms_m':float(np.sqrt(np.mean(bn[k]**2))),'loaded_tangent_rms_m':float(np.sqrt(np.mean(bt[k]**2))),'peak_abs_normal_delta_m':float(np.max(np.abs(normal-bn)))}
 metrics=read(folder/'metrics.json');out['acceptance_proxy']=metrics['acceptance'];out['performance_proxy']=metrics['performance_proxy'];out['pads']=[{k:v for k,v in p.items() if k in ('volume_min_ratio','volume_max_ratio','peak_centroid_shift_m','peak_hanging_ratio','peak_stretch_mean_top5pct','peak_cap_abs_z_m','rest_after_motion_end_s','key_frames')} for p in metrics['pad_summaries']]
 return out

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);args=p.parse_args();root=args.root;result={'scope':'native linked software Vulkan Forward+ readbacks; no hardware performance claim; stage2A provisional','zero':{},'repeat_zero':{},'optin':{},'legacy_numeric':{},'missing':[]}
 for case in ('standing','lean75','inverted','front_press','side_press','sudden_stop'):
  a=root/'candidate'/'zero'/case;b=root/'legacy'/'zero'/case
  if (a/'manifest.json').is_file() and (b/'manifest.json').is_file():result['zero'][case]=compare_zero(a,b)
  else:result['missing'].append('zero/'+case)
 for case in ('lean75',):
  a=root/'candidate'/'zero'/case;b=root/'candidate'/'zero-repeat'/case
  if (a/'manifest.json').is_file() and (b/'manifest.json').is_file():result['repeat_zero'][case]=compare_zero(a,b)
 for d in sorted((root/'candidate'/'optin').glob('*')):
  if (d/'manifest.json').is_file() and (d/'metrics.json').is_file():
   m=read(d/'manifest.json');baseline=root/'candidate'/'zero'/m['scenario'];result['optin'][d.name]=optin(d,baseline if (baseline/'manifest.json').is_file() else None)
  else:result['missing'].append('candidate optin/'+d.name)
 for case in ('stomp','shake','squeezed-forearm','ball','lean-fast-gesture'):
  a=root/'candidate'/'legacy'/case/'metrics.json';b=root/'legacy'/'legacy'/case/'metrics.json'
  if a.is_file() and b.is_file():
   x,y=read(a),read(b);result['legacy_numeric'][case]={'rest_byte_identical':x['rest_sha256']==y['rest_sha256'],'motion_byte_identical':x['raw_sha256']==y['raw_sha256'],'points':x['points'],'candidate_frames':x['frames'],'legacy_frames':y['frames'],'candidate_peak_m':x['peak_max_m'],'legacy_peak_m':y['peak_max_m'],'candidate_peak_rms_m':x['peak_rms_m'],'legacy_peak_rms_m':y['peak_rms_m']}
  else:result['missing'].append('legacy/'+case)
 result['all_observed_zero_traces_exact']=len(result['zero'])==6 and all(v['rest_byte_identical'] and v['trace_byte_identical'] for v in result['zero'].values())
 result['all_observed_legacy_traces_exact']=len(result['legacy_numeric'])==5 and all(v['rest_byte_identical'] and v['motion_byte_identical'] for v in result['legacy_numeric'].values())
 (root/'stage2a-report.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print('STAGE2A_REPORT',json.dumps({k:result[k] for k in ['all_observed_zero_traces_exact','all_observed_legacy_traces_exact','missing']},indent=2));print('Candidate cases',len(result['optin']),'No claim of full repair.')

"""Analyze actual RD probe binaries and scene frame receipts, no fabricated data."""
import sys,json,statistics
from pathlib import Path
import numpy as np
P=Path(sys.argv[1]);mode=sys.argv[2] if len(sys.argv)>2 else 'rd'
if mode=='rd':
 receipt=json.loads((P/'receipt.json').read_text());a=np.fromfile(P/'probe.bin',dtype='<f4').reshape(-1,40).astype(float);assert len(a)==receipt['count'] and np.isfinite(a).all()
 def stat(z):return {'max':float(np.max(abs(z),initial=0)),'p99':float(np.percentile(abs(z),99)) if len(z) else None,'rms':float(np.sqrt(np.mean(z*z))) if len(z) else None}
 def angle(x,y):
  a=np.concatenate((-x,np.ones((len(x),1))),-1);b=np.concatenate((-y,np.ones((len(y),1))),-1);a/=np.linalg.norm(a,axis=-1,keepdims=True);b/=np.linalg.norm(b,axis=-1,keepdims=True)
  return np.degrees(np.arccos(np.clip((a*b).sum(-1),-1,1)))
 out={'receipt':receipt,'groups':{}}
 for tag in range(5):
  r=a[a[:,3]==tag];d={'rows':len(r),'affine_minus_decoded_native':stat(r[:,8]-r[:,9]),'affine_minus_source_native':stat(r[:,8]-r[:,10]),'BC4_minus_source':stat(r[:,11]-r[:,10]),'BC4_opt_minus_source':stat(r[:,12]-r[:,10]),'BC5_minus_source':stat(r[:,13]-r[:,10]),'native_route_minus_source':stat(r[:,14]-r[:,10]),'source_repeat_minus_clamp':stat(r[:,10]-r[:,15]),'matched_8tap_affine_minus_decoded':stat(r[:,16]-r[:,17]),'matched_8tap_affine_minus_source':stat(r[:,16]-r[:,18]),'hardware_aniso_decoded_minus_source':stat(r[:,21]-r[:,20]),'affine_8tap_vs_hardware_aniso_source_different_filter':stat(r[:,16]-r[:,20]),'normal_affine_vs_decoded_deg':stat(angle(r[:,24:26],r[:,26:28])),'normal_affine_vs_source_deg':stat(angle(r[:,24:26],r[:,28:30])),'motion_affine_minus_decoded':stat(r[:,30]-r[:,31]),'motion_affine_minus_source':stat(r[:,30]-r[:,38]),'interior_flags_mean':r[:,36:38].mean(0).tolist()}
  if tag==0:d['point_uint16_count_mismatches_vs_decoded']=int(np.sum(np.rint(r[:,8]*65535)!=np.rint(r[:,9]*65535)))
  p=r[r[:,32]>=0]
  if len(p):
   amp=.1 if receipt['profile']=='fine' else .02;scale=amp*np.tan(np.radians(75))*128
   d['pom_shift_texels_affine_vs_decoded']=stat((p[:,32]-p[:,33])*scale);d['pom_shift_texels_affine_vs_source']=stat((p[:,32]-p[:,34])*scale)
  out['groups'][str(tag)]=d
 if receipt.get('case')=='clamp':
  base=a[(a[:,3]==0)&(a[:,2]==0)]
  out['clamp_guard_base']={'rows':len(base),'interior_should_be_zero':int(np.sum(base[:,36]!=0)),'all_fallback':bool(np.all(base[:,36]==0))}
 out['recommendation']='Inspect actual device filters: point count errors must be zero; source height and normal errors at each tag must satisfy declared material budget with explicit quantization margin. No exact native continuous filter claim. Matched 8tap and actual textureGrad compare different shapes.'
 for b in receipt.get('bench',[]):
  b['median_submit_sync_wall_ms']=statistics.median(x['submit_sync_wall_ms'] for x in b['trials'])
 print(json.dumps(out,indent=2))
else:
 groups={}
 for p in sorted(P.rglob('frames.json')):
  r=json.loads(p.read_text());g=np.array([x['gpu_ms'] for x in r['rows']]);ok=r.get('gpu_timing_available') and np.isfinite(g).all() and np.mean(g>0)>=.9
  key=(r['case'],r['op'],r['grid'],r['driver'],r['adapter'],r['tier'],str(r['engine']),tuple(r['resolution']))
  groups.setdefault(str(key),[]).append({'file':str(p),'valid_gpu':bool(ok),'median_gpu_ms':float(np.median(g[g>0])) if ok else None,'p95_gpu_ms':float(np.percentile(g[g>0],95)) if ok else None,'median_wall_ms':statistics.median(x['wall_ms'] for x in r['rows'])})
 print(json.dumps(groups,indent=2))

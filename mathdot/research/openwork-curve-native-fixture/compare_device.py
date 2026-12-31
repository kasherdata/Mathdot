"""Read completed explicit device matrix, compare against matched fine beauty/mask frames; no engine execution."""
from pathlib import Path
import argparse,json,numpy as np
from PIL import Image
def meanf(a):return float(np.mean(a))
def main():
 p=argparse.ArgumentParser();p.add_argument('root');a=p.parse_args();root=Path(a.root);rows={};format_parity={}
 for path in sorted(root.glob('*_timing')):
  if not (path/'timing.json').exists():continue
  b=json.loads((path/'timing.json').read_text());prefix=path.name.removesuffix('_timing');tier,opts=prefix.split('_a',1);ref=f'fine_a{opts}'
  if b['failures']:raise SystemExit(f'{prefix}: failed render')
  raw=b['frames'];tim={k: {'median':float(np.median([q[k] for q in raw])),'p95':float(np.quantile([q[k] for q in raw],.95))} for k in ('wall_frame_usec','viewport_cpu_ms','viewport_gpu_ms','visible_primitives','shadow_primitives','visible_draw_calls')}
  img=[];last=None
  for f in sorted((root/(prefix+'_beauty')).glob('frame_*.png')):
   r=root/(ref+'_beauty')/f.name
   if not r.exists():continue
   x=np.asarray(Image.open(f).convert('RGB'),np.float32)/255;y=np.asarray(Image.open(r).convert('RGB'),np.float32)/255;diff=x-y
   fm=root/(prefix+'_mask')/f.name;rm=root/(ref+'_mask')/f.name
   if fm.exists() and rm.exists():
    u=np.asarray(Image.open(fm).convert('L'),float)/255;v=np.asarray(Image.open(rm).convert('L'),float)/255
    roi=(u+v)>0.04;coverage=float(np.minimum(u,v).sum()/max(1e-12,np.maximum(u,v).sum()))
   else:roi=np.ones(x.shape[:2],bool);coverage=None
   img.append({'frame':f.name,'whole_RGB_RMS':float(np.sqrt(np.mean(diff*diff))),'roi_RGB_RMS':float(np.sqrt(np.mean(diff[roi]**2))) if np.any(roi) else None,'roi_p99_abs':float(np.quantile(abs(diff[roi]),.99)) if np.any(roi) else None,'coverage_IoU':coverage,'sparse_motion_residual_RMS':float(np.sqrt(np.mean((diff-last)**2))) if last is not None else None})
   last=diff
  rows[prefix]={'backend':b['driver'],'timing':tim,'matched_quality':img,'tier':b['tier'],'shadow':b['shadow'],'count':b['count']}
 # Independent raw/attribute parity at the same geometry tier when both runs exist.
 for path in sorted(root.glob('*_a1_s*_beauty')):
  prefix=path.name.removesuffix('_beauty');raw=root/path.name.replace('_a1_s','_a0_s')
  if not raw.is_dir():continue
  rec=[]
  for f in sorted(path.glob('frame_*.png')):
   q=raw/f.name
   if not q.exists():continue
   x=np.asarray(Image.open(f).convert('RGB'),np.float32)/255;y=np.asarray(Image.open(q).convert('RGB'),np.float32)/255;diff=x-y
   fm=root/(prefix+'_mask')/f.name;rm=root/(prefix.replace('_a1_s','_a0_s')+'_mask')/f.name
   if fm.exists() and rm.exists():
    u=np.asarray(Image.open(fm).convert('L'),float)/255;v=np.asarray(Image.open(rm).convert('L'),float)/255;roi=(u+v)>0.04;coverage=float(np.minimum(u,v).sum()/max(1e-12,np.maximum(u,v).sum()))
   else:roi=np.ones(x.shape[:2],bool);coverage=None
   rms=float(np.sqrt(np.mean(diff[roi]**2))) if np.any(roi) else None;p99=float(np.quantile(abs(diff[roi]),.99)) if np.any(roi) else None
   rec.append({'frame':f.name,'roi_RGB_RMS':rms,'roi_p99_abs':p99,'coverage_IoU':coverage,'provisional_format_gate':bool(rms is not None and rms<=.01 and p99<=.05 and coverage is not None and coverage>=.995)})
  format_parity[prefix]=rec
 result={'tier_results':rows,'same_tier_format_parity':format_parity}
 (root/'device_comparison.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()

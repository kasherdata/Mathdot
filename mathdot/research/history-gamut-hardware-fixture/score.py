#!/usr/bin/env python3
"""Read back actual packet/frame outputs, report quality/timing separately; no GPU claims from CPU alone."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from prepare import MODES,cpu_resolve,CASES,SCENES
def tm(c):return c/(1+c)
def load_manifest(path):
    return json.loads((path/'manifest.json').read_text())
def read_data(root,entry):
    b=(root/entry['file']).read_bytes()
    if len(b)!=entry['bytes'] or hashlib.sha256(b).hexdigest()!=entry['sha256']:raise ValueError('input digest mismatch '+entry['file'])
    return np.frombuffer(b,dtype=np.dtype(entry['dtype'])).reshape(entry['shape'])
def packet_scores(inp,out,modes):
    m=load_manifest(inp);p=read_data(inp,m['packet']);results={}
    for mode in modes:
        path=out/f'packets-mode{mode:02}.bin'
        if not path.exists():raise FileNotFoundError(path)
        x=np.fromfile(path,'<f4').reshape(-1,3,4)
        assert len(x)==len(p)
        c,h,a=cpu_resolve(p,mode)
        truth=p[:,11,:3];r={}
        for k,name in enumerate(m['case_names']):
            q=(p[:,10,2]==k)
            if not q.any():continue
            good=np.isfinite(x[q,:2,:3]).all(axis=(1,2))&(x[q,:2,3]==1).all(axis=1)
            C=x[q,0,:3];H=x[q,1,:3];e0=np.abs(C[good]-c[q][good]);e1=np.abs(H[good]-h[q][good]);g=truth[q][good]
            r[name]={'count':int(q.sum()),'nonfinite':int((~good).sum()),'clip_max_abs':float(e0.max(initial=0)),'resolve_max_abs':float(e1.max(initial=0)),'clip_gt_1e-3':int(np.sum(e0>1e-3)),'clip_gt_1e-2':int(np.sum(e0>1e-2)),'resolve_gt_1e-2':int(np.sum(e1>1e-2)),'clip_truth_rms':float(np.sqrt(np.mean((C[good]-g)**2))) if good.any() else None,'resolved_truth_rms_tm':float(np.sqrt(np.mean((tm(H[good])-tm(g))**2))) if good.any() else None}
        # Fixed screening thresholds, not exact GPU arithmetic proof. Mode8 is raw-author diagnostic.
        results[str(mode)]={'cases':r,'status':'RAW_DIAGNOSTIC' if mode==8 else 'FAIL' if any(v['nonfinite'] or v['clip_gt_1e-2'] or v['resolve_gt_1e-2'] for v in r.values()) else 'SCREEN_PASS'}
    return results
def event_masks(ids,velocity):
    n,h,w=ids.shape;yy,xx=np.meshgrid(np.arange(h),np.arange(w),indexing='ij');ev=np.zeros_like(ids,dtype=bool)
    for t in range(1,n):
        ix=np.clip(np.floor(xx+.5+velocity[t,...,0]).astype(int),0,w-1);iy=np.clip(np.floor(yy+.5+velocity[t,...,1]).astype(int),0,h-1)
        ev[t]=ids[t]!=ids[t-1,iy,ix]
    return ev
def metrics(a,b,events):
    # Exact same tone transform as source, after decoding actual f16 outputs.
    invalid=int((~np.isfinite(a[...,:3]).all(axis=-1)|(a[...,3]!=1)).sum())
    if invalid:return {'rms':None,'temporal':None,'tail':None,'event_rms':None,'nonfinite_pixels':invalid}
    e=tm(a[8:,2:-2,2:-2,:3].astype(np.float64))-tm(b[8:,2:-2,2:-2,:3].astype(np.float64))
    sq=np.mean(e*e,axis=-1);k=max(1,sq.size//100);ev=events[8:,2:-2,2:-2]
    return {'rms':float(np.sqrt(sq.mean())),'temporal':float(np.sqrt(np.mean(np.diff(e,axis=0)**2))),'tail':float(np.sqrt(np.mean(np.partition(sq.ravel(),-k)[-k:]))),'event_rms':float(np.sqrt(sq[ev].mean())) if ev.any() else None,'nonfinite_pixels':int((~np.isfinite(a[...,:3]).all(axis=-1)|(a[...,3]!=1)).sum())}
def montage(out,name,ref,views):
    from PIL import Image,ImageDraw
    # Nearest enlargement is explicit, not another post-sharpen pass. Same display tone map.
    scale=5;h,w=ref.shape[1:3];labels=['reference']+list(views);times=[8,16,24,32,40,47]
    img=Image.new('RGB',(w*scale*len(labels),(h*scale+18)*len(times)+18),'black');d=ImageDraw.Draw(img)
    for i,k in enumerate(labels):d.text((i*w*scale+2,2),k,fill='white')
    for j,t in enumerate(times):
        for i,k in enumerate(labels):
            a=ref if k=='reference' else views[k]
            rgb=np.clip(tm(a[t,...,:3].astype(np.float32)),0,1)
            rgb=np.nan_to_num(rgb,nan=1.,posinf=1.,neginf=0.)
            tile=Image.fromarray((rgb*255+.5).astype('uint8')).resize((w*scale,h*scale),Image.Resampling.NEAREST)
            img.paste(tile,(i*w*scale,18+j*(h*scale+18)))
            d.text((i*w*scale+2,18+j*(h*scale+18)+h*scale),f'frame {t}',fill='white')
    img.save(out/(name+'-comparison.png'))
def frame_scores(inp,out,modes,scenes):
    m=load_manifest(inp);results={}
    for name in scenes:
        e=m['scene_files'][name];ref=read_data(inp,e['reference']);vel=read_data(inp,e['velocity']);ids=read_data(inp,e['ids']);events=event_masks(ids,vel)
        views={};scores={}
        for mode in modes:
            path=out/f'{name}-mode{mode:02}.rgba16f'
            if not path.exists():raise FileNotFoundError(path)
            a=np.fromfile(path,'<f2').reshape(ref.shape);views[str(mode)]=a
            scores[str(mode)]=metrics(a,ref,events)
        base=scores['0']
        for mode,s in scores.items():
            if s['nonfinite_pixels'] or base['nonfinite_pixels']:
                s.update(rms_ratio=None,temporal_ratio=None,tail_ratio=None,quality_screen='REFUSE');continue
            s['rms_ratio']=s['rms']/max(base['rms'],1e-12);s['temporal_ratio']=s['temporal']/max(base['temporal'],1e-12);s['tail_ratio']=s['tail']/max(base['tail'],1e-12)
            # No silent aggregate win: any temporal/tail >5% is explicit regression screen.
            s['quality_screen']='REFUSE' if s['temporal_ratio']>1.05 or s['tail_ratio']>1.05 else 'REVIEW_ONLY'
        montage(out,name,ref,{'native':views['0'],**{MODES[int(k)]:v for k,v in views.items() if k!='0'}})
        results[name]=scores
    return results
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--modes',type=int,nargs='+',default=[0,1,2,3,4,5,6,7,9,10,11,12,13]);p.add_argument('--scenes',nargs='*',default=[]);a=p.parse_args()
    result={'packet':packet_scores(a.input,a.out,a.modes),'frames':frame_scores(a.input,a.out,a.modes,a.scenes)}
    (a.out/'score.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

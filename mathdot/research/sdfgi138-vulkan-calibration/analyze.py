import json, math, sys, statistics, hashlib
from pathlib import Path
root=Path(sys.argv[1])
C=[[.25,.25,.25],[.6,.22,.1],[.48,.48,.48],[.18,.58,.30],[.70,.3,.5]]
N=[[0,0,1],[0,.8,.6],[.8,0,.6],[0,-.8,.6],[-.8,0,.6]]
V=[.7671375274658203,.3046588897705078,.7076339721679688,.9858665466308594,.6887912750244141]
a=[.55,.8,-.24];a=[x/math.hypot(*a) for x in a]
def inv(v): return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def srgb(v):return 12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055
def quant(p):return [[round(v*255) for v in row] for row in p]
def maxdiff(a,b):return max(abs(x-y) for u,v in zip(a,b) for x,y in zip(u,v))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readlog(p):
    b=p.read_bytes()
    s=b.decode('utf-16') if b.startswith((b'\xff\xfe',b'\xfe\xff')) else b.decode('utf-8-sig')
    l=[x for x in s.splitlines() if x.startswith('SDFGI_PROBE=')]
    return (json.loads(l[-1][12:]),s) if l else (None,s)
cases={};raw={}
for log in sorted(root.glob('*.log')):
    j,logtext=readlog(log)
    if j is None:continue
    tag=log.stem;raw[tag]=j
    rec=j['records'][-1];p=rec['panels'];case=j['case'];energy=j.get('energy',.4);drift=max(maxdiff(quant(r['panels']),quant(p)) for r in j['records'])
    c=dict(tag=tag,case=case,energy=energy,enabled=j['enabled'],y_index=j['y_scale'],y_multiplier=[2.,1.5,1.][j['y_scale']],occlusion=j['occlusion'],panels=quant(p),ref_center=quant(rec['ref_swatches'][1::3]),ref_max_code_delta=maxdiff(quant(p),quant(rec['ref_swatches'][1::3])),frame_max_code_drift=drift,format=rec['format'],size=rec['size'],gpu_median_ms=statistics.median(j['gpu_ms']),gpu_p95_ms=sorted(j['gpu_ms'])[int(.95*(len(j['gpu_ms'])-1))],gpu_samples=len(j['gpu_ms']),png_sha=digest(root/tag/'final.png'),log_sha=digest(log),diagnostics=[l for l in logtext.splitlines() if 'ERROR' in l or 'WARNING' in l])
    c['ramp_max_code_error']=max(abs(v-srgb(i/64))*255 for i,rgb in enumerate(rec['ramp']) for v in rgb)
    if not tag.startswith('cache-') and energy>0 and case.startswith(('ambient','uniform','blocked','directional','constant_sky')) and not ('transparent' in case and 'dynamic' not in tag):
        vis=V if case.startswith('blocked') else [.5+.25*(2/3)*sum(x*y for x,y in zip(n,a)) for n in N] if case=='directional' else [.5]*5 if case=='constant_sky' else [1.]*5
        ratios=[[inv(v)/(C[i][k]*energy) for k,v in enumerate(row)] for i,row in enumerate(p)]
        err=[abs(v-vis[i]) for i,row in enumerate(ratios) for v in row]
        c['ratios']=[sum(x)/3 for x in ratios];c['mean_abs_error_full_light_units']=sum(err)/len(err);c['worst_abs_error_full_light_units']=max(err)
        c['mean_ratio_to_reference']=sum(v/vis[i] for i,row in enumerate(ratios) for v in row)/15
        q=quant(p);lo=quant(rec['ref_swatches'][::3]);hi=quant(rec['ref_swatches'][2::3]);resolved=sum(1 for i in range(5) for k in range(3) if lo[i][k]!=hi[i][k]);c['ref_1pct_resolved_channels']=resolved;c['ref_1pct_inside_resolved']=sum(1 for i in range(5) for k in range(3) if lo[i][k]!=hi[i][k] and lo[i][k]<=q[i][k]<=hi[i][k])
    cases[tag]=c
fog={}
for kind in ['fog0','fog1','fog0thin','fog1thin','fog0thick','fog1thick']:
    off=raw.get(f'{kind}-off-y0');on=raw.get(f'{kind}-on-y0')
    if off and on:fog[kind]={'unlit_ramp_max_code_delta':maxdiff(quant(off['records'][-1]['ramp']),quant(on['records'][-1]['ramp'])),'unlit_ref_swatches_max_code_delta':maxdiff(quant(off['records'][-1]['ref_swatches']),quant(on['records'][-1]['ref_swatches']))}
pairs={}
for mode in ['uniform','blocked','uniform_transparent','blocked_transparent','directional']:
    arr=[]
    for i in range(3):
        tag=f'{mode}-{{}}-'+('dynamic-' if 'transparent' in mode else '')+f'y{i}'+('' if 'transparent' in mode else '-matrix')
        off=cases.get(tag.format('off'));on=cases.get(tag.format('on'))
        if off and on:
            row={'y':i,'off_mean':off.get('mean_abs_error_full_light_units'),'on_mean':on.get('mean_abs_error_full_light_units'),'off_worst':off.get('worst_abs_error_full_light_units'),'on_worst':on.get('worst_abs_error_full_light_units'),'off_gpu':off['gpu_median_ms'],'on_gpu':on['gpu_median_ms']}
            if 'blocked' in mode:
                row['per_panel_absolute_difference']=[{'panel':k,'off':abs(off['ratios'][k]-V[k]),'on':abs(on['ratios'][k]-V[k])} for k in range(5)]
            arr.append(row)
    pairs[mode]=arr
energy={}
for case in ['uniform','constant_sky','directional']:
    energy[case]={}
    for mode in ['off','on']:
        arr=[]
        for e in ['0.25','0.5','1.0','1.5']:
            x=cases.get(f'energy-{case}-{mode}-{e}')
            if x:arr.append({'energy':float(e),'mean_ratio_to_reference':x['mean_ratio_to_reference'],'mean_abs_error_full_light_units':x['mean_abs_error_full_light_units']})
        energy[case][mode]=arr
cache={}
for tag,j in raw.items():
    if tag.startswith('cache-'):
        cache[tag]=[{'frame':rec['frame'],'current_energy':rec.get('current_energy'),'first_panel_linear':inv(rec['panels'][0][0]),'expected_first_panel_linear':C[0][0]*rec.get('current_energy',0)*(0.5 if j['case']=='constant_sky' else 1.0)} for rec in j['records']]
summary={'cache':cache,'count':len(cases),'diagnostics_total':sum(len(x['diagnostics']) for x in cases.values()),'pairs':pairs,'fog':fog,'energy':energy,'cases':cases}
(root/'analysis-results.json').write_text(json.dumps(summary,indent=2))
print(json.dumps({k:v for k,v in summary.items() if k!='cases'}))

import json, math, re, statistics as S, sys
from pathlib import Path
from PIL import Image

root=Path(sys.argv[1]); labels=('base','combined'); scenes=('empty','simple')
expected_frames_per_block=int(sys.argv[2]) if len(sys.argv)>2 else 600
assert expected_frames_per_block in (600,6000)

def marker(p,token):
    raw=p.read_text(errors='replace')
    assert not re.search(r'SCRIPT ERROR:|Parse Error:',raw,re.I),p
    rows=[json.loads(line.split(token,1)[1]) for line in raw.splitlines() if line.startswith(token)]
    assert len(rows)==1,(p,token)
    return rows[0]

def pixels(label,scene,k):
    p=root/label/f'{scene}-pix-{k}'
    log=marker(p.with_suffix('.log'),'NO_FEATURE_PIXELS ')
    assert log=={'scene':scene,'width':960,'height':540,'method':'forward_plus'},log
    with Image.open(p.with_suffix('.png')) as im:
        assert im.size==(960,540),p
        rgba=im.convert('RGBA')
        if scene=='simple': assert any(lo!=hi for lo,hi in rgba.getextrema()[:3]),p
        return rgba.tobytes()

def diff(a,b):
    assert len(a)==len(b)==960*540*4
    delta=[abs(x-y) for x,y in zip(a,b)]
    return {'changed_pixels':sum(any(delta[i:i+4]) for i in range(0,len(delta),4)),
            'max_code':max(delta),'rms_code':math.sqrt(sum(x*x for x in delta)/len(delta))}

def cpu(label,scene,k):
    p=root/label/f'{scene}-cpu-{k}'
    d=marker(p.with_suffix('.log'),'NO_FEATURE_CPU ')
    assert d['scene']==scene and d['warmup_frames']==600 and d['frames_per_block']==expected_frames_per_block
    assert len(d['block_usec'])==5 and min(d['block_usec'])>0
    time=dict(re.findall(r'(\w+)=([\d.]+)',p.with_suffix('.time').read_text()))
    assert set(time)=={'elapsed','user','system','rss_peak_kib'}
    return {'frame_usec':sum(d['block_usec'])/(5*expected_frames_per_block), 'block_usec':d['block_usec'],
            'time':{k:float(v) for k,v in time.items()}, 'before':d['before'], 'warm':d['warm'],'end':d['end']}

def paired_ci(ratios):
    assert len(ratios)==6 and min(ratios)>0
    logs=list(map(math.log,ratios)); m=S.mean(logs); span=2.015048*S.stdev(logs)/math.sqrt(6)
    return {'geo_ratio':math.exp(m),'ci90':[math.exp(m-span),math.exp(m+span)],'ratios':ratios}

report={}; passed=True
for scene in scenes:
    imgs={(l,k):pixels(l,scene,k) for l in labels for k in (1,2)}
    pic={f'{a}{i}-{b}{j}':diff(imgs[a,i],imgs[b,j]) for a,b,i,j in [('base','base',1,2),('combined','combined',1,2),('base','combined',1,1),('base','combined',2,2)]}
    repeatable=all(pic[k]['changed_pixels']==0 for k in ('base1-base2','combined1-combined2'))
    exact=all(x['changed_pixels']==0 for x in pic.values())
    data={l:[cpu(l,scene,i) for i in range(1,7)] for l in labels}
    A,B=data['base'],data['combined']
    ci=paired_ci([b['frame_usec']/a['frame_usec'] for a,b in zip(A,B)])
    equivalence=ci['ci90'][0]>=.97 and ci['ci90'][1]<=1.03
    no_slowdown=ci['ci90'][1]<=1.03
    rss_diffs=[b['time']['rss_peak_kib']-a['time']['rss_peak_kib'] for a,b in zip(A,B)]
    rss_margin=max(1024, .01*S.median(a['time']['rss_peak_kib'] for a in A))
    rss_ok=max(rss_diffs)<=rss_margin
    nodes_ok=all(a[phase]['nodes']==b[phase]['nodes'] for a,b in zip(A,B) for phase in ('warm','end'))
    static_supported=all(x['warm']['static_bytes']>0 for l in labels for x in data[l])
    static_diffs=[b['warm']['static_bytes']-a['warm']['static_bytes'] for a,b in zip(A,B)] if static_supported else None
    static_growth={l:[x['end']['static_bytes']-x['warm']['static_bytes'] for x in data[l]] for l in labels} if static_supported else None
    static_margin=max(1048576,.01*S.median(a['warm']['static_bytes'] for a in A)) if static_supported else None
    static_ok=static_supported and max(static_diffs)<=static_margin
    ok=exact and no_slowdown and rss_ok and nodes_ok and static_ok
    passed &= ok
    report[scene]={'picture_differences':pic,'repeatable_pixels':repeatable,'exact_pixels':exact,'cpu':ci,'equivalence_3pct':equivalence,'no_slowdown_3pct':no_slowdown,
      'rss_peak_differences_kib':rss_diffs,'rss_margin_kib':rss_margin,'rss_gate':rss_ok,'nodes_equal':nodes_ok,
      'static_supported':static_supported,'static_differences_bytes':static_diffs,'static_growth_bytes':static_growth,'static_margin_bytes':static_margin,'static_gate':static_ok,
      'runs':data,'no_regression_gate':ok}
print(json.dumps({'scope':'headless CPU + exact software Forward+ pixels; NOT GPU timing','passed':passed,'scenes':report},indent=2))
sys.exit(0 if passed else 3)

"""Freeze actual-shaped folded-R8 input and per-dispatch metadata, no GPU."""
import json,math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from witness import rough,exact_level,metadata,mipmax
F=np.float32
rng=np.random.default_rng(156293)
rows=[]
def add(code,h,W,H,group):
    m=mipmax(W,H);B=float(metadata(W,m,True))
    k=max(1,min(255,math.floor(14/(B+.001)))) if m else 14
    scale=F(14/k);r=rough(np.array([code]))[0];h=F(h)
    l=float(exact_level(np.array([r]),np.array([h]),W,m)[0])
    rows.append({'code':int(code),'h':float(h),'W':W,'H':H,'m':m,'k':k,'scale':float(scale),'bound':B,'ref_lod':l,'group':group})
for code in range(256):add(code,rng.uniform(.01,1.24),960,540,'all_codes')
for W,H in [(320,180),(640,360),(960,540),(1920,1080),(3840,2160),(8192,1024),(16384,64),(1024,1)]:
    for i in range(32):
        code=int(rng.integers(1,89));code=255-code if i%2 else code
        h=float(rng.uniform(.001,1.24))
        if i<8:h=[0,1.25,1.6,.25,.2499999,.2500001,1e-7,1e-20][i]
        add(code,h,W,H,'screen_controls')
# Explicit h=0 at several valid roughness codes (old NaN telemetry only).
for code in [0,1,44,88,89,127,128,166,167,211,254,255]:
    for h in [0.,1.25]:add(code,h,960,540,'zero_cutoff')
# Near-level quantization threshold rows for source scale14 and nested step.
W,H=960,540;m=mipmax(W,H);scale=float(rows[0]['scale'])
for code in [24,48,72,88]:
    r=float(rough(np.array([code]))[0]);q=math.sin(r*math.pi/2)/(1+math.sin(r*math.pi/2));c=W*q/16
    for S in [14,scale]:
        for j in [1,4,8,12,16]:
            target=(j+.5)*S/255
            h=F(math.expm1(target*math.log(2))/c)
            if 0<h<.25:
                for z in [np.nextafter(h,F(-np.inf)),h,np.nextafter(h,F(np.inf))]:add(code,z,W,H,'midpoint')
Path('fixture.json').write_text(json.dumps(rows,separators=(',',':'),allow_nan=False))
print('rows',len(rows),'groups', {g:sum(r['group']==g for r in rows) for g in set(r['group'] for r in rows)})

import numpy as np,json,sys
from pathlib import Path
p=Path('material-captures');meta=json.load(open(p/'metadata.json'));assert meta['captures']==198 and meta['method']=='forward_plus'
assert len(meta['texture_formats'])==198 and meta['bc5_format']!=meta['rg8_format']
for k,v in meta['texture_formats'].items():
    assert v==(meta['rg8_format'] if any(x in k for x in ['_raw_','_repeat_','flat_']) else meta['bc5_format'])
d=json.load(open('fixture.json'))['images']; options=['raw','native','scalar','strict','guarded_scalar','hybrid']
W,H=meta['width'],meta['height'];assert (W,H)==(256,192)
def load(k):
    z=np.fromfile(p/(k+'.f32'),'<f4').reshape(H,W,4)[:,:,:3].astype(float)
    assert np.isfinite(z).all()
    return z[8:-8,8:-8] # fixed interior avoids edge rasterization differences.
fails=[];metrics=[]
for l in range(2):
    totals=np.zeros((6,2));bad=0;strong_positive=0
    flat=load('flat_l%d'%l)
    if np.max(flat)<.01:fails.append(('flat',l,'black output'))
    for item in d:
        tag=item['name'];r=load('%s_raw_l%d'%(tag,l))
        if item['family']==2:
            delta=np.max(abs(load('%s_repeat_l%d'%(tag,l))-r))
            if delta>1e-6:fails.append((tag,l,'repeat mismatch',float(delta)))
        positive=np.max(abs(r-flat))
        if item['family']==2:
            if positive<.01:fails.append((tag,l,'normal map not visibly exercised'))
            else:strong_positive+=1
        rows=[]
        for k in options:
            v=load('%s_%s_l%d'%(tag,k,l));sq=np.sum((v-r)**2,axis=-1)
            rows.append([sq.sum(),sq.max()])
        m=np.array(rows)
        if m[5,0]>m[1,0]+1e-9 or m[5,0]>m[4,0]+1e-9:bad+=1
        totals[:,0]+=m[:,0];totals[:,1]=np.maximum(totals[:,1],m[:,1])
        print(tag,l,'normal vs flat',positive,'SSE and max pixel squared',m.tolist())
    if strong_positive!=2:fails.append(('lighting',l,'positive controls missing'))
    if not totals[5,0]<totals[1,0]:fails.append(('lighting',l,'hybrid aggregate SSE did not improve native'))
    # Per-family shaded regressions are an explicit HOLD for blanket no-regression promotion,
    # not a claim that author quality mode is worthless. Report them without tuning.
    if bad:fails.append(('lighting',l,'hybrid family SSE regression vs native or guarded scalar',bad))
    print('lighting totals',l,totals.tolist(),'family shading SSE regressions',bad)
print('capture formats',set(meta['formats'].values()),'failures',fails)
sys.exit(bool(fails))

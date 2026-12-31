"""Freeze R32 shader-sample and actual-shaped camera input rows; no GPU."""
import contextlib,io,sys,json,os,tempfile,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
cwd=Path.cwd()
with tempfile.TemporaryDirectory() as temp:
    try:
        os.chdir(temp)
        with contextlib.redirect_stdout(io.StringIO()):
            import witness as w
    finally:
        os.chdir(cwd)
F=np.float32
rng=np.random.default_rng(95512)
rows=[]
def add(r,n,f,u,s,near,far,mode=0,label='',depth_quantized=False):
    r,n,f,u,s=map(F,[r,n,f,u,s])
    if depth_quantized:r=F(round(float(r)*(2**24-1))/(2**24-1))
    a=tuple(np.array([x],dtype=F if i<5 else bool) for i,x in enumerate([r,n,f,u,s,near,far]))
    if mode==0:
        K=1/float(n)-1/float(f)
        root=(1/float(u)-1/float(f))/K; hi=F(root);lo=F(root-float(hi));slope=F(float(u)*K*float(s))
        aa=F((1-float(u)/float(f))*float(s));bb=F(-float(u)*K*float(s));ref=float(w.oracle(*a)[0]); cand=float(w.centered_split(*a)[0]);status=1 if abs(cand)<=65504 else 2
    else:
        hi=lo=slope=aa=bb=F(0);ref=cand=0.;status=0
    rows.append(dict(r=float(r),params=list(map(float,[n,f,u,s])),near=bool(near),far=bool(far),mode=mode,label=label,root=[float(hi),float(lo),float(slope)],affine=[float(aa),float(bb)],ref=ref,cpu_candidate=cand,status=status,half_bits=int(np.float16(cand).view(np.uint16)) if status==1 else 0))
with np.errstate(all='ignore'):
    for group in ['ordinary_physical','long_range_physical','macro_physical','public_practical']:
        a=w.cases(group,20000);ref=w.oracle(*a);old=w.source(*a);sp=w.centered_split(*a)
        vis=np.flatnonzero(np.abs(ref)<=32); ranking=vis[np.argsort(np.nan_to_num(np.abs(old[vis]-ref[vis]),nan=1e8,posinf=1e8))[-24:]]
        representable=np.flatnonzero(np.abs(ref)<=65504); high=np.flatnonzero(np.abs(ref)>65504)
        picks=list(ranking)+list(rng.choice(representable,24,replace=False))+list(rng.choice(high,12,replace=False)) if len(high)>=12 else list(ranking)+list(rng.choice(representable,36,replace=False))
        for i in picks:add(*(v[i] for v in a),label=group)
    # Explicit exact focus and sides, endpoints, clear depth and source near denominator collapse.
    for r in [0,1,.5,1e-7,.01,.99999]:
        for near,far in [(True,True),(True,False),(False,True),(False,False)]:
            add(r,.001,1e6,4000,.00001,near,far,label='endpoint_or_side_disabled',mode=0 if near or far else 5)
    # Degenerate/out of contract settings are bypassed, not candidate-evaluated; keep finite old fallback controls.
    for mode in [1,2,3,4]:
        for r in [.1,.5,.9]:
            add(r,.05,1000,2.,20.,True,True,mode=mode,label='refusal_mode')
    # D24 sample proxy actual rounded depth value uploaded R32; paired D32 near macro focus.
    for z in np.linspace(.080996,.081004,25):
        n,f,u,s=.001,1000.,.081,1e5
        r=(1/z-1/f)/(1/n-1/f)
        add(r,n,f,u,s,True,True,label='D32_focus')
        add(r,n,f,u,s,True,True,label='D24_represented_proxy',depth_quantized=True)
Path('fixture.json').write_text(json.dumps(rows,separators=(',',':'),allow_nan=False))
print(len(rows),'rows, status', {k:sum(r['status']==k for r in rows) for k in [0,1,2]})

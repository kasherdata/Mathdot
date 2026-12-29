"""Independent native endpoint-weighted correctness + explicit fallback comparison."""
from pathlib import Path
import json,sys,math,struct,statistics
D=Path(sys.argv[1]);N=128;W=32
MATS=["equal-bright","distinct-roughness","equal-dark","constant"]
CONDS=[(.09375,2.35),(.107,4.6)]
def mix(a,b,p):return a+(b-a)*p
def mix3(a,b,p):return tuple(mix(x,y,p) for x,y in zip(a,b))
def chain(a):
    levels=[];w=W
    while True:
        levels.append((w,a))
        if w==1:return levels
        n=w//2
        a=[sum(a[(2*y+dy)*w+2*x+dx] for dx in (0,1) for dy in (0,1))/4 for y in range(n) for x in range(n)]
        w=n
def sample(levels,uv,lod):
    lo=int(lod)
    def bil(level):
        w,a=level;x=(uv[0]%1)*w-.5;y=(uv[1]%1)*w-.5
        i=math.floor(x);j=math.floor(y);s=x-i;t=y-j
        return sum(a[((j+dy)%w)*w+(i+dx)%w]*wx*wy for dy,wy in ((0,1-t),(1,t)) for dx,wx in ((0,1-s),(1,s)))
    return mix(bil(levels[lo]),bil(levels[lo+1]),lod-lo)
def flat(c):return [v for _,a in c for v in a]
def maxdiff(a,b):return max(abs(x-y) for x,y in zip(a,b))
def frame_delta(a,b):return max(maxdiff(x,y) for x,y in zip(a,b))
def stats(a):return {'rmse':math.sqrt(sum(v*v for v in a)/len(a)),'max_abs':max(map(abs,a))}
def times(a):
    p=[x for x in a if math.isfinite(x) and x>0]
    return {'positive':len(p),'median_ms':statistics.median(p) if p else None,'samples':a}
base=[float((x*7+y*3)%16<6) for y in range(W) for x in range(W)]
levels=chain(base);mask=(D/'mask.bin').read_bytes()
assert mask==struct.pack('<'+'e'*len(flat(levels)),*flat(levels))
meta=json.loads((D/'meta.json').read_text())
record={(r['material'],r['condition'],r['mode']):r for r in meta['records']}
assert len(record)==len(meta['records'])==122
rows=[];neg={}
for k,label in enumerate(MATS):
    for j,(phase,lod) in enumerate(CONDS):
        frames=[];raw=[];timing={}
        for mode in range(24 if k==j==0 else 14):
            r=record[k,j,mode];buf=(D/r['name']).read_bytes();n=r['channels']
            assert r['ssao_enabled']==(mode in (22,23))
            assert n in (3,4) and len(buf)==N*N*n*2
            raw.append(buf)
            frames.append([s[:3] for s in struct.iter_unpack('<'+'e'*n,buf)])
            if mode in (3,6,7):timing[str(mode)]=times(r['gpu_ms'])
        assert all(math.isfinite(v) and v>=0 for f in frames for q in f for v in q)
        rampmax=max(maxdiff(q,(.125,.5,.875)) for q in frames[4])
        repeatmax=frame_delta(frames[3],frames[5])
        assert rampmax<=.001 and repeatmax<=.002, ('calibration or ordinary repeat',k,j,rampmax,repeatmax)
        # Different candidate marker, identical expected ordinary output. Full raw RGB(A)
        # identity; no tolerance is substituted for a refusal/default check.
        for m in (6,8,9,10,13):
            assert raw[m]==raw[3], ('fallback byte parity',k,j,m,frame_delta(frames[m],frames[3]))
        for m,ref in ((11,1),(12,2)):
            assert raw[m]==raw[ref], ('endpoint bypass byte parity',k,j,m,frame_delta(frames[m],frames[ref]))
        expected_accept=k in (0,2)
        if not expected_accept:
            assert raw[7]==raw[3], ('unsupported/shared-class fallback',k,j,frame_delta(frames[7],frames[3]))
        if k==j==0:
            for off,on,name in ((14,15,'omni'),(16,17,'ambient-enabled'),(18,19,'explicit-alpha'),(20,21,'roughness-below-0.2'),(22,23,'ssao-enabled')):
                assert raw[off]==raw[on], ('negative scenario parity',name,frame_delta(frames[off],frames[on]))
                neg[name]={'exact':True,'max_diff':frame_delta(frames[off],frames[on])}
            # A real active local light must change its ordinary output relative to the
            # directional-only baseline; otherwise no proof of runtime cluster refusal.
            local_delta=frame_delta(frames[14],frames[3])
            assert local_delta>.01, ('omni no measurable effect',local_delta)
            neg['omni']['actual_light_delta']=local_delta
            ssao_refusal_delta=frame_delta(frames[23],frames[7])
            assert ssao_refusal_delta>.003, ('SSAO-enabled case did not observably refuse',ssao_refusal_delta)
            neg['ssao-enabled']['delta_from_accepted_direct_candidate']=ssao_refusal_delta
        pm=0;e0=[];e1=[];contrast=[];changed=0;baseline_bad=0
        for i in range(N*N):
            xy=((i%N+.5)/N,(i//N+.5)/N);uv=(xy[0]*2+phase,xy[1]*2+phase*.5);p=sample(levels,uv,lod)
            pm=max(pm,maxdiff(frames[0][i],(p,p,p)))
            ref=mix3(frames[1][i],frames[2][i],p)
            e0.extend(a-b for a,b in zip(frames[3][i],ref));e1.extend(a-b for a,b in zip(frames[7][i],ref))
            contrast.extend(a-b for a,b in zip(frames[1][i],frames[2][i]))
            changed+=maxdiff(frames[3][i],frames[7][i])>.003
            baseline_bad+=maxdiff(frames[3][i],ref)>.003
        assert pm<=.003, ('mask',k,j,pm)
        if label=='constant':
            assert max(map(abs,e0))<=.002 and max(map(abs,contrast))<=.002
        if expected_accept:
            assert max(map(abs,e1))<=.003, ('native candidate endpoint-mix parity',k,j,stats(e0),stats(e1))
        if label=='equal-bright':
            # Demonstrable actual activation, not a claim based on setting a shader uniform.
            assert changed>N*N//2 and stats(e1)['rmse']<.2*stats(e0)['rmse'], ('no observed candidate activation',k,j,changed,stats(e0),stats(e1))
        rows.append({'palette':label,'condition':j,'accepted_expected':expected_accept,'mask_max':pm,'ramp_max':rampmax,'repeat_max':repeatmax,'ordinary':stats(e0),'candidate':stats(e1),'baseline_bad_pixels':baseline_bad,'changed_pixels_gt_0.003':changed,'endpoint_and_refusal_raw_identity':True,'timing_diagnostics':timing})
print(json.dumps({'device':meta['device'],'captures':len(record),'pixels_per_capture':N*N,'results':rows,'negative_controls':neg},indent=2))

"""Independent native endpoint-weighted reference. No custom BRDF emulation."""
from pathlib import Path
import json,sys,math,struct,statistics
D=Path(sys.argv[1]);N=128;W=32
MATS=["equal-bright","distinct-roughness","equal-dark","constant"]
CONDS=[(.09375,2.35),(.107,4.6)]
LAMPS=["direct","sky","combined"]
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
def stats(a):return {'rmse':math.sqrt(sum(v*v for v in a)/len(a)),'max_abs':max(map(abs,a))}
def times(a):
    p=[x for x in a if math.isfinite(x) and x>0]
    return {'positive':len(p),'median_ms':statistics.median(p) if p else None,'samples':a}
base=[float((x*7+y*3)%16<6) for y in range(W) for x in range(W)]
levels=chain(base);mask=(D/'mask.bin').read_bytes()
assert mask==struct.pack('<'+'e'*len(flat(levels)),*flat(levels))
meta=json.loads((D/'meta.json').read_text());record={(r['lamp'],r['material'],r['condition'],r['mode']):r for r in meta['records']}
assert len(record)==len(meta['records'])==144
rows=[];lit={}
for lamp in LAMPS:
    for k,label in enumerate(MATS):
        for j,(phase,lod) in enumerate(CONDS):
            frames=[];timing={}
            for mode in range(6):
                r=record[lamp,k,j,mode];buf=(D/r['name']).read_bytes();n=r['channels']
                assert n in (3,4) and len(buf)==N*N*n*2
                frames.append([s[:3] for s in struct.iter_unpack('<'+'e'*n,buf)])
                if mode in (1,2,3,5):timing[str(mode)]=times(r['gpu_ms'])
            # Can be bright in HDR; no screenshot clipping or gamma decoding substitutions.
            assert all(math.isfinite(v) and v>=0 for f in frames for q in f for v in q)
            rampmax=max(maxdiff(q,(.125,.5,.875)) for q in frames[4])
            repeatmax=max(maxdiff(a,b) for a,b in zip(frames[3],frames[5]))
            assert rampmax<=.001, ('HDR ramp',lamp,k,j,rampmax)
            assert repeatmax<=.002, ('ordinary repeat',lamp,k,j,repeatmax)
            pm=0;e=[];contrast=[];relative=[];meaningful=0;counter=0
            for i in range(N*N):
                xy=((i%N+.5)/N,(i//N+.5)/N);uv=(xy[0]*2+phase,xy[1]*2+phase*.5);p=sample(levels,uv,lod)
                pm=max(pm,maxdiff(frames[0][i],(p,p,p)))
                ref=mix3(frames[1][i],frames[2][i],p)
                err=[a-b for a,b in zip(frames[3][i],ref)]
                e.extend(err)
                relative.extend(v/(1+max(ref)) for v in err)
                contrast.extend(a-b for a,b in zip(frames[1][i],frames[2][i]))
                meaningful+=max(map(abs,err))>.003
                counter+=int(.05<p<.95)
            assert pm<=.003, ('mask',lamp,k,j,pm)
            if label=='constant':assert max(map(abs,e))<=.002 and max(map(abs,contrast))<=.002, ('constant class control',lamp,j,stats(e),stats(contrast))
            rows.append({'lighting':lamp,'palette':label,'condition':j,'phase':phase,'lod':lod,'mask_max':pm,'ramp_max':rampmax,'ordinary_repeat_max':repeatmax,'ordinary_vs_native_endpoint_mix':stats(e),'normalized_error':stats(relative),'native_endpoint_contrast':stats(contrast),'mixed_pixel_count':counter,'pixels_error_gt_0.003':meaningful,'timing_diagnostics_not_speed_prediction':timing})
            lit[lamp,k,j]=[frames[1],frames[2],frames[3]]
# Diagnostic: if independent direct and sky are additive, combined approximates their sum.
# Not a gate, but reveal native interactions, including multiscatter/env or exposure choices.
add=[]
for k,label in enumerate(MATS):
    for j in range(len(CONDS)):
        z=[]
        a=lit['direct',k,j];b=lit['sky',k,j];c=lit['combined',k,j]
        for i in range(3):
            z.extend(x+y-w for P,Q,R in zip(a[i],b[i],c[i]) for x,y,w in zip(P,Q,R))
        add.append({'palette':label,'condition':j,'direct_plus_sky_minus_combined':stats(z)})
print(json.dumps({'device':meta['device'],'captures':len(record),'pixels_per_capture':N*N,'scope':'ordinary native Forward+ witness, no new hook','results':rows,'additivity_diagnostic':add},indent=2))

"""Independent standard-library analysis of actual rendered synthetic spatial surface."""
from pathlib import Path
import json,sys,math,struct
D=Path(sys.argv[1]);N=128;W=32;PI=math.pi
MATERIALS=[
    ((.12,.24,.48),(.8,.35,.10),0,1,.45,.45),
    ((.035,.06,.09),(.70,.21,.08),0,1,.32,.78),
    ((.015,.024,.033),(.08,.03,.01),0,1,.55,.55)]
CONDS=[(.03125,0.),(.09375,2.35),(.107,4.6)]
ENV=[(.5,.125,.0625),(.375,.1875,.125),(.1875,.3125,.25),(.0625,.375,.5)]
def mix(a,b,p):return a+(b-a)*p
def mix3(a,b,p):return tuple(mix(x,y,p) for x,y in zip(a,b))
def srgb(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def norm(v):
    z=math.sqrt(sum(x*x for x in v))
    return tuple(x/z for x in v)
def shade(c,m,r,xy):
    v=norm((.9*(2*xy[0]-1),.45*(2*xy[1]-1),1))
    l=norm((.3,.1,1))
    h=norm(tuple(x+y for x,y in zip(v,l)))
    nv,nl,nh=v[2],l[2],h[2]
    vh=max(sum(x*y for x,y in zip(v,h)),0)
    a=r**4
    dd=a/(PI*(nh*nh*(a-1)+1)**2)
    vis=.5/max(nl*math.sqrt(nv*nv*(1-a)+a)+nv*math.sqrt(nl*nl*(1-a)+a),.000001)
    q=r*3;lo=math.floor(q);re=mix3(ENV[lo],ENV[min(3,lo+1)],q-lo)
    f0=mix3((.04,.04,.04),c,m)
    f=mix3(f0,(1,1,1),(1-vh)**5)
    return tuple((cc*(1-m)/PI+ff*dd*vis)*nl*.025+.12*cc*(1-m)+fp*ee for cc,ff,fp,ee in zip(c,f,f0,re))
def chain(a):
    levels=[];w=W
    while True:
        levels.append((w,a))
        if w==1:return levels
        w2=w//2
        a=[sum(a[(2*y+dy)*w+2*x+dx] for dy in (0,1) for dx in (0,1))/4 for y in range(w2) for x in range(w2)]
        w=w2
def decode_levels(a):
    w=W;i=0;out=[]
    while True:
        out.append((w,a[i:i+w*w]));i+=w*w
        if w==1:assert i==len(a);return out
        w//=2
def sample(levels,uv,lod):
    q=max(0,min(len(levels)-1,lod));lo=int(q)
    def bil(level):
        w,a=level
        x=(uv[0]%1)*w-.5;y=(uv[1]%1)*w-.5
        i=math.floor(x);j=math.floor(y);a1=x-i;b1=y-j
        return sum(a[((j+dy)%w)*w+(i+dx)%w]*wx*wy for dy,wy in ((0,1-b1),(1,b1)) for dx,wx in ((0,1-a1),(1,a1)))
    return mix(bil(levels[lo]),bil(levels[min(lo+1,len(levels)-1)]),q-lo)
def flat(c):return [v for _,a in c for v in a]
def maxdiff(a,b):return max(abs(x-y) for x,y in zip(a,b))
def rms(vals):return math.sqrt(sum(v*v for v in vals)/len(vals))
base=[float((x*7+y*3)%16<6) for y in range(W) for x in range(W)]
levels=chain(base)
mask=(D/'mask.bin').read_bytes()
# These 32² binary coverages are exact dyadic half values, all mips.
assert mask==struct.pack('<'+'e'*len(flat(levels)),*flat(levels))
wrong=(D/'wrong.bin').read_bytes()
assert len(wrong)==len(flat(levels))*4
wrong_values=[v/255 for v in wrong[::4]]
assert maxdiff(wrong_values,flat(levels))<=.004
wrong_levels=decode_levels([srgb(v) for v in wrong_values])
meta=json.loads((D/'meta.json').read_text())
assert len(meta['records'])==72
record={(r['material'],r['condition'],r['mode']):r for r in meta['records']}
assert len(record)==72
results=[]
for k,m in enumerate(MATERIALS):
    c0,c1,m0,m1,r0,r1=m
    for j,(ph,lod) in enumerate(CONDS):
        frames=[]
        for mode in range(8):
            r=record[k,j,mode]
            b=(D/r['name']).read_bytes()
            assert r['channels'] in (3,4) and len(b)==N*N*r['channels']*2
            frames.append([s[:3] for s in struct.iter_unpack('<'+'e'*r['channels'],b)])
        rampmax=max(maxdiff(q,(.125,.5,.875)) for q in frames[7])
        assert rampmax<=.001, ('linear HDR calibration',k,j,rampmax)
        pmax=0;pixelerrs=[[],[],[],[]];cpuerrs=[[],[],[],[],[],[]]
        for i in range(N*N):
            x=i%N;y=i//N
            xy=((x+.5)/N,(y+.5)/N);uv=(xy[0]*2+ph,xy[1]*2+ph*.5)
            p=sample(levels,uv,lod);q=sample(wrong_levels,uv,lod)
            pp=frames[0][i][0]
            pmax=max(pmax,maxdiff(frames[0][i],(p,p,p)))
            es0,es1=frames[1][i],frames[2][i]
            expected=mix3(es0,es1,p) # separately rendered endpoint radiance, CPU mask weights.
            for ix,mode in enumerate((3,4,5,6)):
                pixelerrs[ix].extend(a-b for a,b in zip(frames[mode][i],expected))
            if x%8==3 and y%8==3:
                rr=mix(r0,r1,p);a=shade(c0,m0,r0,xy);b=shade(c1,m1,r1,xy)
                ref=[a,b,shade(mix3(c0,c1,p),mix(m0,m1,p),rr,xy),mix3(a,b,p),mix3(shade(c0,m0,rr,xy),shade(c1,m1,rr,xy),p),mix3(a,b,q)]
                for ix,mode in enumerate((1,2,3,4,5,6)):
                    cpuerrs[ix].extend(a-b for a,b in zip(frames[mode][i],ref[ix]))
        assert pmax<=.003, ('linear mask parity',k,j,pmax)
        assert max(map(abs,pixelerrs[1]))<=.003, ('endpoint mix parity',k,j,max(map(abs,pixelerrs[1])))
        assert all(max(map(abs,a))<=.003 for a in cpuerrs), ('independent direct+roughness env CPU parity',k,j,[max(map(abs,a)) for a in cpuerrs])
        if r0==r1:
            assert max(map(abs,[v1-v2 for a,b in zip(frames[4],frames[5]) for v1,v2 in zip(a,b)]))<=.001
        values=[rms(a) for a in pixelerrs]
        results.append({'material':k,'condition':j,'phase':ph,'lod':lod,'mask_max':pmax,'ramp_max':rampmax,'rmse_vs_independent_rendered_endpoint_mix':values,'max_vs_endpoint_mix':[max(map(abs,a)) for a in pixelerrs],'cpu_formula_max':[max(map(abs,a)) for a in cpuerrs]})
# Not a universal material-quality claim; report negative control outcomes without retuning.
print(json.dumps({'device':meta['device'],'actual_captures':len(record),'pixels_per_capture':N*N,'material_modes':['ordinary parameter mix','two independent lobes mix','incorrect shared roughness','wrong sRGB mask'],'results':results},indent=2))

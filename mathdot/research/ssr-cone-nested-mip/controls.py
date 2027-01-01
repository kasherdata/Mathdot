from witness import *
from fractions import Fraction as R
# Exact grid inclusion and nearest property with rational samples; ties both choices equal.
rng=np.random.default_rng(7714)
trials=0
for k in range(1,15):
    old_step=R(14,255);new_step=old_step/k
    for a in rng.integers(0,1000001,2500):
        x=(R(int(a),1000000)*14)/k
        def rq(v,step):return max(0,min(255,round(v/step)))*step
        assert abs(rq(x,new_step)-x)<=abs(rq(x,old_step)-x)
        trials+=1
print('exact rational inclusion checks',trials)
# Exact threshold-adjacent represented FP32 LOD around both grids' halfpoints,
# nearest even vs nearest away, decoder with actual F32 division/multiply.
max_violation=0.;tie_disagreement=0;adj_rows=0
for k in range(1,15):
    scale=F(14/k)
    # source direct normalized, candidate direct normalized with represented scale.
    halfpts=np.concatenate(((np.arange(255)+.5)*14/255,(np.arange(255)+.5)*float(scale)/255)).astype(F)
    x=np.concatenate((np.nextafter(halfpts,F(-np.inf)),halfpts,np.nextafter(halfpts,F(np.inf))))
    x=x[(x>=0)&(x<=scale)]
    for away in [False,True]:
        def q(v,s):
            y=np.clip(v/s,0,1).astype(float)*255
            code=np.floor(y+.5) if away else np.rint(y)
            return code.astype(F)/F(255)*F(s),code
        old,qo=q(x,F(14));new,qn=q(x,scale)
        inc=np.abs(new.astype(float)-x)-np.abs(old.astype(float)-x)
        max_violation=max(max_violation,float(np.max(inc)))
        tie_disagreement+=int(np.sum(inc>0));adj_rows+=len(x)
assert max_violation<2e-6
print('adjacent FP32 tie-policy rows',adj_rows,'positive tiny rounding differences',tie_disagreement,'max coordinate delta',max_violation)
# Source metadata scale bound: independent dense evaluation of exact envelope including cutoff and clamp.
# 150 representative combinations including narrow/odd dimensions, powers and extreme edge.
h=np.linspace(0,1.25,100001)
maxq=math.sin(.7*math.pi/2)/(1+math.sin(.7*math.pi/2))
max_margin=0.;min_margin=1e9;count=0
for W in [2,3,7,31,127,255,319,320,639,640,959,960,1919,1920,3839,3840,8192,16384]:
    for H in [1,2,3,31,64,180,540,1080,2160,8192]:
        if H>W:continue
        m=mipmax(W,H)
        exact=np.minimum(m,np.log2(1+h*maxq*W/16))*np.minimum(1,1.25-h)**.2
        B=float(metadata(W,m,True));maxv=float(exact.max());count+=len(h)
        assert maxv<=B
        if m:
            scale=F(14/max(1,math.floor(14/(B+.001))))
            assert scale>=B
            min_margin=min(min_margin,float(scale)-maxv)
        max_margin=max(max_margin,B-maxv)
print('dense independent envelope checks',count,'max outward margin',max_margin,'minimum nested headroom',min_margin)
# Explicit inverse range and resize/missing metadata failure.
for code in [0,1,100,255]:
    actual=code/255*14/3;stale=code/255*14/2;legacy=code/255*14
    print('stale code',code,'expected_960',actual,'stale_1920',stale,'legacy',legacy)
# A coordinate-nearest guarantee is not arbitrary color-nearest.
# Boundary texels at mip levels 0,1,2; old quantized LOD and new near 1.
for u in np.linspace(.95,1.05,20001):
    qo=float(round(u/(14/255))*(14/255));qn=float(round(u/(14/(255*3)))*(14/(255*3)))
    def c(x):return 0.01*x if x<=1 else .01+100*(x-1)
    if abs(qn-u)<abs(qo-u) and abs(c(qn)-c(u))>abs(c(qo)-c(u))*2+1e-8:
        print('planted color counterexample',u,qo,qn,c(u),c(qo),c(qn));break

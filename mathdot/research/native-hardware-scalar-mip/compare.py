"""Synthetic, no asset input. Python stdlib only."""
import sys,struct,json,random,math
from pathlib import Path
d=Path(sys.argv[1]); mode=sys.argv[2]
shapes=[(32,32),(16,64),(1,128),(128,8)]
rng=random.Random(729149)
def arrays():
    return [bytes(int((x+y)%2==0)*255 for y in range(h) for x in range(w)) if k==0 else
            bytes(255 if rng.randrange(13)==0 else 0 for y in range(h) for x in range(w)) if k==1 else
            bytes(255 if y%17==0 else 0 for y in range(h) for x in range(w)) if k==2 else
            bytes((x*13+y*7)%256 for y in range(h) for x in range(w))
            for k,(w,h) in enumerate(shapes)]
def chain(a,w,h,combine):
    out=[]
    while True:
        out.append((w,h,a))
        if w==h==1:return out
        nw=max(1,w//2);nh=max(1,h//2);sx=2 if w>1 else 1;sy=2 if h>1 else 1
        a=[combine([a[(y*sy+dy)*w+x*sx+dx] for dy in range(sy) for dx in range(sx)]) for y in range(nh) for x in range(nw)]
        w,h=nw,nh
def exact_half(x):return struct.unpack('<e',struct.pack('<e',x))[0]
def f32(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def native_positive_half_floor(x):
    # Source behavior: Math::make_half_float discards low mantissa bits;
    # positive values below the normal half range flush to zero.
    assert math.isfinite(x) and 0<=x<=1
    if x<2**-14:return 0.
    m,e=math.frexp(x)
    return math.ldexp(math.floor(m*2048),e-11)
def native_rh_chain(a,w,h):
    cur=[native_positive_half_floor(f32(v/255)) for v in a]
    out=[]
    while True:
        out.append((w,h,cur))
        if w==h==1:return out
        nw=max(1,w//2);nh=max(1,h//2)
        next_values=[]
        for y in range(nh):
            for x in range(nw):
                vals=[cur[min(y*2+dy,h-1)*w+min(x*2+dx,w-1)] for dy in (0,1) for dx in (0,1)]
                total=f32(f32(f32(vals[0]+vals[1])+vals[2])+vals[3])
                next_values.append(native_positive_half_floor(f32(total*.25)))
        w,h,cur=nw,nh,next_values
def srgb(z):return z/12.92 if z<=0.04045 else ((z+.055)/1.055)**2.4
def sample(c,u,v,l):
    l=max(0,min(l,len(c)-1));i=int(l);f=l-i
    def bil(q):
        w,h,a=q;x=(u-math.floor(u))*w-.5;y=(v-math.floor(v))*h-.5
        ix=math.floor(x);iy=math.floor(y);tx=x-ix;ty=y-iy
        return sum(a[(iy+dy)%h*w+(ix+dx)%w]*wx*wy for dy,wy in [(0,1-ty),(1,ty)] for dx,wx in [(0,1-tx),(1,tx)])
    p=bil(c[i]);return p if i==len(c)-1 else p*(1-f)+bil(c[i+1])*f
def decode(buf,w,h,fmt):
    a=list(buf) if fmt=='r8' else list(struct.unpack('<'+'e'*(len(buf)//2),buf))
    c=[];i=0
    while True:
        n=w*h;c.append((w,h,a[i:i+n]));i+=n
        if w==h==1:break
        w=max(1,w//2);h=max(1,h//2)
    assert i==len(a)
    return c
def convert(c,fn):return [(w,h,[fn(x) for x in a]) for w,h,a in c]
def flatten(c):return [x for _,_,a in c for x in a]
def stats(e):return {'rmse':math.sqrt(sum(x*x for x in e)/len(e)),'max_abs':max(map(abs,e))}
if mode=='prepare':
    d.mkdir(exist_ok=False)
    for k,((w,h),a) in enumerate(zip(shapes,arrays())):
        (d/f'base{k}.bin').write_bytes(a)
        q=[];levels=max(w,h).bit_length()
        # Exact texel centers at every level + randomized fractional/wrapped LODs.
        for l in range(levels):
            nw=max(1,w>>l);nh=max(1,h>>l)
            for y in range(nh):
                for x in range(nw):q.append(((x+.5)/nw,(y+.5)/nh,l,1.))
        assert len(q)<4096
        while len(q)<4096:q.append((rng.uniform(-1.25,2.25),rng.uniform(-1.25,2.25),rng.uniform(-.5,levels+.5),0.))
        (d/f'query{k}.bin').write_bytes(b''.join(struct.pack('<4f',*r) for r in q))
    print('prepared 4 masks x 4096 queries')
elif mode=='analyze':
    rows=[]
    for k,(w,h) in enumerate(shapes):
        a=list((d/f'base{k}.bin').read_bytes())
        ideal=chain([x/255 for x in a],w,h,lambda b:sum(b)/len(b))
        c8=decode((d/f'r8{k}.bin').read_bytes(),w,h,'r8')
        rh=decode((d/f'rh{k}.bin').read_bytes(),w,h,'rh')
        ex=decode((d/f'ex{k}.bin').read_bytes(),w,h,'rh')
        # For native R8, validate source bytes against exact (sum+2)>>2 including duplicated singleton dimensions.
        # Average half-up is equivalent to recursive integer rounding here (2 or 4 source samples).
        expected8=chain(a,w,h,lambda b:(sum(b)*2+len(b))//(2*len(b)))
        assert flatten(c8)==flatten(expected8)
        # Independent direct sums retained as integers; exact nearest half by local neighbor search.
        sums=chain(a,w,h,sum)
        def code_num(z):
            e=z>>10;f=z&1023
            return f if e==0 else (1024+f)<<(e-1)
        def exact_code(total,den):
            c=struct.unpack('<H',struct.pack('<e',total/den))[0]
            return min(range(max(0,c-1),min(0x3c00,c+1)+1),key=lambda z:(abs((total<<24)-den*code_num(z)),z&1))
        codes=[]
        for lw,lh,vals in sums:
            den=255*(w//lw)*(h//lh)
            codes.extend(exact_code(v,den) for v in vals)
        assert (d/f'ex{k}.bin').read_bytes()==struct.pack('<'+'H'*len(codes),*codes)
        # Native Image.convert R8→RH and recursive RH mip use truncation, not nearest-even.
        expected_rh=flatten(native_rh_chain(a,w,h))
        actual_rh=flatten(rh)
        wrong_rh=[(i,u,v) for i,(u,v) in enumerate(zip(actual_rh,expected_rh)) if u!=v]
        assert len(actual_rh)==len(expected_rh) and not wrong_rh, (k,len(wrong_rh),wrong_rh[:16])
        base_rne=[exact_half(x/255) for x in a]
        base_trunc_vs_rne=sum(u!=v for u,v in zip(actual_rh[:w*h],base_rne))
        base_native_vs_ideal=stats([u-x/255 for u,x in zip(actual_rh[:w*h],a)])
        s=convert(c8,lambda b:srgb(b/255));r=convert(c8,lambda b:b/255)
        # Decode same uploaded native RGBA8 code values as linear and sRGB before filtering.
        rg=(d/f'rgba{k}.bin').read_bytes();assert len(rg)==len(flatten(c8))*4 and list(rg[0::4])==flatten(c8)
        qs=list(struct.iter_unpack('<4f',(d/f'query{k}.bin').read_bytes()))
        meta=json.loads((d/f'meta{k}.json').read_text())
        out=[]
        for p in range(2):
            data=(d/f'out{k}-{p}.bin').read_bytes()
            assert meta['channels'][p] in (3,4)
            n=meta['channels'][p];assert len(data)==4096*2*n
            out.append(list(struct.iter_unpack('<'+'e'*n,data)))
        expected=[r,rh,ex,r,s,r] # pass0: R8/RH/exact; pass1: RGBA-linear/sRGB/R8 repeat
        drift=[[] for _ in range(6)];center=[[] for _ in range(6)];quality=[[] for _ in range(6)]
        for j,(u,v,l,c) in enumerate(qs):
            truth=sample(ideal,u,v,l)
            got=out[0][j][:3]+out[1][j][:3]
            for i,vv in enumerate(got):
                assert math.isfinite(vv)
                # Fixed broad interpolation tolerance accommodates quantized UNORM sampler + half readback.
                drift[i].append(vv-sample(expected[i],u,v,l))
                if c==1:center[i].append(drift[i][-1])
                quality[i].append(vv-truth)
            assert abs(got[0]-got[5])<=.001
        for i in range(6):
            assert max(map(abs,drift[i]))<=.007, (k,i,stats(drift[i]))
            assert max(map(abs,center[i]))<=.003, (k,i,stats(center[i]))
        # Positive control: mid-coverage sRGB should be much darker than linear.
        assert max(map(abs,quality[4]))>.1
        rows.append({'shape':[w,h],'queries':len(qs),'native_rh_base_truncated_vs_rne':base_trunc_vs_rne,'native_rh_base_error_vs_ideal':base_native_vs_ideal,'format_bytes':{'R8':len(flatten(c8)),'RH':len(flatten(rh))*2,'exact_RH':len(flatten(ex))*2},'gpu_vs_own_chain':[stats(e) for e in drift],'centers_vs_own_chain':[stats(e) for e in center],'gpu_vs_ideal_linear_coverage':[stats(e) for e in quality]})
    print(json.dumps({'channel_order':['R8','recursive_RH','exact_RH','RGBA8_linear','RGBA8_sRGB','R8_repeat'],'results':rows},indent=2))
else:raise ValueError(mode)

"""FP32-shaped source radius plus R8 LOD quantization; no GPU."""
import numpy as np, math, json
from pathlib import Path
F=np.float32
rng=np.random.default_rng(481744)
eps=np.finfo(F).eps
def fma(a,b,c):return (np.asarray(a,np.float64)*np.asarray(b,np.float64)+np.asarray(c,np.float64)).astype(F)
def rough(code):
    r=np.asarray(code,F)/F(255);r=np.where(r>F(.5),F(1)-r,r)
    return r/F(127/255)
def angles(r):return np.minimum(r,F(.999))*F(math.pi)*F(.5)
def source(r,h,contract=False):
    a=F(2)*np.tan(angles(r))*h; a2=a*a;fh2=F(4)*h*h
    den=fma(a,a,fh2) if contract else a2+fh2
    return a*(np.sqrt(den)-a)/(F(4)*h)
def rationalized(r,h):
    a=F(2)*np.tan(angles(r))*h; a2=a*a;fh2=F(4)*h*h
    # Direct rationalization avoids subtractive loss, but still 0/0 at h=0.
    return (a*fh2)/(F(4)*h*(np.sqrt(a2+fh2)+a))
def dimensionless_tan(r,h):
    t=np.tan(angles(r));return h*t/(np.sqrt(F(1)+t*t)+t)
def qsin(r):
    s=np.sin(angles(r));return s/(F(1)+s)
def simple(r,h):return h*qsin(r)
def radius64(r,h):
    s=np.sin(np.minimum(r.astype(float),.999)*math.pi*.5)
    return h.astype(float)*s/(1+s)
def level(rad,h,W,m):
    return np.clip(np.log2(rad*F(W)/F(16)+F(1)),F(0),F(m))*np.power(np.clip(F(1.25)-h,F(0),F(1)),F(.2))
def level64(radius,h,W,m):
    return np.clip(np.log2(1+radius*W/16),0,m)*np.clip(1.25-h.astype(float),0,1)**.2
def route(r,h,W,m,radius_func=source):
    # Only active pixels at trace cutoff. Roughness=0 writes mip zero.
    valid=(r>F(.001))&(r<F(.7))
    return np.where(valid,level(radius_func(r,h),h,W,m),F(0))
def exact_level(r,h,W,m):
    return np.where((r>F(.001))&(r<F(.7)),level64(radius64(r,h),h,W,m),0.)
def metadata(W,m,tight=False):
    if m<=0:return F(1) # degenerate no mips, always writes zero
    # Conservative simple half-radius bound. Tight bound includes exact shader roughness cutoff .7.
    if not tight:B=min(m,math.log2(1+1.25*W/32))
    else:
        q=math.sin(.7*math.pi/2)/(1+math.sin(.7*math.pi/2)); c=W*q/16
        lo,hi=.25,1.25
        def fun(h):return 5*c*(1.25-h)-(1+c*h)*math.log1p(c*h)
        if fun(lo)<=0:hi=lo
        elif fun(hi)>=0:lo=hi
        else:
            for _ in range(60):
                mid=(lo+hi)/2
                if fun(mid)>0:lo=mid
                else:hi=mid
        # Monotone envelope bound: unclipped log maximizer plus mip clamp.
        # If cap occurs earlier than root, optimum at cap (or h=.25 when cap already reached).
        cap=math.expm1(m*math.log(2))/c
        if cap<lo:
            h=max(.25,cap); B=min(m,math.log2(1+c*h))*min(1,1.25-h)**.2
        else:
            B=min(m,math.log2(1+c*hi))*min(1,1.25-lo)**.2
        # cap may fall inside final bisection bracket; monotone envelope still bounds.
    # Margin not proof for unknown GPU transcendentals, must verify hardware.
    out=F(B+64*eps*max(1,B))
    return np.nextafter(out,F(np.inf))
def quantize(x,s):
    x=np.asarray(x);s=F(s);v=np.asarray(x,F)/s
    q=np.rint(np.clip(v,0,1).astype(float)*255)
    # hardware tie rounding unknown; ideal nearest UNORM reference only
    return q.astype(F)/F(255)*s,q
def stat(ref,v):
    e=np.abs(ref-v);f=np.isfinite(e)
    return {'finite':int(f.sum()),'nonfinite':int((~f).sum()),'rms':float(np.sqrt(np.mean(e[f]**2))) if np.any(f) else None,'max':float(np.max(e[f])) if np.any(f) else None}
def mipmax(W,H):return int(math.floor(math.log2(min(W,H))))
def main():
    result={}
    with np.errstate(all='ignore'):
        # All actual signed folded R8 bytes × dense log sweep + zero and long lengths.
        codes=np.repeat(np.arange(256),2048)
        hs=np.tile(np.concatenate(([0.],np.geomspace(1e-30,1.6,1023),np.linspace(0,2,1024))),256).astype(F)
        r=rough(codes);valid=(r>F(.001))&(r<F(.7)); positive=valid&(hs>0)
        ref=radius64(r,hs)
        result['radius']={k:stat(ref[positive],v(r,hs)[positive]) for k,v in [('source',source),('source_fma',lambda r,h:source(r,h,True)),('rationalized',rationalized),('dimensionless_tan',dimensionless_tan),('sine_exact',simple)]}
        result['radius']['zero_valid']={k:int((~np.isfinite(v(r,hs)[valid&(hs==0)])).sum()) for k,v in [('source',source),('rationalized',rationalized),('dimensionless_tan',dimensionless_tan),('sine_exact',simple)]}
        # Normal operating lengths exclude tiny underflow stresses; use actual R8 cutoff.
        typical=valid&(hs>=1e-6)&(hs<=1.6)
        result['radius']['normal_length']={k:stat(ref[typical],v(r,hs)[typical]) for k,v in [('source',source),('source_fma',lambda r,h:source(r,h,True)),('rationalized',rationalized),('dimensionless_tan',dimensionless_tan),('sine_exact',simple)]}
        print('radius',result['radius'])
        for W,H in [(320,180),(640,360),(960,540),(1920,1080),(3840,2160),(8192,1024),(16384,64),(1024,1)]:
            m=mipmax(W,H);k=str((W,H));N=180000
            r=rough(rng.integers(0,256,N));h=rng.uniform(0,1.6,N).astype(F)
            # Include exact zero, clamp threshold, realistic log lengths (near start).
            h[:40]=0;h[40:80]=F(1.25);h[80:40000]=np.exp(rng.uniform(np.log(1e-6),np.log(1.6),39920))
            exact=exact_level(r,h,W,m);old=route(r,h,W,m);new=route(r,h,W,m,simple)
            s=metadata(W,m);t=metadata(W,m,True)
            qold,cold=quantize(old,14);qnew,cnew=quantize(new,14)
            mask=np.isfinite(old);active=(r>F(.001))&(r<F(.7))&(h<1.25)&(h>0)
            res={'mips_max':m,'simple_scale':float(s),'tight_scale':float(t),'observed_max':float(np.max(exact)),'source_level':stat(exact,old),'sine_level':stat(exact,new),'same_scale_byte_diffs':int(np.sum((cold!=cnew)&mask)),'old_nonfinite':int((~mask).sum()),'active':int(active.sum()),'scale_bounds':int(np.sum(new>s)),'tight_bounds':int(np.sum(new>t)),'source_fixed14':stat(exact, qold),'new_fixed14':stat(exact,qnew)}
            nested_k=max(1,min(255,math.floor(14/(float(t)+.001)))) if m else 14
            nested=F(14/nested_k)
            res['nested_k']=nested_k;res['nested_scale']=float(nested)
            assert m==0 or nested>=t
            for name,S in [('actual_mip_count',max(m,1)),('simple_bound',s),('tight_bound',t),('nested_grid',nested)]:
                q,c=quantize(new,S);res[name]=stat(exact,q);res[name]['worst_quantization_bound']=float(S)/510
                res[name]['worse_than_fixed14_count']=int(np.sum(np.abs(q-exact)>np.abs(qnew-exact)+1e-12))
                res[name]['active_rms']=stat(exact[active],q[active])['rms'] if np.any(active) else 0
                res[name]['worse_by_gt_1e-6']=int(np.sum(np.abs(q-exact)>np.abs(qnew-exact)+1e-6))
            assert res['scale_bounds']==res['tight_bounds']==0
            result[k]=res
            print(k, {q:res[q] for q in ['mips_max','simple_scale','tight_scale','observed_max','same_scale_byte_diffs','old_nonfinite','new_fixed14','actual_mip_count','simple_bound','tight_bound','nested_grid']})
    Path('results.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()

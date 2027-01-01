"""Original cross-paper numerical witness; procedural two-frequency bright-pass.
No scene, shader, hardware timing or proof claim.
"""
import math,json
import numpy as np
from pathlib import Path
rng=np.random.default_rng(2402)

def cos_int(omega,phase,l,r):
    h=r-l
    return h*math.cos(omega*(l+r)*.5+phase)*np.sinc(omega*h/(2*math.pi))

def arcs(a,b,w,phi):
    if b<1e-14 or w<1e-12:
        return [(0.,1.)] if a+b*math.cos(phi)>0 else []
    h=-a/b
    if h<=-1: return [(0.,1.)]
    if h>=1: return []
    k=math.acos(h);out=[]
    low=math.floor((phi-k)/(2*math.pi))-1
    high=math.ceil((phi+w+k)/(2*math.pi))+1
    for n in range(low,high+1):
        l=max(0.,(2*math.pi*n-k-phi)/w)
        r=min(1.,(2*math.pi*n+k-phi)/w)
        if l<r:out.append((l,r))
    return out

def measure(a,b,w,phi):
    return sum(r-l for l,r in arcs(a,b,w,phi))

def analytic(a,b,w,p,c,v,q):
    intervals=arcs(a,b,w,p)
    first=sum(a*(r-l)+b*cos_int(w,p,l,r) for l,r in intervals)
    correction=sum(c*cos_int(v,q,l,r) for l,r in intervals)
    width=abs(c)*max(0,measure(a+abs(c),b,w,p)-measure(a-abs(c),b,w,p))
    # Convex hinge residual: nonnegative, at most |c| on |f|<=|c|.
    lower=first+correction
    upper=lower+width
    return max(0.,lower),max(0.,upper),first,len(intervals)

def sample(a,b,w,p,c,v,q,n):
    t=(np.arange(n)+.5)/n
    return float(np.mean(np.maximum(a+b*np.cos(w*t+p)+c*np.cos(v*t+q),0)))

def exact_reference(a,b,w,p,c,v,q):
    # Root isolated with dense sign brackets, then integrate each positive region
    # analytically. Independently compare dense quadrature; very narrow missing
    # tangent regions can defeat sign bracketing, so not an exact general oracle.
    t=np.linspace(0,1,4097)
    ys=a+b*np.cos(w*t+p)+c*np.cos(v*t+q)
    roots=[0.,1.]
    f=lambda z:a+b*math.cos(w*z+p)+c*math.cos(v*z+q)
    for i in np.flatnonzero((ys[:-1]>0)!=(ys[1:]>0)):
        l=float(t[i]);r=float(t[i+1]);sg=f(l)>0
        for j in range(36):
            mid=(l+r)/2
            if (f(mid)>0)==sg:l=mid
            else:r=mid
        roots.append((l+r)/2)
    roots.sort()
    return sum(a*(r-l)+b*cos_int(w,p,l,r)+c*cos_int(v,q,l,r)
               for l,r in zip(roots[:-1],roots[1:]) if f((l+r)/2)>0)

def adaptive_interval(a,b,w,p,c,v,q,tolerance=.002):
    # Strong ordinary signed-interval baseline: local Taylor variation
    # test certifies no zero crossing, then integrate exactly on that interval.
    # At unresolved tiny intervals use midpoint with global Lipschitz error budget.
    d2=abs(b*w*w)+abs(c*v*v)
    stack=[(0.,1.)]; value=0.; nodes=0; uncert=0.
    while stack:
        l,r=stack.pop(); m=(l+r)*.5;h=(r-l)*.5
        phase=w*m+p;phase2=v*m+q
        f=a+b*math.cos(phase)+c*math.cos(phase2)
        df=-b*w*math.sin(phase)-c*v*math.sin(phase2)
        nodes+=1
        variation=abs(df)*h+.5*d2*h*h
        if f>variation:
            value+=a*(r-l)+b*cos_int(w,p,l,r)+c*cos_int(v,q,l,r)
        elif f < -variation:
            continue
        elif variation<=tolerance or h<2**-22:
            value+=max(0,f)*(r-l);uncert+=variation*(r-l)
        else:
            stack.extend([(l,m),(m,r)])
    return value,nodes,uncert

errors={k:[] for k in ('first_only','sample8','sample16','sample32','sample64','certified_mid','guarded_hybrid','admitted_mid','adaptive_interval')}
max_miss=0;true_ref_error=0;admitted=0;cases=[];counts=[];adaptive_nodes=[];adaptive_bounds=[];adaptive_miss=0.
for group,cmax in enumerate([.005,.025,.1,.35]):
    for k in range(200):
        b=float(rng.uniform(.3,1.6));a=float(rng.uniform(-1.1,1.1)*b)
        w=float(rng.uniform(.05,40));v=float(rng.uniform(.05,120))
        p=float(rng.uniform(-math.pi,math.pi));q=float(rng.uniform(-math.pi,math.pi))
        c=float(rng.uniform(0,cmax)*b)
        pars=(a,b,w,p,c,v,q)
        lo,hi,first,n=analytic(*pars)
        ref=exact_reference(*pars)
        high=sample(*pars,32768)
        true_ref_error=max(true_ref_error,abs(ref-high))
        max_miss=max(max_miss,lo-ref,ref-hi,0)
        mid=(lo+hi)*.5
        ok=(hi-lo)<=.004 and n<=8
        admitted+=int(ok);counts.append(n)
        values={"first_only":first,**{f"sample{n}":sample(*pars,n) for n in (8,16,32,64)},"certified_mid":mid}
        values["guarded_hybrid"]=mid if ok else values["sample64"]
        av,nn,ar=adaptive_interval(*pars)
        values["adaptive_interval"]=av;adaptive_nodes.append(nn);adaptive_bounds.append(ar)
        adaptive_miss=max(adaptive_miss,abs(av-ref)-ar,0)
        if ok:errors["admitted_mid"].append(mid-ref)
        for key,x in values.items():errors[key].append(x-ref)
        cases.append((pars,hi-lo,n,ok,ref,mid,values["sample16"]))
out={"scope":"author-controlled procedural two cosine carriers, constant envelope; no geometry, occlusion, frame reprojection, engine or GPU",
     "cases":len(cases),"reference_dense_max_abs_diff":true_ref_error,"max_bound_miss":max_miss,
     "bound_width_limit":.004,"admitted":admitted,"max_intervals":max(counts),"mean_intervals":float(np.mean(counts)),
     "adaptive_interval_mean_nodes":float(np.mean(adaptive_nodes)),"adaptive_interval_max_nodes":max(adaptive_nodes),"adaptive_bound_miss":adaptive_miss,"adaptive_max_bound":max(adaptive_bounds),
     "rms":{k:float(np.sqrt(np.mean(np.array(z)**2))) for k,z in errors.items()},
     "max_abs":{k:float(np.max(np.abs(z))) for k,z in errors.items()}}
# Independent exact controls (single carrier/no residual and constant nonthreshold cases).
for pars in [(.2,1.,30.,.4,0.,30.,.2),(2.,1.,20.,.9,.2,50.,2.),(-2.,1.,10.,1.,.1,5.,1.)]:
    lo,hi,_,_=analytic(*pars);r=exact_reference(*pars)
    assert abs(lo-r)<1e-10 and abs(hi-r)<1e-10
print(json.dumps(out,indent=2))
Path('results.json').write_text(json.dumps(out,indent=2))

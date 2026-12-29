import json,sys,math,hashlib
from fractions import Fraction as F
from collections import defaultdict
import numpy as np
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def vadd(a,b):return tuple(x+y for x,y in zip(a,b))
def direction(x):
    s=max(abs(v) for v in x)
    if s==0:return (0.,0.,0.)
    y=tuple(float(v/s) for v in x)
    n=math.hypot(*y)
    return tuple(v/n for v in y)
def deviation(a,b):
    if a is None:return math.pi
    if not all(math.isfinite(x) for x in a):return math.pi
    if math.hypot(*a)<.5 or math.hypot(*b)<.5:return 0. if math.hypot(*a)<1e-12 and math.hypot(*b)<1e-12 else math.pi
    # stable atan2 rather than acos dot
    a=direction(a);b=direction(b)
    return math.atan2(math.hypot(*cross(a,b)),dot(a,b))
def lo(x):return math.nextafter(x,-math.inf)
def hi(x):return math.nextafter(x,math.inf)
def addI(a,b):return lo(a[0]+b[0]),hi(a[1]+b[1])
def subI(a,b):return lo(a[0]-b[1]),hi(a[1]-b[0])
def mulI(a,b):
    q=[x*y for x in a for y in b]
    return lo(min(q)),hi(max(q))
def squareI(a):
    aa=a[0]*a[0];bb=a[1]*a[1]
    z=0. if a[0]<=0<=a[1] else min(aa,bb)
    return max(0.,lo(z)),hi(max(aa,bb))
def divI(a,b):
    if b[0]<=0:return (-math.inf,math.inf)
    q=[x/y for x in a for y in b]
    return lo(min(q)),hi(max(q))
def crossI(a,b):return (subI(mulI(a[1],b[2]),mulI(a[2],b[1])),subI(mulI(a[2],b[0]),mulI(a[0],b[2])),subI(mulI(a[0],b[1]),mulI(a[1],b[0])))
def dotI_sqr(a):
    v=[squareI(x) for x in a]
    return addI(addI(v[0],v[1]),v[2])
def negI(a):return -a[1],-a[0]
def fint(x):return F.from_float(float(x))
def groups_for(case):
    p=[tuple(float(np.float32(x)) for x in v) for v in case['positions']]
    groups=case['groups'];flip=case['flip'];N=len(p)
    exact=[tuple(fint(x) for x in q) for q in p]
    corners=[];f64=defaultdict(list);iv=defaultdict(list);ref=defaultdict(list);flags=defaultdict(list)
    for k in range(0,N,3):
        pp=p[k:k+3];qq=exact[k:k+3]
        for j in range(3):
            a=sub(pp[(j+1)%3],pp[j]);b=sub(pp[(j+2)%3],pp[j])
            ar=sub(qq[(j+1)%3],qq[j]);br=sub(qq[(j+2)%3],qq[j])
            c=cross(a,b);cr=cross(ar,br)
            # Plane is CLOCKWISE by default, equivalent to negative cross of forward corner edges.
            sign=1 if flip else -1
            c=tuple(sign*x for x in c);cr=tuple(sign*x for x in cr)
            a2=dot(a,a);b2=dot(b,b);a2r=dot(ar,ar);b2r=dot(br,br)
            den=a2*b2;denr=a2r*b2r
            # exact degeneracy known for oracle, QA conservative refuses any group touching it.
            zero=(denr==0 or all(x==0 for x in cr))
            sin_angle2=F(0) if denr==0 else dot(cr,cr)/denr
            if groups[k+j]==-1:
                key=('flat',k+j)
                x=c;xr=cr
            else:
                key=('smooth',p[k+j],groups[k+j])
                x=tuple(v/den for v in c) if den>0 else (0.,0.,0.)
                xr=tuple(v/denr for v in cr) if denr else (F(0),F(0),F(0))
            ai=[subI((x,x),(y,y)) for x,y in zip(pp[(j+1)%3],pp[j])]
            bi=[subI((x,x),(y,y)) for x,y in zip(pp[(j+2)%3],pp[j])]
            ci=crossI(ai,bi)
            if sign==-1:ci=tuple(negI(x) for x in ci)
            # Exact-zero classification is oracle-only; strict guard may refuse these regardless.
            if groups[k+j]==-1:xi=ci
            else:
                di=mulI(dotI_sqr(ai),dotI_sqr(bi))
                xi=tuple(divI(x,di) for x in ci) if di[0]>0 else ((-math.inf,math.inf),)*3
            flags[key].append((zero,sin_angle2))
            f64[key].append(x);iv[key].append(xi);ref[key].append(xr);corners.append(key)
    out={}
    # Risk check intentionally examines each represented face and propagates to every corner group.
    risk=defaultdict(bool)
    with np.errstate(all='ignore'):
      pv=np.array(p,dtype=np.float32)
      for k in range(0,N,3):
        e=np.array([pv[k+1]-pv[k],pv[k+2]-pv[k+1],pv[k]-pv[k+2]],dtype=np.float32)
        m=np.max(abs(e),axis=1)
        raw=np.cross(e[0],-e[2]);cs=np.sum(raw*raw,dtype=np.float32)
        flagged=bool(np.any(~np.isfinite(m)) or np.any(m<2.**-24) or np.any(m>2.**24) or not np.isfinite(cs) or cs<2.**-100 or cs>2.**100)
        for j in range(3):risk[corners[k+j]]|=flagged
    for key,xs in f64.items():
        cand=tuple(math.fsum(v[j] for v in xs) for j in range(3))
        exactsum=tuple(sum(v[j] for v in ref[key]) for j in range(3))
        interval=[]
        for j in range(3):
            cur=(0.,0.)
            for arr in iv[key]:
                cur=addI(cur,arr[j])
            interval.append(cur)
        nv=math.hypot(*cand);abs_contrib=math.fsum(math.hypot(*v) for v in xs)
        cond=nv/abs_contrib if abs_contrib else 0.
        # arithmetic enclosure certificate; separate conservative modelling flags reduce auto-suggested repair.
        valid_int=all(math.isfinite(x) for i in interval for x in i)
        interval_ok=all((not valid_int) or (fint(i[0])<=v<=fint(i[1])) for i,v in zip(interval,exactsum))
        radius=hi(hi(math.hypot(*(max(hi(abs(v-i[0])),hi(abs(i[1]-v))) for v,i in zip(cand,interval))))) if valid_int else math.inf
        nv_low=lo(lo(nv))
        ratio=hi(radius/nv_low) if nv_low>0 and valid_int else math.inf
        # For r <= .5, asin(r) <= 2r; avoids relying on libm inverse trig rounding in certificate.
        angle=hi(2*ratio) if ratio<=.5 else math.inf
        canddir=direction(cand);refdir=direction(exactsum)
        has_degen=any(z for z,s in flags[key])
        near_collinear=any(s<F(1,2**24) for z,s in flags[key])
        cert=valid_int and ratio<1e-6 and cond>=1e-6 and not has_degen and not near_collinear
        out[key]={'candidate':canddir,'exact':refdir,'certificate':cert,'angle_bound':angle,'interval_ok':interval_ok,'finite_interval':valid_int,'condition':cond,'degenerate':has_degen,'near_collinear':near_collinear,'exact_zero':all(v==0 for v in exactsum),'face_risk':risk[key]}
    return p,corners,out
def main():
    cases=json.load(open(sys.argv[1]));raw=json.load(open(sys.argv[2]));native={c['id']:c for c in raw['cases']}
    summaries=defaultdict(lambda:defaultdict(int));witnesses={};checks=defaultdict(int);max_angle=0.;max_packed_angle=0.;worst_native=0.;representable_pairs={}
    for c in cases:
        n=native[c['id']];p,keys,stats=groups_for(c)
        # Native cross-check: exact represented coordinate and expanded UV order, indexed counts.
        expect_uv=np.array(c['uv'],dtype=np.float32)
        actual_uv=np.array(n['uv'],dtype=np.float32)
        if not np.array_equal(expect_uv,actual_uv):checks['uv_mismatch']+=1
        if not np.array_equal(np.array(p,dtype=np.float32),np.array(n['positions'],dtype=np.float32)):checks['position_mismatch']+=1
        if bool(n['index_count'])!=bool(c['indexed']):checks['index_mode_mismatch']+=1
        bad=0;cert_bad=0;zero_bad=0
        # Group-level native output invalidity captures overflow in the accumulated old sum too.
        unit_fail=defaultdict(bool)
        for i,key in enumerate(keys):
            v=n['normals'][i]
            unit_fail[key]|=v is None or abs(math.hypot(*v)-1)>1e-3
        # uniform scale class; ordinary mixed edges is separate, not hidden by global-scale bucket
        exponent=round(math.log2(c['scale']))
        cats=['all','shape_'+c['shape'],'scale2_'+str(exponent),'indexed_'+str(c['indexed']),'flip_'+str(c['flip'])]
        if abs(exponent)<=16 and c['shape'] not in ['mixed_edge_scale','offset_triangle','near_collinear','random_fan']:cats.append('ordinary')
        for group in stats.values():
            checks['groups']+=1
            checks['finite_interval_groups']+=int(group['finite_interval'])
            if not group['interval_ok']:checks['interval_enclosure_violation']+=1
            if group['certificate']:
                checks['certified_groups']+=1
                d=deviation(group['candidate'],group['exact'])
                max_angle=max(max_angle,d)
                packed=tuple(float(np.float32(v)) for v in group['candidate'])
                max_packed_angle=max(max_packed_angle,deviation(packed,group['exact']))
                if d>group['angle_bound']+1e-12:checks['angle_bound_violation']+=1
            if group['exact_zero']:checks['exact_zero_groups']+=1
        for i,key in enumerate(keys):
            g=stats[key];v=n['normals'][i];ref=g['exact'];cand=g['candidate']
            d=deviation(v,ref)
            nonunit=v is None or abs(math.hypot(*v)-1)>1e-3
            # Exact zero groups are valid only with a zero vector (never invent direction).
            native_bad=(v is None or math.hypot(*v)>1e-8) if g['exact_zero'] else (nonunit or d>1e-3)
            marked=g['face_risk'] or unit_fail[key]
            proposed=marked and g['certificate'] and (nonunit or deviation(v,cand)>1e-3)
            corrected_native=tuple(float(np.float32(x)) for x in cand) if proposed else v
            after_bad=(corrected_native is None or math.hypot(*corrected_native)>1e-8) if g['exact_zero'] else (corrected_native is None or abs(math.hypot(*corrected_native)-1)>1e-3 or deviation(corrected_native,ref)>1e-3)
            if native_bad:
                bad+=1;worst_native=max(worst_native,d)
                if g['certificate']:cert_bad+=1
                if g['exact_zero']:zero_bad+=1
                if c['shape'] not in witnesses or (g['certificate'] and not witnesses[c['shape']]['certificate']):
                    witnesses[c['shape']]={'id':c['id'],'shape':c['shape'],'scale':c['scale'],'flip':c['flip'],'indexed':c['indexed'],'corner':i,'native':v,'exact':ref,'candidate':cand,'certificate':g['certificate'],'angle_bound':g['angle_bound'] if math.isfinite(g['angle_bound']) else None,'positions':c['positions'],'groups':c['groups']}
            for cat in cats:
                s=summaries[cat];s['corners']+=1;s['native_bad']+=int(native_bad);s['native_nonfinite']+=int(v is None);s['native_zero_when_nonzero']+=int(not g['exact_zero'] and v is not None and math.hypot(*v)<1e-8)
                s['certified_corners']+=int(g['certificate']);s['certified_native_bad']+=int(native_bad and g['certificate']);s['exact_zero_corners']+=int(g['exact_zero']);s['bad_exact_zero']+=int(native_bad and g['exact_zero']);s['guard_marked_corners']+=int(marked);s['guard_proposed_repairs']+=int(proposed);s['guard_certified_bad_unmarked']+=int(native_bad and g['certificate'] and not marked);s['guard_bad_after']+=int(after_bad);s['guard_new_bad']+=int(after_bad and not native_bad);s['face_only_marked_corners']+=int(g['face_risk']);s['face_only_certified_bad_unmarked']+=int(native_bad and g['certificate'] and not g['face_risk'])
        for cat in cats:
            s=summaries[cat];s['cases']+=1;s['case_has_bad']+=int(bad>0);s['case_has_certified_bad']+=int(cert_bad>0)
    # Explicit shape-scale invariance control using exact represented directions, compare corresponding uniform power-of-two scales.
    # Some extreme random fans have different corner shape; only deterministic shape groups.
    for c in cases:
        if c['shape'] in ['offset_triangle','mixed_edge_scale','random_fan']:continue
        _,ks,gs=groups_for(c)
        dirs=[gs[k]['exact'] for k in ks]
        name=(c['shape'],c['indexed'],c['flip'])
        if c['scale']==1.:representable_pairs[name]=dirs
    max_invariance=0.;invariance=0
    for c in cases:
        name=(c['shape'],c['indexed'],c['flip'])
        if name not in representable_pairs:continue
        _,ks,gs=groups_for(c);dirs=[gs[k]['exact'] for k in ks]
        max_invariance=max(max_invariance,max(deviation(a,b) for a,b in zip(dirs,representable_pairs[name])))
        invariance+=len(dirs)
    out={'native_version':raw['version'],'native_failed_case_records':raw['failures'],'checks':dict(checks),'max_certified_candidate_angle_error_rad':max_angle,'max_certified_packed_angle_error_rad':max_packed_angle,'max_native_bad_angle_rad':worst_native,'scale_invariance_exact_corner_checks':invariance,'max_exact_invariance_angle_rad':max_invariance,'summary':{k:dict(v) for k,v in summaries.items()},'witnesses':witnesses}
    print(json.dumps(out,indent=2,allow_nan=False))
if __name__=='__main__':main()

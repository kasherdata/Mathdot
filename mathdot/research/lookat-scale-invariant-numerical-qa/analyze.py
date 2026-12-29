import json,sys,math
from collections import defaultdict
from fractions import Fraction as F
import numpy as np
EPS=np.float32(1e-5)
def nrm(a):
    a=np.asarray(a,dtype=np.float64);m=np.max(abs(a))
    if not m:return np.zeros(3)
    a=a/m;return a/np.linalg.norm(a)
def exact3(v):return tuple(F.from_float(float(np.float32(x))) for x in v)
def cp(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def dp(a,b):return sum(x*y for x,y in zip(a,b))
def exact_dir(v):
    m=max(abs(x) for x in v)
    if not m:return np.zeros(3)
    return nrm([float(x/m) for x in v])
def oracle(t,u,front):
    tr=exact3(t);ur=exact3(u);cross=cp(ur,tr);d=dp(tr,tr)*dp(ur,ur)
    if not d or all(x==0 for x in cross):return None,0.
    s2=dp(cross,cross)/d
    s=math.sqrt(float(s2))
    sign=1 if front else -1
    z=exact_dir(tr)*sign;x=exact_dir(cross)*sign;y=nrm(np.cross(z,x))
    return np.array([x,y,z]),s
def candidate64(t,u,front):
    t=np.asarray(t,dtype=np.float64);u=np.asarray(u,dtype=np.float64)
    sign=1 if front else -1
    z=nrm(t)*sign;x=nrm(np.cross(u,t))*sign;y=nrm(np.cross(z,x))
    # reproject x using y×z to ensure orthonormal basis despite final finite arithmetic.
    x=nrm(np.cross(y,z));return np.array([x,y,z],dtype=np.float32).astype(float)
def fsquare(v):return np.float32(np.float32(v[0]*v[0]+v[1]*v[1])+v[2]*v[2])
def fnorm(v):
    v=np.asarray(v,dtype=np.float32)
    if not np.isfinite(v).all():return np.zeros(3,np.float32)
    l=fsquare(v)
    if l==0:return np.zeros(3,np.float32)
    return v/np.sqrt(l)
def stable32(v):
    v=np.asarray(v,dtype=np.float32);m=np.max(abs(v))
    if not m:return np.zeros(3,np.float32)
    return fnorm(v/m)
def cross32(a,b):
    return np.array([a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dtype=np.float32)
def candidate32(t,u,front):
    sign=1 if front else -1
    z=stable32(t)*sign;x=stable32(cross32(stable32(u),z));y=stable32(cross32(z,x));x=stable32(cross32(y,z))
    return np.array([x,y,z],dtype=np.float32).astype(float)
def source_flags(t,u,front):
    t=np.array(t,dtype=np.float32);u=np.array(u,dtype=np.float32)
    z=fnorm(t)*(1 if front else -1);x=cross32(u,z)
    branch=bool(np.all(abs(x)<EPS))
    # Scale risk captures F32 overflow/underflow before normalization; use reported native matrix for final validity.
    abnormal=not np.isfinite(x).all() or abs(float(fsquare(z))-1)>1e-5
    return branch,abnormal
def matrix(r):
    if not r or any(v is None for v in r['columns']):return None
    return np.array(r['columns'],dtype=np.float32).astype(float)
def angle(a,b):
    if not np.isfinite(a).all() or np.linalg.norm(a)<.5:return math.pi
    a=nrm(a);b=nrm(b);return math.atan2(np.linalg.norm(np.cross(a,b)),np.dot(a,b))
def metrics(b,ref):
    if b is None:return {'orth':math.inf,'deterr':math.inf,'forward':math.pi,'up':math.pi,'right':math.pi}
    orth=float(np.max(abs(b@b.T-np.eye(3))));deterr=abs(float(np.linalg.det(b))-1)
    return {'orth':orth,'deterr':deterr,'forward':angle(b[2],ref[2]),'up':angle(b[1],ref[1]),'right':angle(b[0],ref[0])}
def bad(m):return m['orth']>1e-5 or m['deterr']>1e-5 or max(m['forward'],m['up'],m['right'])>1e-3
def jsonmetric(v):return {k:(x if math.isfinite(x) else None) for k,x in v.items()}
def main():
    cases=json.load(open(sys.argv[1]));receipt=json.load(open(sys.argv[2]));rows={int(x['id']):x for x in receipt['rows']}
    wrapped=json.load(open(sys.argv[3])) if len(sys.argv)>3 else None
    wr={int(x['id']):x for x in wrapped['rows']} if wrapped else {}
    out=defaultdict(lambda:defaultdict(int));witness={};maxima=defaultdict(lambda:defaultdict(float))
    for c in cases:
        r=rows[c['id']];t=np.array(c['target'],np.float32);u=np.array(c['up'],np.float32)
        if not np.array_equal(t,np.array(r['target'],np.float32)) or not np.array_equal(u,np.array(r['up'],np.float32)):raise RuntimeError("input mismatch")
        native=matrix(r['basis']);front=c['front'];ref,sine=oracle(t,u,front)
        accepted=bool(np.any(abs(t)>=EPS) and np.any(abs(u)>=EPS))
        # Explicit conservative angular gate; true near-collinear behavior remains untouched.
        eligible=accepted and ref is not None and sine>4e-5
        cats=['all','family_'+c['family'],'front_'+str(front)]
        if c['caller']:cats.append('caller')
        for cat in cats:
            z=out[cat];z['rows']+=1;z['accepted_input']+=int(accepted);z['eligible']+=int(eligible);z['held_invalid']+=int(not accepted);z['held_parallel_or_uncertain']+=int(accepted and not eligible)
        if not eligible:
            # no reference roll guarantee under genuinely parallel/invalid or conservative ambiguity
            if wr:
                q=wr[c['id']];w=matrix(q['basis'])
                same=(native is None and w is None) or (native is not None and w is not None and np.asarray(native,dtype=np.float32).tobytes()==np.asarray(w,dtype=np.float32).tobytes())
                for cat in cats:
                    out[cat]['wrapper_held_same_bits']+=int(same and not q['changed'])
                    out[cat]['wrapper_held_changed']+=int(not same or q['changed'])
            continue
        m=metrics(native,ref);c64=candidate64(t,u,front);c32=candidate32(t,u,front)
        a64=metrics(c64,ref);a32=metrics(c32,ref)
        branch,abnormal=source_flags(t,u,front)
        # Source-equivalent result validity threshold, plus actual fallback branch even if determinant=1.
        risk=branch or abnormal or m['orth']>1e-5 or m['deterr']>1e-5
        # Retain old output bit-for-bit if robust direction is already within tolerance.
        changed=bool(risk and (native is None or np.max(abs(native-c64))>1e-5))
        proposal=c64 if changed else native
        p=metrics(proposal,ref)
        if wr:
            q=wr[c['id']];w=matrix(q['basis']);wm=metrics(w,ref)
            same=(native is None and w is None) or (native is not None and w is not None and np.asarray(native,dtype=np.float32).tobytes()==np.asarray(w,dtype=np.float32).tobytes())
            for cat in cats:
                out[cat]['wrapper_changed']+=int(q['changed']);out[cat]['wrapper_unchanged_bits']+=int(same and not q['changed']);out[cat]['wrapper_unexpected_bit_change']+=int(not same and not q['changed']);out[cat]['wrapper_bad']+=int(bad(wm));out[cat]['wrapper_regression']+=int(bad(wm) and not bad(m))
                for k,v in wm.items():maxima[cat]['wrapper_'+k]=max(maxima[cat]['wrapper_'+k],v)
        for cat in cats:
            z=out[cat];z['native_bad']+=int(bad(m));z['native_nonortho']+=int(m['orth']>1e-5 or m['deterr']>1e-5)
            z['native_roll_or_aim_bad']+=int(max(m['forward'],m['up'],m['right'])>1e-3)
            z['false_absolute_fallback_branch']+=int(branch)
            z['risk']+=int(risk);z['guard_changes']+=int(changed);z['bad_after']+=int(bad(p));z['guard_missed_bad']+=int(bad(m) and not risk);z['regression']+=int(bad(p) and not bad(m))
            z['stable32_bad']+=int(bad(a32));z['wide64_bad']+=int(bad(a64))
            for k,v in m.items():maxima[cat]['native_'+k]=max(maxima[cat]['native_'+k],v)
            for k,v in p.items():maxima[cat]['proposal_'+k]=max(maxima[cat]['proposal_'+k],v)
            for k,v in a32.items():maxima[cat]['stable32_'+k]=max(maxima[cat]['stable32_'+k],v)
            for k,v in a64.items():maxima[cat]['wide64_'+k]=max(maxima[cat]['wide64_'+k],v)
        if c['caller']:
            tr=matrix(r['transform']);node=matrix(r['node'])
            # Node scale originally (2,3,4); remove known scale, do not normalize result to hide scaling issue.
            nb=node/np.array([2.,3.,4.])[:,None] if node is not None else None
            mm=metrics(nb,ref)
            out['caller']['transform_matches_basis']+=int(native is not None and tr is not None and np.array_equal(native,tr))
            out['caller']['node_bad']+=int(bad(mm));out['caller']['node_aim_bad']+=int(mm['forward']>1e-3)
            for k,v in mm.items():maxima['caller']['node_'+k]=max(maxima['caller']['node_'+k],v)
            if wr:
                wn=matrix(wr[c['id']]['node']);wnb=wn/np.array([2.,3.,4.])[:,None] if wn is not None else None
                wnm=metrics(wnb,ref);out['caller']['wrapper_node_bad']+=int(bad(wnm));out['caller']['wrapper_node_aim_bad']+=int(wnm['forward']>1e-3);out['caller']['wrapper_node_regression']+=int(bad(wnm) and not bad(mm))
                for k,v in wnm.items():maxima['caller']['wrapper_node_'+k]=max(maxima['caller']['wrapper_node_'+k],v)
        if bad(m):
            label=c['family']+('_nonorth' if m['orth']>1e-5 else '_roll')
            if label not in witness or m['up']>witness[label]['legacy_metrics']['up']:
                witness[label]={'case':c,'native':r,'legacy_metrics':jsonmetric(m),'reference':ref.tolist(),'wide_candidate':c64.tolist(),'candidate_metrics':jsonmetric(p),'sin_angle':sine,'risk':bool(risk),'changed':bool(changed)}
    ramp={}
    for family in ['ramp_nonorth','ramp_roll','ramp_target_overflow']:
      for front in [False,True]:
        cc=[c for c in cases if c['family']==family and c['front']==front]
        rec={}
        for name,table in [('legacy',rows),('wrapper',wr)]:
          if not table:continue
          B=[matrix(table[c['id']]['basis']) for c in cc]
          jumps=[];dets=[]
          for b in B:
              dets.append(float(np.linalg.det(b)) if b is not None else None)
          for a,b in zip(B,B[1:]):
              if a is None or b is None or min(np.linalg.norm(a,axis=1))<.5 or min(np.linalg.norm(b,axis=1))<.5:
                  jumps.append(math.pi)
              else:jumps.append(max(angle(a[j],b[j]) for j in range(3)))
          rec[name]={'n':len(B),'max_axis_jump_rad':max(jumps,default=0),'det_min':min(x for x in dets if x is not None),'det_max':max(x for x in dets if x is not None)}
        ramp[family+'_'+str(front)]=rec
    print(json.dumps({'ramp':ramp,'version':receipt['version'],'wrapper_version':wrapped['version'] if wrapped else None,'summary':{k:dict(v) for k,v in out.items()},'maxima':{k:jsonmetric(v) for k,v in maxima.items()},'witnesses':witness},indent=2,allow_nan=False))
if __name__=='__main__':
    np.seterr(all='ignore')
    main()

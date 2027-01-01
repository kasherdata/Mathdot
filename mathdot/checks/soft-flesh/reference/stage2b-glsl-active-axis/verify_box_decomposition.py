"""Ordinary CPU-double box decomposition vs validated CPU active-set oracle.
This does NOT evaluate GLSL, SPIR-V, binary32 arithmetic or a GPU dispatch."""
import argparse
import itertools
import json
from fractions import Fraction
from pathlib import Path
import struct
import sys
import numpy as np

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--oracle',type=Path,default=Path(__file__).resolve().parent.parent/'stage2b-component-oracle')
args=p.parse_args()
sys.path.insert(0,str(args.oracle.resolve()))
from component_oracle import Recipe,Step,State,assembly,BASE,UPPER,DOFS,INDEX,pack,unpack,rest

def decode(item):
    p=bytes.fromhex(item['params_hex'])
    n=bytes.fromhex(item['inputs_hex'])
    f=struct.unpack('<16f',p[:64]); count=struct.unpack('<4I',p[64:80])
    dt,lag,drag,h,rho,mount,ks,alpha,*holders=f
    r=Recipe(h=h,rho=rho,mount=mount,ks=ks,alpha=alpha,lo=tuple(holders[:3]),travel=holders[3],hi=tuple(holders[4:7]))
    wall=[struct.unpack('<4f',p[96+i*16:112+i*16]) for i in range(count[2])]
    a=np.array(struct.unpack('<160f',n)).reshape(8,5,4)
    old=State(a[:,0,:3].copy(),a[:,1,:3].copy(),np.zeros(4))
    s=Step(dt,lag,drag,a[:,2,:3].copy(),a[:,3,:3].copy(),a[:,4,1].copy(),a[:,4,3].copy(),tuple((tuple(w[:3]),w[3]) for w in wall))
    return r,s,old

def bounds(r,s):
    lo=np.full(20,-np.inf);hi=np.full(20,np.inf)
    rr=rest(r)
    for (i,a),j in INDEX.items():
        if i in BASE:
            lo[j]=r.lo[a]-rr[i,a];hi[j]=r.hi[a]-rr[i,a]
        elif a==2:
            lo[j]=-r.h
        for n,b in s.planes:
            if n[a]==1:
                assert sum(v!=0 for v in n)==1
                lo[j]=max(lo[j],b-rr[i,a])
            elif n[a]==-1:
                assert sum(v!=0 for v in n)==1
                hi[j]=min(hi[j],-b-rr[i,a])
    return lo,hi

def box(A,target,lo,hi):
    """Independent double enumeration: directly solve reduced principal matrix."""
    assert np.all(lo<hi)
    best=None
    for pattern in itertools.product((0,1,2),repeat=len(lo)):
        free=[i for i,k in enumerate(pattern) if k==0]
        fixed=[i for i,k in enumerate(pattern) if k!=0]
        q=np.empty_like(target)
        for i in fixed:
            q[i]=lo[i] if pattern[i]==1 else hi[i]
        if fixed and not np.all(np.isfinite(q[fixed])):
            continue
        if free:
            rhs=(A@target)[free]
            if fixed:
                rhs=rhs-A[np.ix_(free,fixed)]@q[fixed]
            q[free]=np.linalg.solve(A[np.ix_(free,free)],rhs)
        if np.any(q<lo) or np.any(q>hi):
            continue
        g=A@(q-target)
        # Double arithmetic witness tolerance, not physical feasibility tolerance.
        if any(abs(g[i])>1e-13 for i in free):continue
        if any((pattern[i]==1 and g[i]<-1e-13) or (pattern[i]==2 and g[i]>1e-13) for i in fixed):continue
        objective=(q-target)@g
        key=(len(fixed),objective)
        if best is None or key<best[0]:
            best=(key,q.copy())
    assert best is not None
    return best[1],best[0][0]

def split(A,target,lo,hi):
    q=np.empty(20);active=0
    for j in (0,4):
        q[j:j+4],n=box(A[j:j+4,j:j+4],target[j:j+4],lo[j:j+4],hi[j:j+4])
        active+=n
    for j in range(8,20):
        q[j]=min(max(target[j],lo[j]),hi[j])
        active+=int(target[j]!=q[j])
    return q,active

def solve(r,s,old):
    A,K,target,*_=assembly(r,s,old)
    lo,hi=bounds(r,s)
    q,pactive=split(A,target,lo,hi)
    vlo=np.where(q==lo,0,-np.inf)
    vhi=np.where(q==hi,0,np.inf)
    v,vactive=split(A,(q-pack(old.x))/s.dt,vlo,vhi)
    assert np.all(q>=lo) and np.all(q<=hi) and np.all(v>=vlo) and np.all(v<=vhi)
    return unpack(q),unpack(v),pactive,vactive

def exact(a):
    return Fraction(float(a))

def main():
    cases=json.loads(Path(__file__).with_name('fixtures.json').read_text())['fixtures']
    errors=[];counts=[];cap=None
    for item in cases:
        if item['expected_status']==0:
            r,s,old=decode(item)
            q,v,n,nv=solve(r,s,old)
            expected=item['cpu_expected']
            q_ref=np.array([e['x'] for e in expected]);v_ref=np.array([e['v'] for e in expected])
            errors.append((np.max(abs(q-q_ref)),np.max(abs(v-v_ref))))
            counts.append((item['label'],n,nv))
        if item['label']=='active cardinality cap':
            r,s,old=decode(item);_,_,n,nv=solve(r,s,old);cap=[n,nv]
            assert n>8 or nv>8
    assert errors and np.max(errors,axis=0)[0]<1e-12 and np.max(errors,axis=0)[1]<1e-9
    # Exact representability certificate on random signed lattice coordinates.
    rng=np.random.default_rng(38)
    tested=0
    for h in (np.float32(1/64),np.float32(1/32),np.float32(1/16)):
        quantum=np.float32(h/32)
        for k in rng.integers(-131072,131073,size=10000):
            b=np.float32(k)*quantum
            for x in (np.float32(0),h):
                d=np.float32(b-x)
                assert exact(d)==exact(b)-exact(x)
                tested+=1
    print(json.dumps(dict(algorithm='ordinary CPU double principal-submatrix box-QP enumeration',not_shader_execution=True,numeric_cases=len(errors),max_position_delta_m=float(np.max(errors,axis=0)[0]),max_velocity_delta_m_s=float(np.max(errors,axis=0)[1]),active_cap_position_velocity=cap,active_cases=[c for c in counts if c[1] or c[2]],exact_lattice_subtractions=tested),indent=2,sort_keys=True))

if __name__=='__main__':
    main()

"""Public-safe synthetic decorative voxel-union mesh QA; not a physics engine."""
import itertools,json,time,statistics as st,platform
from pathlib import Path
import numpy as np
SEEDS=[20261228,31,97,233]
KINDS=['box','notch','cavity','stair']
SCALES=[.0625,1.,16.]
OFFSETS=[0.,1e3,1e6,1e9,1e12]
METHODS=['origin32','origin64','anchor32-stored','anchor64-stored','anchor64','local32']
I3=np.eye(3)

def cells(kind,seed):
    rng=np.random.default_rng(seed)
    x,y,z=map(int,rng.integers(3,8,3))
    if kind=='box': keep=lambda a,b,c:True
    elif kind=='notch':keep=lambda a,b,c:not(a>=x//2 and b>=y//2 and c>=z//2)
    elif kind=='cavity':keep=lambda a,b,c:not(0<a<x-1 and 0<b<y-1 and 0<c<z-1)
    elif kind=='stair':keep=lambda a,b,c:c<max(1,z-(a+1)//2)
    else:raise ValueError(kind)
    return {(a,b,c)for a in range(x)for b in range(y)for c in range(z)if keep(a,b,c)}

def mesh(vox):
    vs=[];idx={};faces=[]
    def add(c):
        if c not in idx:idx[c]=len(vs);vs.append(c)
        return idx[c]
    for cell in sorted(vox):
        for axis in range(3):
            u=(axis+1)%3;v=(axis+2)%3
            for sign in (-1,1):
                neighbor=list(cell);neighbor[axis]+=sign
                if tuple(neighbor)in vox:continue
                base=list(cell);base[axis]+=int(sign>0)
                cs=[]
                for x,y in [(0,0),(1,0),(1,1),(0,1)]:
                    c=base[:];c[u]+=x;c[v]+=y;cs.append(add(tuple(c)))
                if sign<0:cs.reverse()
                faces.extend([(cs[0],cs[1],cs[2]),(cs[0],cs[2],cs[3])])
    return np.array(vs,dtype='float64'),np.array(faces,dtype='int64')

def oriented_topology(F):
    # Exactly two oppositely-directed uses of each undirected edge. No self-intersection guarantee.
    e=np.stack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],axis=1).reshape(-1,2)
    lo=np.minimum(e[:,0],e[:,1]);hi=np.maximum(e[:,0],e[:,1]);k=np.stack([lo,hi],1)
    sign=np.where(e[:,0]<e[:,1],1,-1)
    order=np.lexsort((hi,lo));k=k[order];sign=sign[order]
    starts=np.r_[0,1+np.nonzero(np.any(np.diff(k,axis=0),axis=1))[0]]
    counts=np.diff(np.r_[starts,len(k)]);s=np.add.reduceat(sign,starts)
    return bool(np.all(lo<hi)and np.all(counts==2)and np.all(s==0))

def affine(seed,kind):
    # Exact dyadic shear/scale. Upper-triangular A has known positive determinant.
    rng=np.random.default_rng(seed+17*KINDS.index(kind));d=rng.choice([.5,.75,1.,1.5,2.],size=3)
    if kind=='stair':d[2]=.125
    A=np.diag(d);A[0,1],A[0,2],A[1,2]=rng.integers(-3,4,3)/8
    # Cyclic permutation of world axes preserves orientation.
    if seed%2:A=A[[2,0,1],:]
    return A,float(np.prod(d))

def oracle(vox,A,det,h):
    # Independent exact voxel-cell integration: analytic uniform cube covariance transformed
    # by affine, then parallel-axis aggregation over nonoverlapping cell interiors.
    C=(np.array(sorted(vox),dtype=float)+.5)@A.T*h
    q=np.mean(C,axis=0);mass=det*h**3*len(C)
    d=C-q;Q=(d.T@d)*(det*h**3)+mass*h*h*(A@A.T)/12
    inertia=np.trace(Q)*I3-Q
    return mass,q,inertia

def moments(v,F,anchored,compute_dtype):
    # Signed tetrahedral boundary integrals. Anchor is a represented vertex, not an
    # assumption of convexity; tetra signs must be preserved. No source implementation copied.
    v=v.astype(compute_dtype,copy=False);anch=v[0].copy() if anchored else np.zeros(3,dtype=compute_dtype)
    a,b,c=(v[F]-anch).transpose(1,0,2)
    cross=np.cross(b,c);w=np.sum(a*cross,axis=1,dtype=compute_dtype)/compute_dtype(6)
    vol=np.sum(w,dtype=compute_dtype)
    zero_area=int(np.count_nonzero(np.all(np.cross(b-a,c-a)==0,axis=1)))
    if not np.isfinite(vol)or vol<=0:return float(vol),None,None,anch.astype(float),zero_area
    S=a+b+c
    centroid=np.sum(w[:,None]*S,axis=0,dtype=compute_dtype)/(compute_dtype(4)*vol)
    # Integral xx^T of tetra with vertices {0,a,b,c}; divide by 20.
    Q=np.einsum('f,fi,fj->ij',w,S,S,dtype=compute_dtype,optimize=False)
    for x in (a,b,c):Q+=np.einsum('f,fi,fj->ij',w,x,x,dtype=compute_dtype,optimize=False)
    Q/=compute_dtype(20)
    QC=Q-vol*np.outer(centroid,centroid)
    inertia=np.trace(QC,dtype=compute_dtype)*np.eye(3,dtype=compute_dtype)-QC
    return float(vol),centroid.astype(float),inertia.astype(float),anch.astype(float),zero_area

def eval_case(vlocal,F,t,truth,h,method):
    m,c,J=truth
    if method=='local32':
        represent=vlocal.astype(np.float32);ans=moments(represent,F,True,np.float32);t0=np.zeros(3)
    else:
        world=vlocal+t;t0=t
        if method=='origin32':ans=moments(world.astype(np.float32),F,False,np.float32)
        elif method=='origin64':ans=moments(world,F,False,np.float64)
        elif method=='anchor32-stored':ans=moments(world.astype(np.float32),F,True,np.float32)
        elif method=='anchor64-stored':ans=moments(world.astype(np.float32),F,True,np.float64)
        elif method=='anchor64':ans=moments(world,F,True,np.float64)
        else:raise ValueError(method)
    vol,com,inertia,a,zero=ans
    ev=abs(vol-m)/m if np.isfinite(vol) else None
    # Preserve anchor + local COM as split representation; compare local error
    # without adding the giant origin and subtracting it again.
    ec=None if com is None or not np.all(np.isfinite(com)) else float(np.linalg.norm((a-t0)+com-c)/h)
    ei=None if inertia is None or not np.all(np.isfinite(inertia)) else float(np.linalg.norm(inertia-J)/np.linalg.norm(J))
    bad=ec is None or ei is None or ev is None or zero>0 or vol<=0
    if not bad:
        # Physical positive inertia check useful guard; not full geometric validation.
        bad=bool(np.min(np.linalg.eigvalsh((inertia+inertia.T)*.5))<=0)
    passed=bool(not bad and ev<=1e-4 and ec<=1e-3 and ei<=1e-3)
    return dict(passed=passed,volume_rel=ev,centroid_voxel_units=ec,central_inertia_rel=ei,invalid_numeric=bool(bad),zero_area=zero)

def negative_controls():
    vox=cells('box',31);V,F=mesh(vox);m,c,J=oracle(vox,np.eye(3),1.,1.)
    flipped=F.copy();flipped[0]=flipped[0,::-1]
    reversed_=F[:,::-1]
    tests=[]
    for kind,f in [('closed',F),('open_missing_face',F[1:]),('single_face_flipped',flipped),('duplicate_face',np.vstack([F,F[:1]])),('global_reversed',reversed_)]:
        ok=oriented_topology(f);vol,*_=moments(V,f,True,np.float64)
        accept=bool(ok and vol>0)
        want=kind=='closed'
        assert accept==want,(kind,ok,vol)
        tests.append(dict(kind=kind,edge_gate=ok,signed_volume=vol,eligible_for_integration=accept,expected=want))
    # Two coincident closed shells with separate vertex indices pass oriented edge
    # topology and positive sum but double physical union volume. Explicit counterexample.
    f=np.vstack([F,F+len(V)]);vv=np.vstack([V,V]);vol,*_=moments(vv,f,True,np.float64)
    assert oriented_topology(f)and abs(vol-2*m)<1e-9
    tests.append(dict(kind='coincident_shells',edge_gate=True,signed_volume=vol,actual_union_volume=m,eligible_for_integration=False,reason='edge gate insufficient; need intersection/duplicate shell validation'))
    return tests

def corpus():
    results=[]
    for seed in SEEDS:
        for kind in KINDS:
            vox=cells(kind,seed);V,F=mesh(vox);assert oriented_topology(F),(seed,kind)
            A,det=affine(seed,kind)
            for h in SCALES:
                local=V@A.T*h;truth=oracle(vox,A,det,h)
                for offset in OFFSETS:
                    # Nonaxis, non-grid center; translations are deliberately far from mesh.
                    t=np.array([offset+.123456789,-1.37*offset+.223456789,.71*offset-.323456789]) if offset else np.zeros(3)
                    for method in METHODS:
                        z=eval_case(local,F,t,truth,h,method)
                        results.append(dict(seed=seed,kind=kind,h=h,offset=offset,method=method,voxel_count=len(vox),triangles=len(F),**z))
    return results

def summarize(r):
    report={}
    for of in OFFSETS:
        block={}
        for method in METHODS:
            a=[z for z in r if z['offset']==of and z['method']==method]
            def p95(key):
                v=[z[key]for z in a if z[key] is not None];return float(np.quantile(v,.95))if v else None
            block[method]=dict(n=len(a),pass_count=sum(z['passed']for z in a),invalid_numeric=sum(z['invalid_numeric']for z in a),degenerate_cases=sum(z['zero_area']>0 for z in a),
               p95_volume_rel=p95('volume_rel'),p95_centroid_voxels=p95('centroid_voxel_units'),p95_inertia_rel=p95('central_inertia_rel'))
        report[str(of)]=block
    return report

def benchmark():
    result=[]
    for side in (10,35):
        vox=set(itertools.product(range(side),repeat=3));V,F=mesh(vox);assert oriented_topology(F)
        v=V+np.array([1e6,-1.37e6,.71e6]);rows={}
        for method,arr,anch,dtype in [('origin64',v,False,np.float64),('anchor64',v,True,np.float64),('local32',V.astype(np.float32),True,np.float32)]:
            ts=[]
            for _ in range(10):
                t=time.perf_counter();moments(arr,F,anch,dtype);ts.append((time.perf_counter()-t)*1000)
            rows[method]=float(st.median(ts))
        ts=[]
        for _ in range(10):
            t=time.perf_counter();oriented_topology(F);ts.append((time.perf_counter()-t)*1000)
        result.append(dict(side=side,triangles=len(F),vertices=len(V),median_moments_ms=rows,median_edge_check_ms=float(st.median(ts))))
    return result
if __name__=='__main__':
    # Sanity exact simple cube side 2: volume=8, centroid=(1,1,1), diagonal inertia=16/3.
    vox=set(itertools.product(range(2),repeat=3));v,f=mesh(vox);x,q,J,a,z=moments(v,f,True,np.float64)
    assert abs(x-8)<1e-12 and np.max(abs(a+q-[1,1,1]))<1e-12 and np.max(abs(J-np.eye(3)*(16/3)))<1e-12 and z==0
    negatives=negative_controls();r=corpus();summary=summarize(r)
    # Explicit precision gate. Author-local f32 must match all independent fixtures,
    # and f64-centered near/moderate world offsets must pass; far values measured, not promised.
    assert all(z['passed']for z in r if z['method']=='local32')
    assert all(z['passed']for z in r if z['method']=='anchor64' and z['offset']<=1e6)
    report=dict(seed_list=SEEDS,shape_types=KINDS,scales=SCALES,offsets=OFFSETS,methods=METHODS,python=platform.python_version(),numpy=np.__version__,
     total_geometries=len(r)//len(METHODS),negative_controls=negatives,summary=summary,timings=benchmark(),cases=r)
    Path('poly-mass-results.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in report.items()if k!='cases'},indent=2,allow_nan=False))

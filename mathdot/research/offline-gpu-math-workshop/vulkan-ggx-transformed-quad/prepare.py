import argparse, hashlib, json, math, struct, time
from pathlib import Path
PI = math.pi
BUDGET = 4096

def gauss(n):
    out=[]
    for i in range(1,(n+1)//2+1):
        z=math.cos(PI*(i-.25)/(n+.5))
        for _ in range(32):
            p0,p1=1.,z
            for j in range(2,n+1): p0,p1=p1,((2*j-1)*z*p1-(j-1)*p0)/j
            pp=n*(z*p1-p0)/(z*z-1)
            nz=z-p1/pp
            if abs(nz-z)<2e-15: z=nz; break
            z=nz
        w=2/((1-z*z)*pp*pp)
        out.append((-z,w))
        if abs(z)>1e-14: out.append((z,w))
    assert len(out)==n
    return out

def make_case(v,r):
    a=r*r; vx=math.sqrt((1-v)*(1+v)); gv=math.hypot(a*vx,v)
    theta=math.acos(v); ya=math.atan(math.tan((PI/2-theta)/2)/a); yb=math.atan(math.tan((PI/2+theta)/2)/a)
    cuts=[0.,ya,yb]
    for k in range(1,8):
        d=10.**(-k)
        if d<yb: cuts.append(d)
        if 0<PI/2-d<yb: cuts.append(PI/2-d)
    cuts=sorted(set(cuts)); m=len(cuts)-1; n=math.isqrt(BUDGET//m)
    assert n>0 and m*n*n<=BUDGET
    gl=gauss(n); inner=[((1+x)/2,w) for x,w in gl]; nodes=[]
    for lo,hi in zip(cuts,cuts[1:]):
        du=hi-lo
        for x,w in gl:
            s=(1+x)/2; ang=PI*s/2; y=lo+du*math.sin(ang)**2
            jac=du*PI/2*math.sin(2*ang); cs=math.cos(y); sn=math.sin(y)
            den=math.hypot(cs,a*sn); hz=cs/den; hs=a*sn/den
            hv0=v*hz; hv1=vx*hs; nl0=v*(hz*hz-hs*hs); nl1=2*vx*hs*hz
            phi=math.acos(max(-1.,min(1.,-nl0/nl1))) if nl1>0 else (PI if nl0>0 else 0.)
            K=w*jac*sn*den*phi/PI
            assert all(math.isfinite(x) for x in (hv0,hv1,nl0,nl1,phi,K)) and 0<=phi<=PI and K>=0
            nodes.append((hv0,hv1,nl0,nl1,phi,K))
    return (v,a*a,gv),nodes,inner

def finite(params,nodes,inner):
    v,a2,gv=params; A=B=0.
    for hv0,hv1,nl0,nl1,phi,K in nodes:
        if not (phi>0 and K>0): continue
        for t,w in inner:
            c=math.cos(phi*t); hv=hv0+hv1*c; nl=nl0+nl1*c
            if hv<=0 or nl<=0: continue
            gl=math.sqrt(a2+(1-a2)*nl*nl); wt=K*w*nl*hv/(nl*gv+v*gl)
            f=(1-min(1.,hv))**5; A+=wt*(1-f); B+=wt*f
    if not (math.isfinite(A+B) and 0<=A and 0<=B and A+B<=1.00001): raise ValueError('finite reference invalid')
    return A,B

def write_new(out,name,data):
    with (out/name).open('xb') as f: f.write(data)
    return {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}

def main():
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);args=p.parse_args();out=args.output
    if not out.is_dir(): raise ValueError('use existing disposable fixture directory')
    cases=[{'v':(i%32+.5)/32,'r':(i//32+.5)/32,'group':'grid'} for i in range(1024)]
    cases += [{'v':v,'r':r,'group':'stress'} for v in [.001,.005,.02,.1,.5,1.] for r in [.01,.075,.25,.9]]
    cases += [{'v':v,'r':r,'group':'held-out'} for v in [.0001,.0003,.0015,.003,.0075,.015,.03,.06,.15,.35,.7,.97,.9999] for r in [.001,.003,.025,.05,.12,.3,.6,.85,.999]]
    assert len(cases)==1165
    start=time.perf_counter(); hdr=bytearray(); outer=bytearray(); inner=bytearray(); inner_offsets={}; plans=[]; total_evals=0
    for case in cases:
        params,nodes,ig=make_case(case['v'],case['r']); n=len(ig); of=len(outer)//32
        if n not in inner_offsets:
            inner_offsets[n]=len(inner)//8
            for t,w in ig: inner.extend(struct.pack('<2f',t,w))
        for a in nodes: outer.extend(struct.pack('<8f',*a,0.,0.))
        hdr.extend(struct.pack('<4I4f',of,len(nodes),inner_offsets[n],n,*params,0.))
        total_evals+=len(nodes)*n;plans.append((params,nodes,ig))
    prep=time.perf_counter()-start; start=time.perf_counter()
    ref=bytearray()
    for params,nodes,ig in plans: ref.extend(struct.pack('<2d',*finite(params,nodes,ig)))
    bake=time.perf_counter()-start; start=time.perf_counter()
    names={'case_headers.bin':hdr,'outer_nodes.bin':outer,'inner_nodes.bin':inner,'finite_ref64.bin':ref,'cases.json':json.dumps(cases,separators=(',',':')).encode()}
    hashes={name:write_new(out,name,data) for name,data in names.items()}
    write=time.perf_counter()-start
    manifest={'version':1,'case_count':len(cases),'budget':BUDGET,'total_evals_upper':total_evals,'outer_count':len(outer)//32,'inner_count':len(inner)//8,'prep_wall_ms':prep*1000,'finite_cpu_bake_wall_ms':bake*1000,'write_wall_ms':write*1000,'files':hashes}
    write_new(out,'manifest.json',json.dumps(manifest,indent=2).encode());print(json.dumps(manifest))
if __name__=='__main__': main()

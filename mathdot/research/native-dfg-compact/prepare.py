import argparse, hashlib, json, math, struct, time
from pathlib import Path
PI=math.pi; BUDGET=4096

def gauss(n):
    out=[]
    for i in range(1,(n+1)//2+1):
        z=math.cos(PI*(i-.25)/(n+.5))
        for _ in range(32):
            p0,p1=1.,z
            for j in range(2,n+1): p0,p1=p1,((2*j-1)*z*p1-(j-1)*p0)/j
            pp=n*(z*p1-p0)/(z*z-1); nz=z-p1/pp
            if abs(nz-z)<2e-15: z=nz; break
            z=nz
        w=2/((1-z*z)*pp*pp); out.append((-z,w))
        if abs(z)>1e-14: out.append((z,w))
    assert len(out)==n
    return out

def case_plan(v,r):
    a=r*r; vx=math.sqrt((1-v)*(1+v)); k=a/2; Dv=v*(1-k)+k
    theta=math.acos(v); ya=math.atan(math.tan((PI/2-theta)/2)/a); yb=math.atan(math.tan((PI/2+theta)/2)/a)
    cuts=[0.,ya,yb]
    for k in range(1,8):
        d=10.**(-k)
        if d<yb: cuts.append(d)
        if 0<PI/2-d<yb: cuts.append(PI/2-d)
    cuts=sorted(set(cuts)); m=len(cuts)-1;n=math.isqrt(BUDGET//m)
    assert 9<=m<=16 and 16<=n<=21 and m*n*n<=BUDGET
    return (v,a*a,Dv,vx),[(lo,PI/2-hi,hi-lo,0.) for lo,hi in zip(cuts,cuts[1:])],n

def new(out,name,data):
    with (out/name).open('xb') as f:f.write(data)
    return {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('output',type=Path);out=ap.parse_args().output
    if not out.is_dir():raise ValueError('use fresh disposable directory')
    cases=[{'x':x,'y':y,'v':(x+.5)/128,'r':(128-y-.5)/128 if y<128 else 1.00390625,'group':'aligned' if y<128 else 'historical_top'} for y in range(129) for x in range(128)]
    assert len(cases)==16512
    start=time.perf_counter(); hdr=bytearray();panels=bytearray();table=bytearray();offsets={};evals=nodes=0;residual=0.;mingap=mindelta=math.inf
    for c in cases:
        params,pp,n=case_plan(c['v'],c['r']); pos=len(panels)//16
        if n not in offsets:
            offsets[n]=len(table)//32
            for x,w in gauss(n):
                t=(1+x)/2;ang=PI*t/2
                raw=struct.pack('<8f',t,w,math.sin(ang)**2,math.cos(ang)**2,w*PI/2*math.sin(2*ang),0.,0.,0.)
                t2,w2,z,zb,ow,pad0,pad1,pad2=struct.unpack('<8f',raw)
                assert all(math.isfinite(z) for z in (t2,w2,z,zb,ow)) and 0<t2<1 and w2>0 and z>0 and zb>0 and abs(z+zb-1)<=2e-7 and ow>0 and pad0==pad1==pad2==0
                table.extend(raw)
        for panel in pp:
            raw=struct.pack('<4f',*panel); lo,gap,delta,pad=struct.unpack('<4f',raw)
            assert all(math.isfinite(x) for x in (lo,gap,delta)) and lo>=0 and gap>0 and delta>0 and pad==0
            residual=max(residual,abs(lo+gap+delta-PI/2));mingap=min(mingap,gap);mindelta=min(mindelta,delta)
            panels.extend(raw)
        hdr.extend(struct.pack('<4I4f',pos,len(pp),offsets[n],n,*params))
        evals+=len(pp)*n*n;nodes+=len(pp)*n
    assert residual<=2e-7 and len(hdr)==528384 and len(panels)==2651056 and len(table)==3552 and evals==65622835 and nodes==3292957
    prep=time.perf_counter()-start;start=time.perf_counter()
    data={'case_headers.bin':hdr,'panels.bin':panels,'gauss.bin':table,'cases.json':json.dumps(cases,separators=(',',':')).encode()}
    files={name:new(out,name,raw) for name,raw in data.items()};write=time.perf_counter()-start
    manifest={'version':2,'case_count':16512,'dimensions':[128,129],'budget':4096,'panel_count':len(panels)//16,'gauss_count':len(table)//32,'total_outer':nodes,'total_evals_upper':evals,'gpu_input_bytes':len(hdr)+len(panels)+len(table),'min_positive_gap':mingap,'min_delta':mindelta,'max_panel_endpoint_residual':residual,'prep_wall_ms':prep*1000,'write_wall_ms':write*1000,'files':files}
    new(out,'manifest.json',json.dumps(manifest,indent=2).encode());print(json.dumps(manifest))
if __name__=='__main__': main()

"""Read-only elimination audit of the *actual refused* native frame run.
No synthetic positive or GPU-length value claimed."""
import json,math,struct,sys
j=json.load(open(sys.argv[1]))
sized={k:len(bytes.fromhex(j[k])) for k in ('points','point_cells','cell_points','stiffness')}
assert sized==dict(points=384,point_cells=256,cell_points=32,stiffness=4)
bank_sizes={'motion':256,'pulls':128,'forces':96,'lasts':256,'walls':384,'pressures':4,'shown':1152,'turn':16,'bones':48}
for f in j['frames']:
    x=struct.unpack('<16f8I20f',bytes.fromhex(f['fixture_hex']))
    d=x[:4]; mat=x[4:8]; lo=x[8:12]; hi=x[12:16]; counts=x[16:20]; owners=x[20:24]; walls=x[24:36]
    dt,lag,drag,h=d; rho,k,ks,alpha=mat
    status=struct.unpack('<8I',bytes.fromhex(f['status_hex']))
    code,node,stage,complete,generation,steps,inject,reserved=status
    assert (code,node,stage,complete)==(2,0xffffffff,0,0)
    assert generation==owners[2] and reserved==0 and 0<steps<=128 and complete<steps and inject!=complete
    assert counts[:2]==(8,1) and counts[2]<=3 and counts[3]==0
    assert owners[0]!=0 and owners[1]!=0 and owners[0]!=owners[1] and owners[2]!=0 and owners[3]==0
    assert all(math.isfinite(v) for v in (*d,*mat,*lo,*hi))
    assert dt>0 and lag>=0 and drag>=0 and h>0 and rho>0 and k>0 and ks>0 and 0<alpha<=1
    assert lo[3]>0 and hi[3]==0 and lo[0]<=0 and lo[1]<=0 and lo[2]<0 and hi[0]>=h and hi[1]>=h and hi[2]==0
    assert math.frexp(h)[0]==0.5 and 1/64<=h<=1/16
    q=h/32; assert q>0 and math.isfinite(q) and lo[3]<=131072*q
    def lattice(v):
        a=v/q
        return math.isfinite(a) and abs(a)<=131072 and a==round(a) and v==a*q
    assert all(lattice(v) for v in (*lo[:2],*hi[:2]))
    for i in range(counts[2]):
        w=walls[4*i:4*i+4];n=w[:3]
        assert all(math.isfinite(v) for v in w) and abs(sum(v*v for v in n)-1)<=1e-5
        assert n==(0,-1,0) and lattice(w[3])
    assert rho*h*h*h/8>=1e-9
    for m in ('before','scratch','after'):
        assert {k:len(bytes.fromhex(v)) for k,v in f[m].items()}==bank_sizes
    trace=bytes.fromhex(f['trace_hex'])
    assert len(trace)==steps*8*192 and trace==bytes([0xa5])*len(trace)
    assert f['before']==f['after']
    print(f['label'],'all recoverable non-length INVALID:NO_NODE:0 guards pass',
          'fixture bytes',len(bytes.fromhex(f['fixture_hex'])),
          'trace bytes',len(trace),'bound lattice',walls[3]/q,'physical mass',rho*h*h*h/8,
          'completed',complete,'committed banks unchanged')
print('No runtime shader array lengths were captured. Actual run does not distinguish the specific offending length(s).')

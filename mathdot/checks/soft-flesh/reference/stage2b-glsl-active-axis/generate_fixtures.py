"""Generate exact binary32 SSBO inputs and independent CPU-double expected outputs.
Does NOT execute or emulate the shader; negative codes are future dispatch expectations."""
import argparse
import copy
import dataclasses
import json
from pathlib import Path
import struct
import sys
import numpy as np

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--oracle',type=Path,default=Path(__file__).resolve().parent.parent/'stage2b-component-oracle')
args=parser.parse_args()
sys.path.insert(0,str(args.oracle.resolve()))
from component_oracle import Recipe,Step,zero,advance,BASE

def f(v):
    return float(np.float32(v))

def make(h=1/32,alpha=.5,dt=.002,lag=.003,drag=2.):
    r=Recipe(h=f(h),rho=f(1000),mount=f(35000),ks=f(35000),alpha=f(alpha),lo=(-.125,-.125,-.125),hi=(.125,.125,0),travel=f(.05))
    physical=f(f(f(f(r.rho*r.h)*r.h)*r.h)/8)
    inv=f(1/physical)
    raw=f(f(f(f(r.mount*r.h)*r.h)*.25)*inv)
    total=np.array([f(raw+(100+20*i)+.37) if i in BASE else f(100+30*i+.37) for i in range(8)],dtype=float)
    step=Step(f(dt),f(lag),f(drag),np.zeros((8,3)),np.zeros((8,3)),total,np.array([1+i%5 for i in range(8)]))
    return r,step,zero(),inv,raw

def encode(r,s,old,inv,raw,generation,mutate=None):
    vecs=[(s.dt,s.lag,s.drag,r.h),(r.rho,r.mount,r.ks,r.alpha),(*r.lo,r.travel),(*r.hi,0)]
    counts=[8,1,len(s.planes),0];owners=[100,200,generation,0]
    walls=[(*n,b) for n,b in s.planes]+[(0,0,0,0)]*(3-len(s.planes))
    nodes=[]
    for i in range(8):
        packed=f(np.floor(min(s.total_hold[i],500000.))+min(s.reach_index[i],31)/32)
        nodes.append([(*old.x[i],0),(*old.v[i],0),(*s.force[i],0),(*s.pull[i],inv),(raw if i in BASE else 0.,s.total_hold[i],packed,s.reach_index[i])])
    if mutate:
        mutate(counts,owners,nodes)
    payload=b''.join(struct.pack('<4f',*v) for v in vecs)
    payload+=struct.pack('<4I',*counts)+struct.pack('<4I',*owners)
    payload+=b''.join(struct.pack('<4f',*v) for v in walls)
    records=b''.join(struct.pack('<4f',*v) for node in nodes for v in node)
    out=b''.join(struct.pack('<4f',-float(i+1),-float(j+1),1234.,-999.) for i in range(8) for j in range(3))
    assert len(payload)==144 and len(records)==640 and len(out)==384
    return payload.hex(),records.hex(),out.hex()

def fixture(label,item,expected,mutate=None):
    r,s,old,inv,raw=item
    generation=len(fixtures)+1
    params,nodes,sentinel=encode(r,s,old,inv,raw,generation,mutate)
    obj=dict(label=label,params_hex=params,inputs_hex=nodes,initial_output_hex=sentinel,initial_status_hex=(b'\xff'*16).hex(),generation=generation,expected_status=expected,shader_dispatched=False)
    out=zero()
    status,info=advance(r,s,old,out)
    obj['cpu_oracle_status']=status
    if expected==0:
        assert status=='ok',(label,status)
        obj['cpu_active_count']=info['active'];obj['cpu_velocity_active_count']=info['velocity_active']
        obj['cpu_expected']=[dict(x=out.x[i].tolist(),v=out.v[i].tolist(),reaction_z=float(out.reaction[list(BASE).index(i)]) if i in BASE else 0.) for i in range(8)]
    else:
        obj['expect_output_byte_identical']=True
        if status=='ok':
            obj['cpu_active_count']=info['active'];obj['cpu_velocity_active_count']=info['velocity_active']
    fixtures.append(obj)

fixtures=[]
rng=np.random.default_rng(1004)
for h in (1/64,1/32,1/16):
    for alpha in (.1,.5,1.):
        for dt in (1/1200,1/800,1/480):
            item=make(h,alpha,dt,lag=float(rng.uniform(.0002,.003)),drag=float(rng.uniform(.1,4)))
            r,s,old,_,_=item
            old.x[:]=np.asarray(rng.uniform(-.002,.002,(8,3)),dtype=np.float32).astype(float)
            old.v[:]=np.asarray(rng.uniform(-.05,.05,(8,3)),dtype=np.float32).astype(float)
            old.x[list(BASE),2]=0;old.v[list(BASE),2]=0
            s.force[:]=np.asarray(rng.uniform(-.01,.01,(8,3)),dtype=np.float32).astype(float)
            s.pull[:]=np.asarray(rng.uniform(-3,3,(8,3)),dtype=np.float32).astype(float)
            fixture(f'inactive h={h} alpha={alpha} dt={dt}',item,0)
item=make()
r,s,old,inv,raw=item
s.planes=(((1.,0.,0.),f(-.1)),)
s.force[list(BASE),2]=[10,-10,100,-100]
fixture('inactive plane and bilateral normal load',item,0)

# Negative requests deliberately encoded for the declared GLSL gate; CPU oracle
# may solve actual active cases but shader must leave the output sentinel untouched.
fixture('zero glide',make(alpha=0),1)
fixture('same owner',make(),2,lambda c,o,n:o.__setitem__(1,o[0]))
item=make();item[2].x[0,2]=f(.001);fixture('normal displacement',item,4)
fixture('wrong mass',make(),2,lambda c,o,n:n[7].__setitem__(3,(*n[7][3][:3],f(n[7][3][3]*2))))
fixture('missing structure',make(),3,lambda c,o,n:n[2].__setitem__(4,(0.,*n[2][4][1:])))
item=make();item[1].total_hold[0]=500000.;fixture('saturated structure',item,3)
fixture('packed mismatch',make(),3,lambda c,o,n:n[2].__setitem__(4,(*n[2][4][:2],0.,n[2][4][3])))
item=make();item[1].planes=(((1.,0.,0.),0.),);fixture('initial wall boundary',item,0)
item=make();r,s,old,_,_=item;s.planes=(((-1.,0.,0.),-(r.h+1/1024)),);s.force[6,0]=4.;fixture('active side wall',item,0)
item=make();r,s,old,inv,raw=item;r=dataclasses.replace(r,hi=(r.h+1/1024,.125,0.));s.force[6,0]=4.;fixture('active holder edge',(r,s,old,inv,raw),0)
item=make();item[1].force[7,2]=-100.;fixture('active upper top',item,0)
item=make();r,s,old,inv,raw=item;r=dataclasses.replace(r,travel=f(1/65536));s.force[6,0]=4.;fixture('travel exceeded',(r,s,old,inv,raw),6)
item=make();item[1].planes=(((0.,0.,1.),1/1024),);fixture('contradictory normal wall',item,5)
fixture('invalid alpha',make(alpha=2),2)
fixture('invalid point count',make(),2,lambda c,o,n:c.__setitem__(0,7))
item=make();r,s,old,_,_=item;delta=1/1024
wall=((-1.,0.,0.),-(r.h+delta))
s.planes=(wall,((0.,-1.,0.),-(r.h+delta)));s.force[6,:2]=4.;fixture('two active side planes',item,0)
item=make();r,s,old,_,_=item;s.planes=(wall,);s.force[6,0]=4.;old.x[6,0]=delta;fixture('already active wall',item,0)
item=make();r,s,old,_,_=item;s.planes=(((-1.,-2**-20,0.),-(r.h+delta)),);s.force[6,0]=4.;fixture('active oblique refused',item,6)
item=make();r,s,old,_,_=item;s.planes=(((-1.,0.,0.),f(-(r.h+.0009))),);s.force[6,0]=4.;fixture('nonlattice axis bound refused',item,2)
item=make(h=.013290398754179478);r,s,old,_,_=item;s.planes=(((-1.,0.,0.),f(-.05968129262328148)),);fixture('nonbinary endpoint adversary refused',item,2)
item=make();r,s,old,_,_=item;s.planes=(wall,((0.,-1.,0.),-(r.h+delta)))
s.force[2,1]=4.;s.force[4,0]=4.;s.force[6,:2]=4.;s.force[3,1]=4.;s.force[5,0]=4.;s.force[7,:2]=4.
s.force[[1,3,5,7],2]=-100.;fixture('active cardinality cap',item,8)
item=make();r,s,old,inv,raw=item;r=dataclasses.replace(r,hi=(r.h+delta,.125,0.))
s.planes=(((1.,0.,0.),r.h+2*delta),);fixture('holder edge contradiction',(r,s,old,inv,raw),5)
fixture('unsupported flags friction',make(),2,lambda c,o,n:c.__setitem__(3,1))
print(json.dumps(dict(format='little-endian 32-bit SSBO records',variant='active-axis A-metric algorithmic diagnostic',compiler_fixture_not_executed=True,accept_count=sum(x['expected_status']==0 for x in fixtures),refuse_count=sum(x['expected_status']!=0 for x in fixtures),future_absolute_tolerances=dict(position_m=2e-6,velocity_m_s=2e-4,reaction_Ns=5e-7),fixtures=fixtures),sort_keys=True,separators=(',',':')))

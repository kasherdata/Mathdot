import json,math,numpy as np,sys
rng=np.random.default_rng(918219)
# A case is ordered triangle corners. Group -1 flat; >=0 smooth. UV seam is intentional.
def mk(name,tri,groups=None):
    v=np.asarray(tri,dtype=np.float64).reshape(-1,3)
    if groups is None:groups=[0]*len(v)
    uv=[[(i%3)*.5,(i//3%5)*.25] for i in range(len(v))]
    if name=='seam':uv=[[0,0],[1,0],[0,1],[.9,.9],[.1,.2],[.3,.4],[0,0],[1,0],[0,1]]
    return name,v,groups,uv
O=[0,0,0];X=[1,0,0];Y=[0,1,0];Z=[0,0,1]
shapes=[]
shapes.append(mk('triangle',[O,X,Y]))
shapes.append(mk('flat',[O,X,Y,O,Z,X],[-1]*6))
shapes.append(mk('seam',[O,X,Y,O,Z,X,O,Y,Z],[0,0,0,0,0,0,1,1,1]))
shapes.append(mk('degenerate_mixed',[O,X,Y,O,[2,0,0],X,O,O,Z]))
shapes.append(mk('opposed',[O,X,Y,O,Y,X]))
ring=[[math.cos(a)*(.6+.1*i),math.sin(a)*(.6+.1*i),.15*math.sin(2*a)+i*.04] for i,a in enumerate(np.linspace(0,2*np.pi,7,endpoint=False))]
shapes.append(mk('irregular_fan',[q for i in range(len(ring)) for q in (O,ring[i],ring[(i+1)%len(ring)])]))
north=[0,0,1]
ring2=[[math.sin(t)*math.cos(a),math.sin(t)*math.sin(a),math.cos(t)] for a,t in zip(np.linspace(0,2*np.pi,7,endpoint=False),np.linspace(.25,1.2,7))]
shapes.append(mk('sphere_fan',[q for i in range(len(ring2)) for q in (north,ring2[i],ring2[(i+1)%len(ring2)])]))
shapes.append(mk('near_collinear',[O,[1,1,1],[1+2**-23,1+2**-23,1-2**-23],O,Y,Z]))
shapes.append(mk('offset_triangle',[O,X,Y,O,Z,X]))
cases=[]
def emit(n,v,g,uv,sc,mode,offset=None):
    p=(v*sc+(0 if offset is None else np.asarray(offset))).astype(np.float32)
    assert np.isfinite(p).all()
    cases.append(dict(id=n+'_'+str(len(cases)),shape=n,scale=sc,offset=offset,indexed=bool(mode&1),flip=bool(mode&2),positions=p.astype(np.float64).tolist(),groups=g,uv=uv))
for name,v,g,uv in shapes:
    if name=='offset_triangle':continue
    for e in [-100,-80,-65,-60,-50,-40,-32,-24,-16,-8,0,8,16,24,32,40,50,60,65,80,100]:
        for mode in [0,1,2,3]:
            emit(name,v,g,uv,2.**e,mode)
# Mixed scales at a shared vertex in otherwise ordinary bbox.
for e in [-100,-80,-65,-60,-50,-40,-32,-24,-16,-8,0,8,16,24,32,40,50,60,65,80,100]:
    for mode in [0,1,2,3]:
        s=2.**e;n,v,g,uv=mk('mixed_edge_scale',[O,X,Y,O,[0,0,s],[s,0,0]])
        emit(n,v,g,uv,1.,mode)
# Demonstrate information already collapsed by input cast. No claim reconstruction.
n,v,g,uv=next(x for x in shapes if x[0]=='offset_triangle')
for scale in [1,4,8,16,32,128]:
    for mode in [0,1,2,3]:emit(n,v,g,uv,scale,mode,[1e8,-1e8,1e8])
# Additional triangle fans with representable known inputs and angular/scale disparity.
for i in range(140):
    e=int(rng.integers(-95,96));sc=2.**e;ring=[]
    k=int(rng.integers(3,12))
    for j,a in enumerate(np.linspace(0,2*np.pi,k,endpoint=False)):
        r=2.**rng.uniform(-12,12)
        ring.append([r*math.cos(a),r*math.sin(a),r*rng.uniform(-.4,.4)])
    n,v,g,uv=mk('random_fan',[q for j in range(k) for q in (O,ring[j],ring[(j+1)%k])])
    emit(n,v,g,uv,sc,i%4)
print(json.dumps(cases,separators=(',',':'),allow_nan=False))

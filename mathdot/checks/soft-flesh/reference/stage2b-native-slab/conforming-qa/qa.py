"""Neutral geometric/numerical witnesses. No native/runtime proof."""
from itertools import product
from math import floor
import json
def cert(lo,hi,vs,ts):
    if len(vs)!=8 or len(set(vs))!=8 or len(ts)!=12: return False
    if any(any(x!=lo[j] and x!=hi[j] for j,x in enumerate(v)) for v in vs):return False
    faces=[[] for _ in range(6)]
    for tr in ts:
        if len(set(tr))!=3 or min(tr)<0 or max(tr)>=8:return False
        a,b,c=(vs[i] for i in tr)
        axes=[j for j in range(3) if a[j]==b[j]==c[j]]
        if len(axes)!=1:return False
        j=axes[0];side=int(a[j]==hi[j]);sg=2*side-1
        u=[b[k]-a[k] for k in range(3)];v=[c[k]-a[k] for k in range(3)]
        n=u[(j+1)%3]*v[(j+2)%3]-u[(j+2)%3]*v[(j+1)%3]
        if n*sg<=0:return False
        faces[2*j+side].append(tr)
    for face in faces:
        if len(face)!=2:return False
        p,q=map(set,face);c=p&q
        if len(c)!=2 or len(p|q)!=4:return False
        a,b=(vs[i] for i in c)
        if sum(x!=y for x,y in zip(a,b))!=2:return False
    return True
lo=(0.,0.,0.);hi=(1/16,1/8,1/32)
vs=[tuple(hi[j] if i&(1<<(2-j)) else lo[j] for j in range(3)) for i in range(8)]
def orient(tr,j,sg):
    a,b,c=(vs[i] for i in tr)
    u=[b[k]-a[k] for k in range(3)];v=[c[k]-a[k] for k in range(3)]
    n=u[(j+1)%3]*v[(j+2)%3]-u[(j+2)%3]*v[(j+1)%3]
    return tr if n*sg>0 else (tr[0],tr[2],tr[1])
def mk(flags):
    ts=[]
    for j,side in product(range(3),range(2)):
        a,b,c,d=[i for i in range(8) if ((i>>(2-j))&1)==side]
        t=((a,b,c),(b,c,d)) if flags&(1<<(2*j+side)) else ((a,b,d),(a,d,c))
        ts.extend(orient(tr,j,2*side-1) for tr in t)
    return ts
positive=negative=0
for flags in range(64):
    ts=mk(flags);assert cert(lo,hi,vs,ts);positive+=1
    for j in range(12):
        t=list(ts);a,b,c=t[j];t[j]=(a,c,b);assert not cert(lo,hi,vs,t);negative+=1
        t=list(ts);t[j]=t[j^1];assert not cert(lo,hi,vs,t);negative+=1
        t=list(ts);a,b,c=t[j];t[j]=(a,a,c);assert not cert(lo,hi,vs,t);negative+=1
    for j in range(6):
        t=list(ts);t[2*j+1]=t[2*j];assert not cert(lo,hi,vs,t);negative+=1
# Q1 full 2x2x2 cuboid, x bit2 / y bit1 / z bit0
h=1/32;density=1000.;mass={};area={}
def quant(w,scale,target):
    q=[floor(scale*x) for x in w];r=target-sum(q)
    assert 0<=r<=len(w)
    order=sorted(range(len(w)),key=lambda i:(-(scale*w[i]-q[i]),i))
    for i in order[:r]:q[i]+=1
    return q
def affine(v):
    x,y,z=v
    return (.01+.1*x+.2*y-.1*z,.002-.1*x+.03*y+.05*z,.3*z)
checks=0;max_rest=max_aff=max_quant=face_norm=0.
for i,j,k in product(range(2),repeat=3):
    nodes=[]
    for n in range(8):
        p=(i+(n>>2&1),j+(n>>1&1),k+(n&1))
        nodes.append(tuple(h*x for x in p));mass[p]=mass.get(p,0.)+density*h**3/8
        if p[2]==0:area[p]=area.get(p,0.)+h*h/4
    for r,s,t in product(range(17),repeat=3):
        uvw=(r/16,s/16,t/16);p=tuple(nodes[0][d]+h*uvw[d] for d in range(3))
        w=[(uvw[0] if n&4 else 1-uvw[0])*(uvw[1] if n&2 else 1-uvw[1])*(uvw[2] if n&1 else 1-uvw[2]) for n in range(8)]
        q=quant(w,16383,16383);assert sum(q)==16383;checks+=1
        pp=[sum(w[n]*nodes[n][d] for n in range(8)) for d in range(3)]
        uv=[affine(v) for v in nodes];uu=affine(p)
        raw=[sum(w[n]*uv[n][d] for n in range(8)) for d in range(3)]
        packed=[sum(q[n]*uv[n][d]/16383 for n in range(8)) for d in range(3)]
        max_rest=max(max_rest,*[abs(x-y) for x,y in zip(p,pp)])
        max_aff=max(max_aff,*[abs(x-y) for x,y in zip(uu,raw)])
        max_quant=max(max_quant,*[abs(x-y) for x,y in zip(uu,packed)])
        if k==0 and t==0:
            assert all(q[n]==0 for n in range(1,8,2));face_norm=max(face_norm,abs(raw[2]),abs(packed[2]));checks+=1
assert sum(mass.values())==density*(2*h)**3
assert sum(area.values())==(2*h)**2
# Effective one-sided basis by affine ghost substitution, full regular interval N=4.
N=4
def basis(x,ghost):
    n=floor(x+0.5);f=x-n
    a=(.5*(.5-f)**2,.75-f*f,.5*(.5+f)**2);d=(f-.5,-2*f,f+.5);m={}
    def push(i,w,s):
        u,v=m.get(i,(0.,0.));m[i]=(u+w,v+s)
    for k in range(-1,2):
        i=n+k;w=a[k+1];s=d[k+1]
        if i<0:
            if ghost:push(0,2*w,2*s);push(1,-w,-s)
        elif i>N:
            if ghost:push(N,2*w,2*s);push(N-1,-w,-s)
        else:push(i,w,s)
    if not ghost:
        sw=sum(w for w,s in m.values());ss=sum(s for w,s in m.values())
        m={i:(w/sw,(s-ss*w/sw)/sw) for i,(w,s) in m.items()}
    return [(i,w,s) for i,(w,s) in m.items()]
samples=[i/16 for i in range(65)]
err_rest=err_der=err_partition=truncated=0.;min_weight=1.
for x in samples:
    a=basis(x,True);b=basis(x,False)
    err_rest=max(err_rest,abs(sum(i*w for i,w,d in a)-x))
    err_der=max(err_der,abs(sum(i*d for i,w,d in a)-1))
    err_partition=max(err_partition,abs(sum(w for i,w,d in a)-1),abs(sum(d for i,w,d in a)))
    min_weight=min(min_weight,*[w for i,w,d in a])
    truncated=max(truncated,h*abs(sum(i*w for i,w,d in b)-x))
face_count=0;packed_rest=packed_grad=packed_grad_sum=0.
for x,y in product(samples,repeat=2):
    nodes=[(i,j,w*v,du*v,w*dv) for i,w,du in basis(x,True) for j,v,dv in basis(y,True)]
    q=quant([n[2] for n in nodes],16383,16383);qx=quant([n[3] for n in nodes],511,0);qy=quant([n[4] for n in nodes],511,0)
    packed_rest=max(packed_rest,h*abs(sum(qq*n[0] for qq,n in zip(q,nodes))/16383-x),h*abs(sum(qq*n[1] for qq,n in zip(q,nodes))/16383-y))
    packed_grad=max(packed_grad,abs(sum(qq*n[0] for qq,n in zip(qx,nodes))/511-1))
    packed_grad_sum=max(packed_grad_sum,abs(sum(qx)),abs(sum(qy)));face_count+=1
print(json.dumps(dict(cuboid_positive=positive,cuboid_negative=negative,q1_checks=checks,mass=sum(mass.values()),support_area=sum(area.values()),min_mass=min(mass.values()),max_rest=max_rest,max_affine=max_aff,max_quant=max_quant,face_normal=face_norm,ghost_axis_samples=len(samples),ghost_face_samples=face_count,ghost_rest=err_rest,ghost_derivative=err_der,ghost_partition=err_partition,ghost_min_weight=min_weight,truncated_rest_bias=truncated,packed_face_rest_drift=packed_rest,packed_face_gradient_error=packed_grad,packed_gradient_sum=packed_grad_sum,conservative_face_moment_bound=9*h/16383),indent=2))

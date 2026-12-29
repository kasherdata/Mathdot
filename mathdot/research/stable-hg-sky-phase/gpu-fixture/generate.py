"""Frozen point and authored cap cases, no GPU."""
import numpy as np,json,sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from point import F,norm,exact,hybrid
from cap import cap_mass,PI
from lut import inverse
rng=np.random.default_rng(62541)
rows=[];layers=[]
def vectors(theta):
    s=norm(rng.normal(size=(len(theta),3)))
    b=rng.normal(size=s.shape);b=norm(b-s*np.sum(b*s,axis=1,keepdims=True))
    v=s*np.cos(theta)[:,None]+b*np.sin(theta)[:,None]
    return norm(s.astype(F)),norm(v.astype(F))
def point_add(s,v,g,valid,label):
    g=F(g);ss=np.array([s],F);vv=np.array([v],F)
    ref=float(exact(ss,vv,np.array([g],F))[0]) if valid else 0.
    rows.append(dict(s=list(map(float,s)),v=list(map(float,v)),g=float(g),alpha=0.,layer=0,mode=0,revision=0,valid=valid,ref=ref,label=label))
for g0 in [0.,.8,.99,.999,.9999,.999999,float(np.nextafter(F(1),F(0)))]:
    theta=np.concatenate([np.arccos(rng.uniform(-1,1,24)),np.exp(rng.uniform(np.log(1e-10),np.log(.1),32)),np.zeros(8)])
    s,v=vectors(theta)
    for i in range(len(theta)):
        sign=-1 if i%2 else 1;point_add(s[i]*sign,v[i],sign*g0,True,'point_'+str(g0))
for g in [-1.,1.]:
    for theta in [0.,.01,PI]:
        s,v=vectors(np.array([theta]));point_add(s[0],v[0],g,False,'delta_endpoint')
point_add(np.array([0,0,0],F),np.array([1,0,0],F),.8,False,'invalid_zero')
point_add(np.array([1.2,0,0],F),np.array([1,0,0],F),.9999,False,'invalid_nonunit')
for li,(a0,alpha0) in enumerate([(.8,.00465),(.99,.00465),(.9999,.00465),(.999999,.00465),(float(np.nextafter(F(1),F(0))),.00465),(.9999,.0001),(.9999,.1)]):
    a=F(a0);alpha=F(alpha0);d=F(1)-a
    ds=np.clip(inverse(np.linspace(0,1,512),float(alpha),float(d),'edge_log'),0,PI);ds[0]=0;ds[-1]=PI
    vals=np.log([cap_mass(float(a),float(t),float(alpha),32) for t in ds]);lo=F(vals.min());span=F(vals.max()-lo)
    tex=np.clip(np.round((vals-lo)/span*65535),0,65535).astype('<u2')
    edge_lo=F(np.arcsinh(-float(alpha)/float(d)));edge_hi=F(np.arcsinh((PI-float(alpha))/float(d)))
    layers.append(dict(a=float(a),alpha=float(alpha),lo=float(lo),span=float(span),edge_lo=float(edge_lo),edge_hi=float(edge_hi),revision=li+1,hex=tex.tobytes().hex()))
    delta=np.concatenate([rng.uniform(0,PI,24),rng.uniform(0,float(alpha)*2,24),np.clip(float(alpha)+float(d)*np.sign(rng.uniform(-1,1,24))*np.exp(rng.uniform(-6,6,24)),0,PI),np.exp(rng.uniform(np.log(1e-9),np.log(PI),24))])
    s,v=vectors(delta);actual=np.arctan2(np.linalg.norm(np.cross(s.astype(float),v.astype(float)),axis=1),np.sum(s.astype(float)*v.astype(float),axis=1))
    for i,t in enumerate(actual):
        sign=-1 if i%2 else 1
        rows.append(dict(s=list(map(float,s[i]*sign)),v=list(map(float,v[i])),g=float(a*sign),alpha=float(alpha),layer=li,mode=1,revision=li+1,valid=True,ref=float(cap_mass(float(a),float(t),float(alpha),128)),label='cap_'+str(li)))
    base=rows[-1].copy()
    for key,val in [('alpha',float(F(alpha*1.02))),('g',float(F(a*.99))),('revision',li+2)]:
        q=base.copy();q[key]=val;q['valid']=False;q['ref']=0.;q['label']='stale_'+key;rows.append(q)
Path('fixture.json').write_text(json.dumps(dict(rows=rows,layers=layers),separators=(',',':'),allow_nan=False))
print('rows',len(rows),'point valid',sum(q['valid'] and q['mode']==0 for q in rows),'cap valid',sum(q['valid'] and q['mode']==1 for q in rows),'refused',sum(not q['valid'] for q in rows))

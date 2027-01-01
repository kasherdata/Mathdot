"""Represented direction-to-edge LUT coordinate and actual-shaped UNORM16 precision."""
import numpy as np,math,json
from pathlib import Path
from cap import cap_mass,PI
from point import F,comp_product_diff,norm,dot
from lut import inverse
rng=np.random.default_rng(957831)
def f32_map(delta,alpha,d):
    lo=F(np.arcsinh(-float(alpha)/float(d)));hi=F(np.arcsinh((PI-float(alpha))/float(d)))
    x=(delta-alpha)/d
    ax=np.abs(x);q=np.sign(x)*np.log(ax+np.sqrt(F(1)+ax*ax))
    return np.clip((q-lo)/(hi-lo),F(0),F(1))
def angles(s,v):
    x=comp_product_diff(s[:,1],v[:,2],s[:,2],v[:,1]);y=comp_product_diff(s[:,2],v[:,0],s[:,0],v[:,2]);z=comp_product_diff(s[:,0],v[:,1],s[:,1],v[:,0])
    c=np.sqrt(x*x+y*y+z*z);return np.arctan2(c,dot(s,v)).astype(F)
def exact_ang(s,v):
    s=s.astype(float);v=v.astype(float);c=np.linalg.norm(np.cross(s,v),axis=1);return np.arctan2(c,np.sum(s*v,axis=1))
def sample(vals,coord,bits):
    x=coord*F(len(vals)-1);i=np.minimum(np.floor(x).astype(int),len(vals)-2);f=x-i
    if bits: f=np.round(f*((1<<bits)-1))/((1<<bits)-1)
    return (vals[i]*(1-f)+vals[i+1]*f).astype(F)
result={}
for a0,alpha0 in [(.8,.00465),(.99,.00465),(.9999,.00465),(.999999,.00465),(float(np.nextafter(F(1),F(0))),.00465),(.9999,.0001),(.9999,.1)]:
    a=F(a0);alpha=F(alpha0);d=F(1)-a
    delta=np.concatenate([rng.uniform(0,PI,400),rng.uniform(0,float(alpha)*2,400),np.clip(float(alpha)+float(d)*np.sign(rng.uniform(-1,1,400))*np.exp(rng.uniform(-6,6,400)),0,PI),np.exp(rng.uniform(np.log(1e-9),np.log(PI),400))])
    s=norm(rng.normal(size=(len(delta),3)));b=rng.normal(size=s.shape);b=norm(b-s*np.sum(b*s,axis=1,keepdims=True))
    v=s*np.cos(delta)[:,None]+b*np.sin(delta)[:,None]
    s=norm(s.astype(F));v=norm(v.astype(F))
    actual=exact_ang(s,v);est=angles(s,v)
    ref=np.array([cap_mass(float(a),float(t),float(alpha),128) for t in actual])
    ds=np.clip(inverse(np.linspace(0,1,512),float(alpha),float(d),'edge_log'),0,PI);ds[0]=0;ds[-1]=PI
    vals=np.log([cap_mass(float(a),float(t),float(alpha),32) for t in ds]);lo=F(vals.min());span=F(vals.max()-lo)
    tex=np.clip(np.round((vals-lo)/span*65535),0,65535).astype(F)/F(65535)
    r={}
    for name,coord in [('exact_angle_f32_map',f32_map(actual.astype(F),alpha,d)),('represented_cross_angle',f32_map(est,alpha,d))]:
        for bits in [None,8,4]:
            rec=np.exp(lo+span*sample(tex,coord,bits)).astype(F)
            err=np.abs(rec-ref)/ref
            r[f'{name}_{bits}']={'rms':float(np.sqrt(np.mean(err*err))),'max':float(err.max()),'gt1pct':int(np.sum(err>.01))}
    result[f'{a0}_{alpha0}']=r
    print(a0,alpha0,'angle_abs_max',float(np.max(np.abs(est-actual))),r)
Path('lut-precision-results.json').write_text(json.dumps(result,indent=2))

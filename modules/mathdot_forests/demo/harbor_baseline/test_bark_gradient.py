#!/usr/bin/env python3
"""Standalone binary64/32 source arithmetic; not GPU shader validation."""
import numpy as np, json
rng=np.random.default_rng(1234)
def norm(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)
n=norm(rng.normal(size=(12000,3)));u=norm(np.cross(n,np.where((np.abs(n[:,2])<.9)[:,None],[0,0,1],[0,1,0])));v=np.cross(n,u)
# Rotated, signed projected tangents (no assumption of orthogonal screen axes).
theta=rng.uniform(-np.pi,np.pi,len(n));co=np.cos(theta)[:,None];si=np.sin(theta)[:,None]
a=u*co+v*si;b=-u*si+v*co
sx=10**rng.uniform(-4,-1,len(n));sy=10**rng.uniform(-4,-1,len(n))
dpdx=a*sx[:,None]
sign=rng.choice([-1,1],len(n));skew=rng.uniform(-.95,.95,len(n))
dpdy=(a*skew[:,None]+b*(sign*np.sqrt(1-skew**2))[:,None])*sy[:,None]
# Last 1000 cases are near-singular (should not apply relief).
dpdy[-1000:]=a[-1000:]*sy[-1000:,None]+b[-1000:]*sy[-1000:,None]*1e-7
g=(u*rng.uniform(-2,2,len(n))[:,None]+v*rng.uniform(-2,2,len(n))[:,None])
hx=np.einsum('ij,ij->i',g,dpdx);hy=np.einsum('ij,ij->i',g,dpdy)
def evaluate(dtype):
    nn=n.astype(dtype);dx=dpdx.astype(dtype);dy=dpdy.astype(dtype)
    r1=np.cross(dy,nn);r2=np.cross(nn,dx);det=np.einsum('ij,ij->i',dx,r1)
    scale=np.maximum(np.linalg.norm(dx,axis=1)*np.linalg.norm(dy,axis=1),1e-20)
    accept=(np.abs(det)>scale*.0001)&(np.abs(det)>1e-20)
    G=(r1[accept]*hx[accept,None].astype(dtype)+r2[accept]*hy[accept,None].astype(dtype))/det[accept,None]
    G-=nn[accept]*np.einsum('ij,ij->i',nn[accept],G)[:,None]
    E=g[accept];error=float(np.max(np.abs(G-E)))
    slope=np.linalg.norm(G,axis=1);G*=np.minimum(1,.85/np.maximum(slope,1e-8))[:,None]
    out=norm(nn[accept]-G)
    cos=np.einsum('ij,ij->i',out,nn[accept])
    assert np.isfinite(out).all() and np.all(cos>=1/np.sqrt(1+.85**2)-2e-6) and not accept[-1000:].any()
    return dict(accepted=int(accept.sum()),refused=int((~accept).sum()),max_gradient_component_error=error,min_cos_between_original_and_perturbed=float(cos.min()))
def weight(a):
    u=np.clip((a-.20)/(.80-.20),0,1)
    return 1-u*u*(3-2*u)
x=np.linspace(0,2,4097);w=weight(x)
assert w[0]==1 and w[-1]==0 and np.max(np.diff(w))<=0 and np.all(w[x>=.8]==0)
print(json.dumps(dict(scope="source-only tangent projection arithmetic, not a shader or quality render",f64=evaluate(np.float64),f32=evaluate(np.float32),footprint_monotonic=True,max_relief_slope=.85,footprint_accept_full_le=.2,footprint_zero_ge=.8),indent=2))

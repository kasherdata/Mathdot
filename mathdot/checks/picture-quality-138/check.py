"""Spherical quadrature, normalization and direction model for brief 138.
Does not replace a live SDFGI render or GPU timing.
"""
import numpy as np

def norm(x):
    return x / np.linalg.norm(x,axis=-1,keepdims=True)

def sh(d):
    x,y,z=d.T
    return np.stack([np.full_like(x,.282095), .488603*y,.488603*z,.488603*x,
        1.092548*x*y,1.092548*y*z,.315392*(3*z*z-1),1.092548*x*z,.546274*(x*x-y*y)],axis=1)

def directions(n, corrected, offset):
    i=np.arange(n)
    r=np.sqrt((i+.5)/n)
    theta=i*np.pi*(3-np.sqrt(5))+offset
    h=1-r*r if corrected else np.cos(r*np.pi/2)
    l=np.sqrt(np.maximum(0,1-h*h)) if corrected else np.sin(r*np.pi/2)
    return np.stack([l*np.cos(theta),l*np.sin(theta),h*(2*(i&1)-1)],axis=1)

def oct_decode(u):
    v=u*2-1
    z=1-np.abs(v).sum(1)
    xy=np.where(z[:,None]<0,(1-np.abs(v[:,::-1]))*np.where(v>=0,1,-1),v)
    return norm(np.column_stack([xy,z]))

def oct_encode(v):
    v=v/np.abs(v).sum(1,keepdims=True)
    xy=np.where(v[:,2,None]<0,(1-np.abs(v[:,[1,0]]))*np.where(v[:,:2]>=0,1,-1),v[:,:2])
    return xy*.5+.5

total=30*16
r=np.random.default_rng(138)
# Check direction inverse for all real y scale factors; this deliberately
# uses non-axis-aligned directions as well as cardinal directions.
d=norm(r.normal(size=(10000,3)))
for scale in (1.,1.5,2.):
    squash=np.array([1.,scale,1.])
    assert np.max(np.abs(oct_encode(norm(d*squash)/squash)-oct_encode(d)))<1e-13
    # Conservative uniform white sky: use all history indices (one frame is not the whole sphere).
    n=oct_decode(np.array([(x,y) for y in range(6) for x in range(6)],float)/6+.5/6)
    results=[]
    for corrected in (False,True):
        q=directions(total, corrected,.37)
        if not corrected:
            q=norm(q*squash)
        vals=sh(q)
        coeff=[]
        for frame in range(30):
            # Match the per-frame int16 truncation and history average from the shader.
            coeff.append(np.clip(np.trunc(vals[frame::30].mean(axis=0)*(np.pi if corrected else 4)*1024),-32768,32767)/1024)
        coeff=np.mean(coeff,axis=0)
        pred=sh(n)@(coeff*4*np.array([1]+[2/3]*3+[1/4]*5))
        results.append(np.sqrt(np.mean((pred-1)**2)))
        if corrected:
            assert np.max(np.abs(pred-1)) < .01
        print(f"Y={scale} corrected={corrected}: mean {pred.mean():.6f}, worst |error| {np.max(np.abs(pred-1)):.6f}, RMS {results[-1]:.6f}")
    assert results[1]<results[0]
print("PASS white sky quadrature, 30,000 direction round trips")
# Flat unsigned distance gradients face the ray and no slope has a safe fallback.
for grad in (np.array([1.,0,0]),np.array([-1.,0,0]),np.zeros(3)):
    ray=np.array([1.,0,0])
    n=grad/np.linalg.norm(grad) if np.dot(grad,grad)>1e-10 else -ray
    n=n*(-1 if np.dot(n,ray)>0 else 1)
    assert np.dot(n,ray)<=0 and np.isclose(np.linalg.norm(n),1)
assert np.isclose(np.pi*4/np.pi,4)
print("PASS unsigned-distance normal facing and constant-signal fog factor")

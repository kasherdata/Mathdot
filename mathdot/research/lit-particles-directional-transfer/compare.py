"""Fixed-view, homogeneous-albedo isotropic single scattering proxy only.
Not a renderer, fluid sim, GPU benchmark, or a production asset.
Run: python compare.py > result.json (NumPy and SciPy).
"""
import json
import numpy as np
from scipy.special import erfc
from scipy.optimize import nnls
from math import sqrt,pi
N=64
xy=(np.arange(N)+.5)/N*4-2
X,Y,Z=np.meshgrid(xy,xy,np.linspace(-2.8,2.8,96),indexing='xy')
P=np.stack([X,Y,Z],axis=-1)
dz=5.6/95
AX=np.concatenate([np.eye(3),-np.eye(3)])
angles=np.arange(72)*2*pi/72
ring=np.column_stack([np.cos(angles),np.sin(angles),np.zeros_like(angles)])
tilt=np.column_stack([np.cos(angles)*.70710678,np.sin(angles)*.70710678,np.full_like(angles,.70710678)])
TRAIN=np.concatenate([AX,ring[::6],tilt[::6],-tilt[::6]])
# Original procedural lumpy Gaussian clusters. Amplitudes are extinction per meter.
CLUSTERS=[
("thin",[(.0,-.55,.0,.36,1.0),(-.15,.02,.05,.39,.75),(.13,.58,-.12,.44,.48)]),
("thick",[(.0,-.55,.0,.36,4.0),(-.15,.02,.05,.39,3.0),(.13,.58,-.12,.44,1.92)]),
("asymmetric",[(.24,-.48,.22,.31,3.5),(-.27,.01,-.28,.42,2.9),(.48,.54,.38,.25,2.7),(-.24,.70,.07,.37,1.9)])]
def field(spec):
    delta=[]; rho=[]
    for x,y,z,s,a in spec:
        d=P-[x,y,z]; sq=(d*d).sum(-1)
        delta.append((d,s,a,sq))
        rho.append(a*np.exp(-sq/(2*s*s)))
    density=np.sum(rho,axis=0)
    return delta,density
def optical(parts,D,dist=None):
    tau=np.zeros(P.shape[:-1])
    for d,s,a,sq in parts:
        dot=(d*D).sum(-1)
        perp=np.maximum(0.,sq-dot*dot)
        val=erfc(dot/(sqrt(2)*s))
        if dist is not None: val-=erfc((dot+dist)/(sqrt(2)*s))
        tau+=a*s*sqrt(pi/2)*np.exp(-perp/(2*s*s))*val
    return np.maximum(tau,0)
def render(parts,view_weight,D,point=None):
    if point is None:
        tau=optical(parts,D)
        gain=1.
    else:
        delta=np.asarray(point)-P
        dist=np.linalg.norm(delta,axis=-1)
        D=delta/np.maximum(dist[...,None],1.e-12)
        tau=optical(parts,D,dist)
        # Normalise relative to light intensity at centre. Avoid singular finite lamp.
        gain=np.sum(np.asarray(point)**2)/np.maximum(dist**2,.12**2)
    return np.sum(view_weight*np.exp(-tau)*gain,axis=-1)*dz
def six_weights(D,power):
    v=np.concatenate([np.maximum(D,0),np.maximum(-D,0)],axis=-1)**power
    return v/v.sum(-1,keepdims=True)
def sh9(D):
    x,y,z=np.moveaxis(D,-1,0)
    return np.stack([np.ones_like(x),x,y,z,x*y,y*z,z*x,x*x-y*y,3*z*z-1],axis=-1)
def down(A,res):
    s=N//res
    return A.reshape((-1,res,s,res,s)).mean(axis=(2,4))
def code(A,res):
    # Single scatter composited over dim background; common fixed display curve,
    # output normalized by same 1.0 linear reference, no per-image tuning.
    return 255*np.sqrt(np.clip(down(A,res),0,1))
def compare(Y,R,res,pixmask):
    a=code(Y,res); b=code(R,res); mask=down(pixmask[None].astype(float),res)[0]>.15
    err=(a-b)[:,mask]
    return dict(rms=round(float(np.sqrt(np.mean(err**2))),4),p95=round(float(np.percentile(np.abs(err),95)),4),max=round(float(np.max(np.abs(err))),4))
out={}
for name,spec in CLUSTERS:
    parts,rho=field(spec)
    wt=rho*np.exp(-optical(parts,np.array([0.,0.,1.])))
    A=1-np.exp(-np.sum(rho,axis=-1)*dz)
    bg=.08*(1-A); ambient=.12*A
    trans=lambda DS:np.asarray([render(parts,wt,d) for d in DS])
    T=trans(TRAIN)
    # Six-axis maps: ordinary empirical directional squared weights.
    maps=T[:6]
    # Conventional fitted tangent-space diffuse material, given benefit of ALL
    # training directions. Estimate a normal per texel from first angular moment,
    # then least squares fit nonnegative ambient and normal-light scale.
    moment=np.einsum('di,dxy->ixy',TRAIN,T)
    normal=moment/np.maximum(np.linalg.norm(moment,axis=0),1e-8)
    lam=np.maximum(0,np.einsum('di,ixy->dxy',TRAIN,normal))
    bias=np.empty((N,N)); scale=np.empty((N,N))
    for i in range(N):
        for j in range(N):
            bias[i,j],scale[i,j]=nnls(np.column_stack([np.ones(len(TRAIN)),lam[:,i,j]]),T[:,i,j])[0]
    fit=np.linalg.lstsq(sh9(TRAIN),T.reshape(len(TRAIN),-1),rcond=None)[0].reshape(9,N,N)
    evaldirs=np.concatenate([ring,tilt,-tilt]) # 216 views (training directions subset)
    unique=np.ones(len(evaldirs),bool)
    for d in TRAIN:
        unique &= np.linalg.norm(evaldirs-d,axis=1)>1e-5
    D=evaldirs[unique]
    exact=trans(D)
    ordinary=bias+scale*np.maximum(0,np.einsum('di,ixy->dxy',D,normal))
    models={"static_mean":np.broadcast_to(T.mean(0),exact.shape),
       "ordinary_fitted_normal":ordinary,
       "six_linear_abs":np.einsum('di,ixy->dxy',six_weights(D,1),maps),
       "six_squared":np.einsum('di,ixy->dxy',six_weights(D,2),maps),
       "sh9_nonnegative":np.maximum(0,np.einsum('di,ixy->dxy',sh9(D),fit))}
    reference=exact+bg+ambient
    out[name]={"held_out_directions":len(D),"alpha_max":float(A.max()),
        "metrics":{str(res):{k:compare(v+bg+ambient,reference,res,A>.05) for k,v in models.items()} for res in (16,32,64)}}
    # Finite moving torch catches a limitation of direction-only distant bakes.
    # A real light 2 or 5m from origin; no external occluders or shadow maps.
    # Give six-way maps per-texel direction from surface centre plane and
    # inverse-square compensation at that plane; depth of each scatterer lost.
    pxy=P[:,:,48,:].copy(); pxy[...,2]=0
    for radius in (2.,5.):
        dirs=ring[::9]
        pointref=[]; sixpoint=[]
        for d in dirs:
            q=d*radius; pointref.append(render(parts,wt,d,q))
            Delta=q-pxy; r=np.linalg.norm(Delta,axis=-1)
            weights=six_weights(Delta/np.maximum(r[...,None],1e-12),2)
            sixpoint.append(np.einsum('xyi,ixy->xy',weights,maps)*radius**2/np.maximum(r*r,.12**2))
        out[name].setdefault("finite_torch",{})[str(radius)]={str(res):compare(np.asarray(sixpoint)+bg+ambient,np.asarray(pointref)+bg+ambient,res,A>.05) for res in (16,32,64)}
print(json.dumps({"scope":"CPU isotropic single scatter proxy, no multiple scattering or native GPU", "results":out},indent=2))

"""Ordinary-first Godot source-shaped direct fabric PBR and known public Charlie sheen.
CPU arithmetic, no native GPU or production shader.
"""
import numpy as np,math,json
from numpy.polynomial.legendre import leggauss
from scipy.optimize import least_squares

def unit(v):
    v=np.asarray(v,np.float64);return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-15)
def dots(N,V,L,T=None):
    N=unit(N);V=unit(V);L=unit(L);H=unit(V+L)
    nl=np.sum(N*L,axis=-1);nv=np.maximum(np.sum(N*V,axis=-1),1e-4)
    nh=np.clip(np.sum(N*H,axis=-1),0,1);lh=np.clip(np.sum(L*H,axis=-1),0,1)
    if T is None:
        # Known synthetic tangent fallback for source numerical checks only.
        q=np.where((np.abs(N[...,2])>.8)[...,None],np.array([1,0,0]),np.array([0,0,1]))
        T=unit(np.cross(q,N))
    else:
        T=unit(T-N*np.sum(T*N,axis=-1,keepdims=True))
    B=unit(np.cross(N,T))
    return dict(nl=nl,nv=nv,nh=nh,lh=lh,th=np.sum(T*H,axis=-1),bh=np.sum(B*H,axis=-1),
        tv=np.sum(T*V,axis=-1),bv=np.sum(B*V,axis=-1),tl=np.sum(T*L,axis=-1),bl=np.sum(B*L,axis=-1))
def godot_parts(g,albedo,roughness,specular,anisotropy=0.,rim=0.,rim_tint=.5,visibility=1.,light_rgb=(1,1,1),ambient=0.):
    # Actual pinned Godot Forward+ LIGHT_RIM_USED and default Burley+SchlickGGX
    # direct path, no clearcoat/metal/F82, ambient_light_disabled => energy compensation=1.
    # Ambient constant below is an explicitly modeled common term, not native IBL.
    r=float(roughness);a=r*r;nl=np.maximum(g["nl"],0);nv=g["nv"];nh=g["nh"];lh=g["lh"]
    Fd90m1=2*lh*lh*r-.5
    fd=(1+Fd90m1*(1-nv)**5)*(1+Fd90m1*(1-nl)**5)*nl/math.pi
    if abs(anisotropy)>1e-10:
        asp=math.sqrt(1-.9*float(anisotropy));ax=a/asp;ay=a*asp
        a2=ax*ay;v2=(ay*g["th"])**2+(ax*g["bh"])**2+(a2*nh)**2
        D=a2*(a2/np.maximum(v2,1e-20))**2/math.pi
        Va=nl*np.sqrt((ax*g["tv"])**2+(ay*g["bv"])**2+nv*nv)
        La=nv*np.sqrt((ax*g["tl"])**2+(ay*g["bl"])**2+nl*nl)
        vis=.5/np.maximum(Va+La,1e-20)
    else:
        D=a*a/(math.pi*np.maximum((1-nh*nh+(a*nh)**2)**2,1e-20))
        vis=.5/np.maximum((1-a)*2*nl*nv+a*(nl+nv),1e-20)
    f0=.16*float(specular)**2;f90=np.clip(49.5*f0,0,1)
    F=f0+(f90-f0)*(1-lh)**5
    s=nl*D*F*vis
    light=np.asarray(light_rgb,float);alb=np.asarray(albedo,float);vv=np.asarray(visibility,float)
    diffuse=fd[...,None]*alb*light*vv[...,None]
    spec=s[...,None]*light*vv[...,None]
    # Directional rim path has no incidence or shadow multiplier in source;
    # diffuse accumulator is multiplied by albedo afterwards.
    rimv=np.maximum(1e-4,1-nv)**max(0.,(1-r)*16)*float(rim)
    rimcol=rimv[...,None]*((1-rim_tint)+rim_tint*alb)*alb*light
    common=alb*np.asarray(ambient,float)
    return diffuse+spec, rimcol,common
def charlie_g1(mu,a):
    # Fitted signed visibility curve from Conty/Kulla 2017 public formula;
    # no artist-only nonreciprocal terminator adjustment.
    w=(1-a)**2
    A=21.5473+(25.3245-21.5473)*w
    B=3.82987+(3.32435-3.82987)*w
    C=.19823+(.16801-.19823)*w
    D=-1.97760+(-1.27393+1.97760)*w
    E=-4.32054+(-4.85967+4.32054)*w
    x=np.clip(mu,0,1)
    def l(q):return A/(1+B*q**C)+D*q+E
    return np.exp(np.where(x<.5,l(x),2*l(.5)-l(1-x)))
def charlie_nl(nl,nv,nh,sheen_roughness):
    # Khronos sheen perceptual roughness mapping r=sheenRoughness².
    a=max(float(sheen_roughness)**2,1e-5)
    nlv=np.maximum(nl,1e-8);nvv=np.maximum(nv,1e-8)
    D=(2+1/a)/(2*math.pi)*np.maximum(0,1-nh*nh)**(.5/a)
    G=1/(1+charlie_g1(nlv,a)+charlie_g1(nvv,a))
    # F is authored sheen RGB separately; cancel NdotL analytically for radiance.
    return np.where((nl>0)&(nv>0),D*G/(4*nvv),0.)
def reflectance_grid(roughness,mu,nu=64,phi_n=128):
    # Positive quadrature of directional hemispherical sheen reflectance.
    # N=(0,0,1), V in XZ plane, L over hemisphere with dL=dphi*dmu.
    x,w=leggauss(nu);lmu=(x+1)/2;w=w/2
    phi=(np.arange(phi_n)+.5)*2*math.pi/phi_n
    ix=np.sqrt(1-lmu*lmu)[:,None]*np.cos(phi)[None,:]
    iy=np.sqrt(1-lmu*lmu)[:,None]*np.sin(phi)[None,:]
    mu=np.asarray(mu,float);vx=np.sqrt(np.maximum(0,1-mu*mu))
    out=[]
    for v,z in zip(vx,mu):
        hz=lmu[:,None]+z
        nh=hz/np.maximum(np.sqrt((ix+v)**2+iy**2+hz**2),1e-20)
        value=charlie_nl(lmu[:,None],z,nh,roughness)
        out.append(np.sum(value*w[:,None])*(2*math.pi/phi_n))
    return np.array(out)
class SheenTable:
    def __init__(self):
        # Explicit positive measured-model lookup approximates public directional albedo
        # only; not novel compression and not actual native data.
        self.r=np.linspace(.18,1.,22);self.mu=np.linspace(.001,1.,128)
        self.values=np.array([reflectance_grid(r,self.mu) for r in self.r])
    def lookup(self,mu,r):
        r=np.clip(r,self.r[0],self.r[-1]);i=np.clip(np.searchsorted(self.r,r)-1,0,len(self.r)-2);f=(r-self.r[i])/(self.r[i+1]-self.r[i])
        return np.interp(mu,self.mu,(1-f)*self.values[i]+f*self.values[i+1])
def charlie_shade(g,albedo,roughness,specular,anisotropy,sheen_rgb,sheen_roughness,table,visibility=1.,light_rgb=(1,1,1),ambient=0.):
    base,_,common=godot_parts(g,albedo,roughness,specular,anisotropy,0,.5,visibility,light_rgb,ambient)
    c=np.asarray(sheen_rgb,float);maxc=np.max(c)
    # Public albedo scaling; use actual positive quadrature lookup, not fitted empirical color.
    E_l=table.lookup(np.maximum(g["nl"],.001),sheen_roughness);E_v=table.lookup(g["nv"],sheen_roughness)
    S=np.clip(1-maxc*np.maximum(E_l,E_v),0,1)
    term=charlie_nl(g["nl"],g["nv"],g["nh"],sheen_roughness)
    return base*S[...,None]+term[...,None]*c*np.asarray(light_rgb)*np.asarray(visibility)[...,None]+common*S[...,None]
def mathdot_piece_nl(g,fuzz):
    # Current merged MathdotShaders cloth_sheen source, mathdot_shaders.cpp.
    # One power, direct fuzzy lobe only, documented custom light() replaces native base.
    nl=np.clip(g["nl"],0,1);nv=np.clip(np.abs(g["nv"]),.001,1);nh=np.clip(g["nh"],0,1)
    q=1/np.clip(float(fuzz),.2,1.)
    D=(2+q)*np.maximum(1-nh*nh,1e-5)**(.5*q)/(2*math.pi)
    return D*nl/(4*np.maximum(nl+nv-nl*nv,1e-20))
def mathdot_piece_shade(g,albedo,sheen_rgb,fuzz,visibility=1.,light_rgb=(1,1,1),ambient=0.):
    # Documented example: Lambert diffuse plus additive sheen, not native PBR+sheen.
    nl=np.clip(g["nl"],0,1);albedo=np.asarray(albedo,float);c=np.asarray(sheen_rgb,float)
    vis=np.asarray(visibility,float)[...,None];light=np.asarray(light_rgb,float)
    return (albedo*nl[...,None]/math.pi+mathdot_piece_nl(g,fuzz)[...,None]*c)*light*vis+albedo*np.asarray(ambient,float)
def piece_reflectance(fuzz,mu,nu=128,phi_n=512):
    x,w=leggauss(nu);lmu=(x+1)/2;w=w/2;ph=(np.arange(phi_n)+.5)*2*math.pi/phi_n
    xx=np.sqrt(1-lmu*lmu)[:,None]*np.cos(ph)[None,:];yy=np.sqrt(1-lmu*lmu)[:,None]*np.sin(ph)[None,:]
    out=[]
    for v in np.asarray(mu,float):
        vx=np.sqrt(max(0,1-v*v));hz=lmu[:,None]+v;nh=hz/np.maximum(np.sqrt((xx+vx)**2+yy**2+hz**2),1e-20)
        q=mathdot_piece_nl({"nl":lmu[:,None],"nv":v,"nh":nh},fuzz)
        out.append(np.sum(q*w[:,None])*2*math.pi/phi_n)
    return np.asarray(out)

def tone(a):
    a=np.maximum(np.asarray(a,float),0);return a/(1+a)
def metrics(a,b,mask=None):
    d=np.mean((tone(a)-tone(b))**2,-1)
    if mask is not None:d=d[mask]
    d=d.ravel();n=max(1,int(np.ceil(d.size*.01)))
    return [float(np.sqrt(d.mean())),float(np.sqrt(np.partition(d,-n)[-n:].mean()))]
def numeric_controls(table):
    # Dense independent quadrature, no image fit or GPU.
    rng=np.random.default_rng(124);r=np.array([.20,.28,.42,.57,.73,.91,1.])
    mu=np.sort(rng.uniform(.02,1,40));worst=0;worstE=0
    for roughness in r:
        ref=reflectance_grid(roughness,mu,nu=96,phi_n=256)
        val=table.lookup(mu,roughness)
        worst=max(worst,float(np.max(np.abs(ref-val))));worstE=max(worstE,float(np.max(ref)))
    nv=rng.uniform(.002,1,10000);nl=rng.uniform(.002,1,10000);nh=rng.uniform(0,1,10000)
    a=charlie_nl(nl,nv,nh,.4)/nl;b=charlie_nl(nv,nl,nh,.4)/nv
    pmax=0.;pmu=np.r_[np.geomspace(.0001,.1,45),np.linspace(.1,1,45)]
    for fuzz in [.2,.3,.5,.7,1.]:pmax=max(pmax,float(piece_reflectance(fuzz,pmu).max()))
    return {"existing_piece_independent_white_sheen_max":pmax,"table_shape":list(table.values.shape),"table_max":float(table.values.max()),"independent_max_reflectance":worstE,
        "dense_quadrature_lookup_abs_error":worst,"reciprocity_max_relative":float(np.max(np.abs(a-b)/np.maximum(1,np.abs(a))))}
if __name__=="__main__":
    t=SheenTable();print(json.dumps(numeric_controls(t),indent=2))

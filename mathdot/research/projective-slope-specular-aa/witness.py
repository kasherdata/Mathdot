"""Direct source-shaped isotropic GGX geometric glint AA; actual analytic geometry.
All authored shapes, no image assets, no native execution.
"""
import numpy as np, math,json,sys,io,base64,hashlib
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates,minimum_filter,maximum_filter
W,H=256,192
Y,X=np.mgrid[:H,:W];X=X.astype(np.float64)+.5;Y=Y.astype(np.float64)+.5
V=np.array([0.,0.,1.])
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-20)
def light(t):
    return unit(np.array([.23+.060*np.sin(t*.55),.12+.115*np.cos(t*.43),1.]))
def rgb(a,b,c):return np.array([a,b,c])
def center(t):return np.array([128+.32*t,94+.19*t])
def shape(x,y,t):
    """Analytic orthographic front heightfields. Raw geometric normals (A p+b,1) exact on each convex ellipse."""
    cc=center(t);u=x-cc[0];v=y-cc[1];r=np.hypot(u,v);theta=np.arctan2(v,u)
    n=np.stack((.003*u,.003*v,np.ones_like(u)),-1)
    ax=np.broadcast_to(np.array([.003,0.,0.]),n.shape).copy();ay=np.broadcast_to(np.array([0.,.003,0.]),n.shape).copy()
    rough=np.full_like(u,.32);i=np.where(r<75,1,0);tag=np.zeros_like(i,bool)
    base=np.where((r<75)[...,None],rgb(.20,.085,.022)*(1+.23*np.sin(.43*r+3*np.sin(12*theta)))[...,None],rgb(.019,.025,.032))
    F0=np.where((i>0)[...,None],rgb(.78,.42,.14),rgb(.15,.16,.18))
    # Distinct disjoint rings of convex polished shallow paraboloids.
    for ring,N,rad,rx,ry in [(0,24,61.,5.4,4.1),(1,15,43.,4.9,3.7),(2,9,24.,4.8,3.9)]:
        phase=.11*ring; k=np.floor((theta-phase)*N/(2*np.pi)+.5).astype(int)
        a=k*2*np.pi/N+phase;ca=np.cos(a);sa=np.sin(a)
        dx=u-rad*ca;dy=v-rad*sa
        px=ca*dx+sa*dy;py=-sa*dx+ca*dy
        mask=(px/rx)**2+(py/ry)**2<1
        # True curvature matrix A (rotated anisotropic geometry, isotropic GGX material).
        c1=.075+.024*(.5+.5*np.sin(3*a));c2=.125+.036*(.5+.5*np.cos(5*a+ring))
        A=c1*ca*ca+c2*sa*sa;B=(c1-c2)*ca*sa;C=c1*sa*sa+c2*ca*ca
        nx=A*dx+B*dy+.035*np.cos(3*a);ny=B*dx+C*dy+.041*np.sin(5*a)
        raw=np.stack((nx,ny,np.ones_like(nx)),-1)
        n=np.where(mask[...,None],raw,n)
        ax=np.where(mask[...,None],np.stack((A,B,np.zeros_like(A)),-1),ax)
        ay=np.where(mask[...,None],np.stack((B,C,np.zeros_like(A)),-1),ay)
        # Roughness .065−.105: alpha .0042−.011; subpixel glints.
        rr=.065+.04*(.5+.5*np.sin(7*a+ring))
        rough=np.where(mask,rr,rough);i=np.where(mask,100*(ring+1)+np.mod(k,N),i);tag|=mask
        metal=rgb(.87,.49,.13) if ring!=1 else rgb(.73,.84,.93)
        F0=np.where(mask[...,None],metal,F0)
        base=np.where(mask[...,None],(rgb(.10,.045,.008) if ring!=1 else rgb(.044,.064,.080)),base)
    # Center broad red gemstone with no spec specialist.
    m=r<13
    n=np.where(m[...,None],np.stack((.022*u,.022*v,np.ones_like(u)),-1),n)
    ax=np.where(m[...,None],rgb(.022,0,0),ax);ay=np.where(m[...,None],rgb(0,.022,0),ay)
    i=np.where(m,2,i);tag&=~m;rough=np.where(m,.16,rough)
    F0=np.where(m[...,None],rgb(.74,.19,.20),F0);base=np.where(m[...,None],rgb(.20,.013,.035),base)
    return n,ax,ay,rough,F0,base,i,tag
def brdf(n,alpha,F0,L,V=V):
    N=unit(n);Hh=unit(L+V)
    nl=np.clip(np.sum(N*L,axis=-1),0,1);nv=np.clip(np.sum(N*V,axis=-1),0,1)
    nh=np.clip(np.sum(N*Hh,axis=-1),0,1);lh=np.clip(np.sum(L*Hh,axis=-1),0,1)
    d=alpha**2/(np.pi*np.maximum((1-nh*nh+(nh*alpha)**2)**2,1e-30))
    vis=.5/np.maximum((1-alpha)*2*nl*nv+alpha*(nl+nv),1e-30)
    F=F0+(1-F0)*(1-lh)[...,None]**5
    return (.045*nl*d*vis)[...,None]*F
def render(x,y,t,limiter=False):
    n,ax,ay,r,f,b,i,tag=shape(x,y,t);a=r*r
    if limiter:
        # Source-style same-primitive 2x2 differential: helper normal extrapolation,
        # squared derivative sum and native defaults amount=.25, limit=.18.
        sx=np.where((np.floor(x).astype(int)%2)==0,1.,-1.)
        sy=np.where((np.floor(y).astype(int)%2)==0,1.,-1.)
        N=unit(n);dx=unit(n+sx[...,None]*ax)-N;dy=unit(n+sy[...,None]*ay)-N
        a=np.minimum(1,a+np.minimum(.5*(np.sum(dx*dx,-1)+np.sum(dy*dy,-1)),.18))
    col=b+brdf(n,a,f,light(t))
    return col,i
def ss(t,n,mask=None,limiter=False):
    x=X if mask is None else X[mask];y=Y if mask is None else Y[mask]
    a=np.zeros(x.shape+(3,))
    offsets=(np.arange(n)+.5)/n-.5
    # Vector batches reduce Python dispatch, preserving actual per-ray geometry.
    if mask is not None:
        pairs=np.array([(dx,dy) for dy in offsets for dx in offsets])
        for j in range(0,len(pairs),64):
            z=pairs[j:j+64]
            c,_=render(x[None,:]+z[:,0,None],y[None,:]+z[:,1,None],t,limiter)
            a+=c.sum(axis=0)
    else:
        for dy in offsets:
            for dx in offsets:
                c,_=render(x+dx,y+dy,t,limiter);a+=c
    return a/(n*n)
def mass(poly,alpha):
    """Normalized isotropic GGX slope mass of CCW 4-edge polygon, divergence theorem.
    Stable angle difference atan2, signed contributions; F64 ideal only.
    """
    ans=np.zeros(poly.shape[:-2]);abs_terms=np.zeros_like(ans)
    for k in range(4):
        a=poly[...,k,:];b=poly[...,(k+1)%4,:]
        e=b-a;ell=np.linalg.norm(e,axis=-1);q=e/np.maximum(ell[...,None],1e-30)
        no=np.stack((q[...,1],-q[...,0]),-1)
        h=np.sum(a*no,-1);t0=np.sum(a*q,-1);t1=t0+ell
        d=np.sqrt(alpha*alpha+h*h)
        term=h/(2*np.pi*d)*np.arctan2(ell*d,d*d+t0*t1)
        ans+=term;abs_terms+=abs(term)
    return ans,abs_terms
def candidate(t,fallback):
    """Exact projective slope-domain and bounded BRDF slow-factor on known affine raw normal.
    Directional L and orthographic V => H exactly fixed over pixel.
    """
    n,ax,ay,r,F0,b,i,tag=shape(X,Y,t)
    L=light(t);hh=unit(L+V);T=unit(np.cross(np.array([0.,1.,0.]),hh));B=np.cross(hh,T)
    corners=[];valid=tag.copy()
    for dx,dy in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]:
        cc,_,_,_,_,_,id2,_=shape(X+dx,Y+dy,t);valid&=(i==id2);corners.append(n+ax*dx+ay*dy)
    raw=np.stack(corners,-2);den=np.sum(raw*hh,-1)
    valid&=(den.min(-1)>.7)
    det=np.sum(n*np.cross(ax,ay),-1)
    valid&=(det>1e-7)
    poly=np.stack((np.sum(raw*T,-1)/den,np.sum(raw*B,-1)/den),-1)
    alpha=r*r
    m,abs_terms=mass(poly,alpha)
    # Exact weight D/P * Jacobian reciprocal = |n|^4 / d  (apart from det).
    # Bounds: denom d affine corners; normal norm lower>=1 (z=1), upper corners.
    nnhi=np.linalg.norm(raw,axis=-1).max(-1)
    dmin=den.min(-1);dmax=den.max(-1)
    lraw=np.sum(raw*L,-1);vraw=np.sum(raw*V,-1)
    llo=np.maximum(lraw.min(-1)/nnhi,0);lhi=np.minimum(lraw.max(-1),1)
    vlo=np.maximum(vraw.min(-1)/nnhi,0);vhi=np.minimum(vraw.max(-1),1)
    vlo=np.maximum(vlo,1e-12);llo=np.maximum(llo,1e-12)
    Glo=.5/((1-alpha)*2*lhi*vhi+alpha*(lhi+vhi))
    Ghi=.5/((1-alpha)*2*llo*vlo+alpha*(llo+vlo))
    wlo=llo*Glo/np.maximum(dmax,1e-20)
    whi=nnhi**4*lhi*Ghi/np.maximum(dmin,1e-20)
    # Representative actual point: exact aligned half-vector solution if inside,
    # otherwise center. For near alignment this avoids freezing factor at arbitrary point.
    # n_z=1; solve A delta = hh.xy/hh.z - n.xy.
    target=hh[:2]/hh[2]-n[...,:2]
    dx=(ay[...,1]*target[...,0]-ay[...,0]*target[...,1])/np.maximum(det,1e-20)
    dy=(-ax[...,1]*target[...,0]+ax[...,0]*target[...,1])/np.maximum(det,1e-20)
    inside=(np.abs(dx)<=.5)&(np.abs(dy)<=.5)
    rep=n+np.where(inside,dx,0)[...,None]*ax+np.where(inside,dy,0)[...,None]*ay
    rn=unit(rep);rl=np.sum(rn*L,-1);rv=np.sum(rn*V,-1)
    G=.5/np.maximum((1-alpha)*2*rl*rv+alpha*(rl+rv),1e-30)
    wrep=np.linalg.norm(rep,axis=-1)**4/np.maximum(np.sum(rep*hh,-1),1e-20)*G*rl
    F=F0+(1-F0)*(1-np.dot(L,hh))**5
    est=(.045*m/np.maximum(det,1e-30)*wrep)[...,None]*F
    bound=(.045*m/np.maximum(det,1e-30)*np.maximum(abs(wrep-wlo),abs(whi-wrep)))[...,None]*F
    # Refuse cancellation and overly broad/grazing weight interval; bound is analytic
    # for exact input and arithmetic, not a GPU precision proof.
    rel=(whi-wlo)/np.maximum(wrep,1e-30)
    valid&=(m>=0)&(m<=1+1e-10)&(m>1e-8*abs_terms)&(llo>.55)&(vlo>.55)&(rel<.30)&np.all(np.isfinite(est),-1)
    out=fallback.copy();out[valid]=b[valid]+est[valid]
    return out,valid,bound,inside,rel
def reference(t,base):
    # Independent actual geometric samples: full 8x8 then high samples in a
    # conservative *authored actual highlight* ROI; compare 64→128 convergence.
    n,ax,ay,r,_,_,i,tag=shape(X,Y,t)
    hh=unit(light(t)+V);det=np.sum(n*np.cross(ax,ay),-1)
    target=hh[:2]/hh[2]-n[...,:2]
    dx=(ay[...,1]*target[...,0]-ay[...,0]*target[...,1])/np.maximum(det,1e-20)
    dy=(-ax[...,1]*target[...,0]+ax[...,0]*target[...,1])/np.maximum(det,1e-20)
    risk=tag&(abs(dx)<3.5)&(abs(dy)<3.5)
    # Include all borders of selected ROI using dilation and same actual sample geometry.
    risk=maximum_filter(risk,size=3)
    ref=base.copy();ref[risk]=ss(t,64,risk);hi=ss(t,128,risk)
    delta=err(ref[risk],hi);ref[risk]=hi
    return ref,risk,delta
def tone(v):return np.maximum(v,0)/(1+np.maximum(v,0))
def err(a,b):
    d=np.mean((tone(a)-tone(b))**2,-1).ravel();m=max(1,int(np.ceil(d.size*.01)))
    return [float(np.sqrt(d.mean())),float(np.sqrt(np.partition(d,-m)[-m:].mean()))]
def srgb(v):
    c=tone(v);return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def image(v):return Image.fromarray(np.rint(np.clip(srgb(v),0,1)*255).astype(np.uint8))
def jpg(img,name):
    f=io.BytesIO();img.save(f,format="JPEG",quality=94,subsampling=0);a=f.getvalue()
    print(json.dumps({"image":name,"base64":base64.b64encode(a).decode(),"bytes":len(a),"sha256":hashlib.sha256(a).hexdigest(),"size":img.size}),flush=True)
def frame(t,history=None):
    single,_=render(X,Y,t);lim,_=render(X,Y,t,True)
    four=ss(t,2);sixteen=ss(t,4);s64=ss(t,8)
    ref,ris,convergence=reference(t,s64)
    est,accepted,bound,inside,rel=candidate(t,sixteen)
    # Cheap source-shaped temporal comparator: exact geometry translation before
    # neighborhood clamp; specular response itself shifts with light, not simply geometry.
    # This is not native Catmull/velocity/luma shader reimplementation.
    if history is None:hist=lim.copy()
    else:
        shift=center(t)-center(t-1);yx=[Y-.5-shift[1],X-.5-shift[0]]
        old=np.stack([map_coordinates(history[...,j],yx,order=1,mode="nearest") for j in range(3)],-1)
        low=minimum_filter(lim,size=(3,3,1));high=maximum_filter(lim,size=(3,3,1))
        old=np.clip(old,low,high)
        reactive=np.clip(np.max(abs(tone(old)-tone(lim)),-1)*3,1/16,1)
        hist=old*(1-reactive[...,None])+lim*reactive[...,None]
    out={"single":single,"native_limiter":lim,"limiter_reactive_history":hist,"ss4":four,"ss16":sixteen,"ss64":s64,"projective":est,"reference":ref}
    # Compare on authored eligible pixels and highlight ROI, plus global screen.
    row={"frame":t,"accepted":int(accepted.sum()),"active_highlight":int(ris.sum()),"accepted_in_highlight":int((accepted&ris).sum()),"reference_64_to128":convergence,
         "metrics":{k:err(v,ref) for k,v in out.items()},"eligible":{k:err(v[accepted],ref[accepted]) for k,v in out.items()},"highlight":{k:err(v[ris],ref[ris]) for k,v in out.items()},
         "peak_actual_vs_candidate":float(np.max(est[accepted])), "ref_peak_eligible":float(np.max(ref[accepted])),
         "bound_violations_observed_vs_finite_ref":int(np.sum(abs(est-ref)[accepted&ris]>bound[accepted&ris]+.004))}
    sh=Image.new("RGB",(W*3,(H+22)*2),(18,18,18));d=ImageDraw.Draw(sh)
    for j,k in enumerate(["single","native_limiter","ss16","ss64","projective","reference"]):
        x=j%3*W;y=j//3*(H+22);d.text((x+5,y+4),k,fill="white");sh.paste(image(out[k]),(x,y+22))
    jpg(sh,f"frame-{t:02d}.jpg")
    return row,out,hist
if __name__=="__main__":
    old=None;hist=None
    for t in map(int,sys.argv[1:] or ["0","1","2"]):
        row,out,hist=frame(t,hist)
        if old is not None:row["temporal"]={k:float(np.sqrt(np.mean(((tone(out[k])-tone(out["reference"]))-(tone(old[k])-tone(old["reference"])))**2))) for k in out}
        print(json.dumps(row),flush=True);old=out

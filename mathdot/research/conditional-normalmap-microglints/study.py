"""Authored actual bilinear normal field, discrete positive cone clustering.
No native GPU or shader execution. CPU dense subcell rays + exact weighted box of sampled field.
"""
import numpy as np, json,sys,io,base64,hashlib
from scipy.ndimage import gaussian_filter
from numpy.polynomial.hermite import hermgauss
from scipy.stats import qmc
from PIL import Image,ImageDraw
N=512;TILE=8;SUB=4;KMAX=8
W,H=192,144
Y,X=np.mgrid[:H,:W];X=X+.5;Y=Y+.5
ENERGY=.045
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-20)
def tone(v):return np.maximum(v,0)/(1+np.maximum(v,0))
def render_n(n,L,alpha,F0):
    # Native-shaped metallic isotropic GGX+Hammon, fixed orthographic V and directional L.
    V=np.array([0.,0.,1.],np.float32);Hh=unit(L+V)
    nl=np.clip(n@L,1e-5,1);nv=np.clip(n[...,2],1e-5,1);nh=np.clip(n@Hh,0,1)
    # Stable cross-based equivalent avoids subtracting near peak.
    cr=np.cross(n,Hh);d=alpha*alpha/(np.pi*(np.sum(cr*cr,-1)+(nh*alpha)**2)**2)
    vis=.5/((1-alpha)*2*nl*nv+alpha*(nl+nv))
    F=F0+(1-F0)*(1-np.dot(L,Hh))**5
    return (ENERGY*nl*d*vis)[...,None]*F
def norm_xy(a):
    z=np.sqrt(np.maximum(0,1-np.sum(a*a,-1)))
    return unit(np.concatenate((a,z[...,None]),-1))
def maps(kind):
    rng=np.random.default_rng(100+kind)
    y,x=np.mgrid[:N,:N]
    if kind==0:
        # Copper/gold etched metal, rare near-aligned spots and grooves; continuous source samples.
        sx=.17+.055*np.sin(x*.47+3*np.sin(y*.02))+.045*np.sin(y*.81)+.015*rng.normal(size=x.shape)
        sy=.12+.045*np.cos(y*.66+2*np.sin(x*.04))+.016*rng.normal(size=x.shape)
        rare=(rng.random(x.shape)<.016)
        sx=np.where(rare,.073+.015*rng.normal(size=x.shape),sx)
        sy=np.where(rare,.040+.015*rng.normal(size=x.shape),sy)
    elif kind==1:
        # Isolated coherent flake islands, varied continuous base, intended rare modes.
        sx=.21+.025*gaussian_filter(rng.normal(size=x.shape),1.1)*3+.014*np.sin(y*.6)
        sy=.16+.023*gaussian_filter(rng.normal(size=x.shape),.9)*3+.013*np.cos(x*.63)
        rare=rng.random(x.shape)<.025
        rare=gaussian_filter(rare.astype(float),.55)>.10
        sx=np.where(rare,.078+.012*np.sin(x*.55)+.009*rng.normal(size=x.shape),sx)
        sy=np.where(rare,.044+.012*np.cos(y*.51)+.009*rng.normal(size=x.shape),sy)
    elif kind==2:
        # Strong genuine broad rough texture, adverse to a few angular atoms.
        sx=.07+.15*gaussian_filter(rng.normal(size=x.shape),.60)*1.8
        sy=.035+.15*gaussian_filter(rng.normal(size=x.shape),.6)*1.8
    else:
        # Extremely noisy granular high-entropy normal map control.
        sx=.07+.18*rng.normal(size=x.shape);sy=.035+.18*rng.normal(size=x.shape)
    a=np.stack((sx,sy),-1).astype(np.float32)
    mag=np.linalg.norm(a,axis=-1,keepdims=True)
    a*=np.minimum(1,.72/np.maximum(mag,1e-8))
    # Actual encoded RG8 normal-map texture; decode before interpolation (linear normal map).
    encoded=np.rint((a*.5+.5)*255).astype(np.uint8)
    return encoded.astype(np.float32)*(2/255)-1
def sample_xy(src,x,y,nearest=False):
    # period N, texel centers .5; interpolation per Godot XY normal sample then reconstruct Z.
    ux=x-.5;uy=y-.5
    ix=np.floor(ux).astype(int);iy=np.floor(uy).astype(int)
    if nearest:return src[np.mod(np.floor(y).astype(int),N),np.mod(np.floor(x).astype(int),N)]
    fx=ux-ix;fy=uy-iy
    a=src[iy%N,ix%N];b=src[iy%N,(ix+1)%N];c=src[(iy+1)%N,ix%N];d=src[(iy+1)%N,(ix+1)%N]
    return ((a*(1-fx[...,None])+b*fx[...,None])*(1-fy[...,None])+(c*(1-fx[...,None])+d*fx[...,None])*fy[...,None]).astype(np.float32)
def grid_norm(src,S,nearest=False):
    x=(np.arange(N*S,dtype=np.float32)+.5)/S
    y=x
    out=np.empty((N*S,N*S,3),np.float32)
    for j in range(0,len(y),64):
        xx,yy=np.meshgrid(x,y[j:j+64])
        out[j:j+len(yy)]=norm_xy(sample_xy(src,xx,yy,nearest))
    return out
def support(src,S,nearest=False):
    n=grid_norm(src,S,nearest)
    if nearest:return n,np.zeros(n.shape[:2],np.float32)
    x=(np.arange(N*S,dtype=np.float32)+.5)/S
    rad=np.empty(n.shape[:2],np.float32)
    hs=.5/S
    for j in range(0,len(x),64):
        xx,yy=np.meshgrid(x,x[j:j+64]);p=n[j:j+len(yy),:,:2]
        delta=np.zeros(xx.shape,np.float32);rmax=delta.copy()
        for dx,dy in [(-hs,-hs),(hs,-hs),(hs,hs),(-hs,hs)]:
            c=sample_xy(src,xx+dx,yy+dy)
            delta=np.maximum(delta,np.linalg.norm(c-p,axis=-1));rmax=np.maximum(rmax,np.linalg.norm(c,axis=-1))
        # Bilinear convex hull: center-to-corner XY max; reconstructed hemisphere z derivative.
        # All subcells aligned to .5 source texel-center boundaries, no hidden piece crossover.
        delta3=delta/np.sqrt(np.maximum(1-rmax*rmax,1e-7))
        rad[j:j+len(yy)]=2*np.arcsin(np.minimum(1.,.5*delta3))+2e-6
    return n,rad
def build_clusters(src,K,nearest=False,strategy="rare"):
    n,rr=support(src,SUB,nearest);Q=TILE*SUB;count=N//TILE
    nv=n.reshape(count,Q,count,Q,3).transpose(0,2,1,3,4).reshape(count*count,Q*Q,3)
    rv=rr.reshape(count,Q,count,Q).transpose(0,2,1,3).reshape(count*count,Q*Q)
    reps=np.empty((len(nv),K,3),np.float32);rads=np.empty((len(nv),K),np.float32);weights=np.zeros((len(nv),K),np.uint16)
    for j,(v,r) in enumerate(zip(nv,rv)):
        # Local positive atoms, farthest angular anchor seeds preserve rare distinct normals.
        # Ordinary kmeans control starts evenly spaced spatial samples. Both refine 4 iterations.
        anchors=[int(np.argmax(v@v.mean(0)))]
        for k in range(1,K):
            if strategy=="rare":
                dist=np.min(1-v@v[anchors].T,axis=1);anchors.append(int(np.argmax(dist)))
            else:anchors.append((k*len(v)//K+17*j)%len(v))
        centers=v[anchors].copy()
        for _ in range(4):
            idx=np.argmax(v@centers.T,axis=1)
            for k in range(K):
                b=v[idx==k]
                if len(b):centers[k]=unit(b.mean(0))
        idx=np.argmax(v@centers.T,axis=1)
        for k in range(K):
            sel=idx==k;weights[j,k]=sel.sum()
            if not sel.any():reps[j,k]=[0,0,1];rads[j,k]=0;continue
            m=unit(v[sel].mean(0))
            # Store XY in binary16 and reconstruct actual decoded metadata normal.
            # Radius covers all represented source regions, including quantization.
            rep=norm_xy(m[:2].astype(np.float16).astype(np.float32));reps[j,k]=rep
            chord=np.linalg.norm(v[sel]-rep,axis=-1)
            radius=float(np.max(2*np.arcsin(np.minimum(1,.5*chord))+r[sel]))+3e-6
            half=np.float16(radius)
            if float(half)<radius:half=np.nextafter(half,np.float16(np.inf))
            rads[j,k]=float(half)
    # Actual compact byte representation: 2×F16 XY + F16 conservative radius + U16 count.
    packed=np.empty(weights.shape,dtype=np.dtype([('xy','<f2',(2,)),('rad','<f2'),('count','<u2')]))
    packed['xy']=reps[...,:2];packed['rad']=rads;packed['count']=weights
    return norm_xy(packed['xy'].astype(np.float32)),packed['rad'].astype(np.float32),packed['count'],packed.nbytes
def dot_interval(n,r,V):
    ang=np.arccos(np.clip(n@V,-1,1))
    return np.cos(np.minimum(np.pi,ang+r)),np.cos(np.maximum(0,ang-r))
def shade_clusters(cluster,L,alpha,F0):
    n,r,w,_=cluster;Hh=unit(L+np.array([0.,0.,1.],np.float32))
    h0,h1=dot_interval(n,r,Hh);l0,l1=dot_interval(n,r,L);v0,v1=dot_interval(n,r,np.array([0.,0.,1.],np.float32))
    # Only forward-facing normal/lights in this authored material. If a cone crosses,
    # broad positivity/visibility bound and explicit refuse.
    bad=np.any((l0<=0)|(v0<=0)|(h0<=0),-1)
    h0=np.clip(h0,0,1);h1=np.clip(h1,0,1)
    D0=alpha*alpha/(np.pi*(1-h0*h0+(h0*alpha)**2)**2)
    D1=alpha*alpha/(np.pi*(1-h1*h1+(h1*alpha)**2)**2)
    # Hammon G*NdotL = .5 / [2(1-alpha)*nv+alpha(1+nv/nl)].
    G0=.5/(2*(1-alpha)*np.maximum(v1,1e-6)+alpha*(1+np.maximum(v1,1e-6)/np.maximum(l0,1e-6)))
    G1=.5/(2*(1-alpha)*np.maximum(v0,1e-6)+alpha*(1+np.maximum(v0,1e-6)/np.maximum(l1,1e-6)))
    F=F0+(1-F0)*(1-np.dot(L,Hh))**5
    ww=w.astype(np.float64)/(TILE*TILE*SUB*SUB)
    mean=np.sum(render_n(n,L,alpha,F0)*ww[...,None],axis=1)
    lo=ENERGY*np.sum(D0*G0*ww,axis=1)[:,None]*F
    hi=ENERGY*np.sum(D1*G1*ww,axis=1)[:,None]*F
    return mean,lo,hi,bad
def sat(a):
    # Periodic image integral over sampled piecewise-constant subcells.
    p=np.zeros((a.shape[0]+1,a.shape[1]+1,a.shape[2]),np.float64)
    p[1:,1:]=np.cumsum(np.cumsum(a,axis=0,dtype=np.float64),axis=1,dtype=np.float64)
    return p
def pref_local(p,x,y):
    S=p.shape[0]-1
    i=np.minimum(np.floor(x).astype(int),S-1);j=np.minimum(np.floor(y).astype(int),S-1)
    fx=x-i;fy=y-j
    return (p[j,i]*(1-fx[...,None])+p[j,i+1]*fx[...,None])*(1-fy[...,None])+(p[j+1,i]*(1-fx[...,None])+p[j+1,i+1]*fx[...,None])*fy[...,None]
def pref_periodic(p,x,y):
    S=p.shape[0]-1
    nx=np.floor(x/S);ny=np.floor(y/S);u=x-nx*S;v=y-ny*S
    top=pref_local(p,np.full_like(u,S),v)
    right=pref_local(p,u,np.full_like(v,S))
    return (nx*ny)[...,None]*p[-1,-1]+nx[...,None]*top+ny[...,None]*right+pref_local(p,u,v)
def box(p,x0,y0,x1,y1):
    return pref_periodic(p,x1,y1)-pref_periodic(p,x0,y1)-pref_periodic(p,x1,y0)+pref_periodic(p,x0,y0)
def fp(t,w):
    # Accurate axis-aligned moving UV box over true high-res periodic normal field.
    # Centers cover many repeats of source texture; fractional phase changes per frame.
    return (X*w+.43*t+.29,Y*w+.31*t+.61)
def rgb_reference(src,L,alpha,F0,x,y,w,S,nearest=False):
    # Streaming dense actual normal samples, no giant RGB+normal temporary.
    q=(np.arange(N*S,dtype=np.float32)+.5)/S
    ps=np.zeros((N*S+1,N*S+1,3),np.float64)
    for j in range(0,len(q),64):
        xx,yy=np.meshgrid(q,q[j:j+64]);z=norm_xy(sample_xy(src,xx,yy,nearest))
        sh=render_n(z,L,alpha,F0)
        rows=np.cumsum(np.cumsum(sh,axis=1,dtype=np.float64),axis=0,dtype=np.float64)+ps[j,1:]
        ps[j+1:j+1+len(rows),1:]=rows
    val=box(ps,(x-w/2)*S,(y-w/2)*S,(x+w/2)*S,(y+w/2)*S)/(w*S)**2
    # Exact sampled tile mean for fallback, same dense reference (reference-only oracle).
    nc=N//TILE;ty,tx=np.mgrid[:nc,:nc];T=TILE*S
    tile=box(ps,tx*T,ty*T,(tx+1)*T,(ty+1)*T)/(T*T)
    return val,ps,tile
def conditional(ps,tile,cluster,L,alpha,F0,x,y,w,S,tol=.005):
    # Full aligned interior tiles use compact distribution; boundary exact sampled source.
    # Compute reference all via SAT only for CPU witness. Real runtime boundary/fallback must
    # shade actual source samples or reuse valid fixed-light prefilter; not free oracle.
    mean,lo,hi,bad=shade_clusters(cluster,L,alpha,F0)
    c=tile.shape[0];mean=mean.reshape(c,c,3);lo=lo.reshape(c,c,3);hi=hi.reshape(c,c,3);bad=bad.reshape(c,c)
    # Absolute scene-display gate on each full tile; positive mixing bounds preserved
    # in linear HDR if using declared absolute HDR error, not tone-space average.
    # Use scene-linear absolute per-channel interval width .005 (stronger than display).
    ok=(np.max(hi-lo,axis=-1)<=tol)&~bad
    # Reference comparison ideal sampled vs cone support bounds; do not certify hardware.
    vio=int(np.sum((tile[ok]<lo[ok]-2e-5)|(tile[ok]>hi[ok]+2e-5)))
    rep_vio=int(np.sum((mean[ok]<lo[ok]-2e-5)|(mean[ok]>hi[ok]+2e-5)))
    actual=np.where(ok[...,None],mean,tile)
    tx0=np.ceil((x-w/2)/TILE).astype(int);ty0=np.ceil((y-w/2)/TILE).astype(int)
    tx1=np.floor((x+w/2)/TILE).astype(int);ty1=np.floor((y+w/2)/TILE).astype(int)
    nfull=np.maximum(0,tx1-tx0)*np.maximum(0,ty1-ty0)
    # No full tile if either dimension empty; avoid reversed box.
    tx1=np.maximum(tx1,tx0);ty1=np.maximum(ty1,ty0)
    full_delta=box(sat(actual-tile),tx0,ty0,tx1,ty1)*TILE*TILE/(w*w)
    full=box(ps,(x-w/2)*S,(y-w/2)*S,(x+w/2)*S,(y+w/2)*S)/(w*S)**2
    good=box(sat(ok[...,None].astype(float)),tx0,ty0,tx1,ty1)[...,0]
    # Conservative actual shading work proxy: each full accepted tile K atom
    # evals instead of dense source subcells; raw boundary and refused full tiles.
    # Fixed-light cache separate: can reuse actual tile response once per pose.
    K=cluster[2].shape[1]
    dense_work=(w*S)**2
    def boundary_axis(centers):
        chosen=np.zeros(N*S,bool)
        for q in centers:
            a=q-w/2;b=q+w/2
            left=min(b,np.ceil(a/TILE)*TILE)
            right=max(a,np.floor(b/TILE)*TILE)
            for u,v in ((a,left),(right,b)):
                if v>u:
                    ids=np.arange(int(np.floor(u*S)),int(np.ceil(v*S)))
                    chosen[ids%(N*S)]=True
        return chosen
    bx=boundary_axis(x[0]);by=boundary_axis(y[:,0])
    Q=TILE*S;bcx=bx.reshape(c,Q).sum(1);bcy=by.reshape(c,Q).sum(1)
    cached_boundaries=bcx[None,:]*Q+bcy[:,None]*Q-bcy[:,None]*bcx[None,:]
    cached_raw=int(np.where(ok,cached_boundaries,Q*Q).sum())
    modeled_work=dense_work-good*(TILE*S)**2+nfull*K
    unguarded=full+box(sat(mean-tile),tx0,ty0,tx1,ty1)*TILE*TILE/(w*w)
    return full+full_delta,unguarded,ok,{"accepted_tiles":int(ok.sum()),"tile_count":int(ok.size),"admitted_full_tiles_per_pixel":float(good.mean()),"full_tiles_per_pixel":float(nfull.mean()),"raw_dense_samples_per_pixel":dense_work,"candidate_logical_samples_per_pixel":float(modeled_work.mean()),"interval_violations_vs_finite_dense_ref":vio,"representative_interval_violations":rep_vio,"cached_unique_raw_samples_plus_groups":cached_raw+ok.size*K,"cached_full_source_samples":(N*S)**2,"cached_boundary_axis_fraction":[float(bx.mean()),float(by.mean())],"metadata_bytes":int(cluster[3]),"cached_raw_tile_samples":int((~ok).sum()*(TILE*S)**2),"cached_group_evals":int(ok.size*K)}
def moments(src,x,y,w,S=4,nearest=False):
    q=(np.arange(N*S,dtype=np.float32)+.5)/S
    ps=np.zeros((N*S+1,N*S+1,8),np.float64)
    for j in range(0,len(q),64):
        xx,yy=np.meshgrid(q,q[j:j+64]);n=norm_xy(sample_xy(src,xx,yy,nearest));slopes=n[...,:2]/n[...,2,None]
        a=np.concatenate((n,slopes,slopes[...,0:1]**2,slopes[...,1:2]**2,slopes[...,0:1]*slopes[...,1:2]),-1)
        rows=np.cumsum(np.cumsum(a,axis=1,dtype=np.float64),axis=0,dtype=np.float64)+ps[j,1:]
        ps[j+1:j+1+len(rows),1:]=rows
    v=box(ps,(x-w/2)*S,(y-w/2)*S,(x+w/2)*S,(y+w/2)*S)/(w*S)**2
    return v
def closure(m,L,alpha,F0,gh=5):
    mean=m[...,3:5]
    Cxx=np.maximum(m[...,5]-mean[...,0]**2,1e-8)
    Cyy=np.maximum(m[...,6]-mean[...,1]**2,1e-8)
    Cxy=m[...,7]-mean[...,0]*mean[...,1]
    # Strong exact footprint first/second slope moments (LEAN-like); actual
    # intrinsic GGX response convolved with fitted 2D Gaussian by Gauss-Hermite.
    l11=np.sqrt(Cxx);l21=Cxy/l11;l22=np.sqrt(np.maximum(Cyy-l21*l21,0))
    q,wt=hermgauss(gh);q=q*np.sqrt(2);wt=wt/np.sqrt(np.pi)
    col=np.zeros(m.shape[:2]+(3,))
    for i,a in enumerate(q):
        for j,b in enumerate(q):
            p=np.stack((mean[...,0]+l11*a,mean[...,1]+l21*a+l22*b,np.ones(mean.shape[:2])),-1)
            col+=wt[i]*wt[j]*render_n(unit(p).astype(np.float32),L,alpha,F0)
    return col
def lean_importance(m,L,alpha,F0):
    # Strong normal-slope Gaussian closure, actual GGX-weighted integration by
    # a deterministic importance proposal centered at the aligned half vector.
    # Exact input moments, not a weak finite sample fit. Not original LEAN BRDF.
    mean=m[...,3:5];Cxx=np.maximum(m[...,5]-mean[...,0]**2,1e-7);Cyy=np.maximum(m[...,6]-mean[...,1]**2,1e-7)
    Cxy=m[...,7]-mean[...,0]*mean[...,1]
    det=np.maximum(Cxx*Cyy-Cxy*Cxy,1e-12)
    Hh=unit(L+np.array([0.,0.,1.]));hc=Hh[:2]/Hh[2]
    q=qmc.Sobol(2,scramble=True,seed=901).random_base2(7)
    out=np.zeros(mean.shape[:2]+(3,))
    for u,v in q:
        s=alpha*np.sqrt(u/max(1-u,1e-10));a=2*np.pi*v
        p=hc+s*np.array([np.cos(a),np.sin(a)])
        delta=p-mean
        exponent=(Cyy*delta[...,0]**2-2*Cxy*delta[...,0]*delta[...,1]+Cxx*delta[...,1]**2)/det
        pdf=np.exp(-.5*np.maximum(exponent,0))/(2*np.pi*np.sqrt(det))
        proposal=alpha*alpha/(np.pi*(alpha*alpha+s*s)**2)
        val=render_n(unit(np.array([p[0],p[1],1.],np.float32)),L,alpha,F0)
        out+=val*pdf[...,None]/proposal
    return out/len(q)

def native_like(m,L,alpha,F0):
    # True exact mean sampled normal is stronger than hardware trilinear average;
    # normal-renormalized mip and Tokuyoshi/Toksvig-style broadening controls.
    # Godot reconstructs Z from filtered XY, so use mean sampled XY as proxy.
    n=norm_xy(np.clip(m[...,:2],-.9,.9))
    direct=render_n(n,L,alpha,F0)
    # Derivative roughness limiter source default about .5 sum squared differences.
    dx=np.roll(n,-1,1)-n;dy=np.roll(n,-1,0)-n
    af=np.minimum(1,alpha+np.minimum(.5*(np.sum(dx*dx,-1)+np.sum(dy*dy,-1)),.18))
    broad=render_n(n,L,af,F0)
    # Toksvig-like actual normal-length variance; intentionally strong exact footprint mean.
    var=np.maximum(0,1-np.linalg.norm(m[...,:3],axis=-1))
    tok=render_n(n,L,np.minimum(1,np.sqrt(alpha*alpha+2*var)),F0)
    return direct,broad,tok
def direct_samples(src,L,alpha,F0,x,y,w,count=64,nearest=False):
    # Equal deterministic regular footprint samples, not texture prefilter.
    n=int(np.sqrt(count));col=np.zeros(x.shape+(3,))
    for dy in (np.arange(n)+.5)/n-.5:
        for dx in (np.arange(n)+.5)/n-.5:
            z=norm_xy(sample_xy(src,x+dx*w,y+dy*w,nearest));col+=render_n(z,L,alpha,F0)
    return col/count
def err(a,b):
    d=np.mean((tone(a)-tone(b))**2,-1).ravel();n=max(1,int(np.ceil(d.size*.01)))
    return [float(np.sqrt(d.mean())),float(np.sqrt(np.partition(d,-n)[-n:].mean()))]
def picture(a):
    c=tone(a);c=np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
    return Image.fromarray(np.rint(np.clip(c,0,1)*255).astype(np.uint8))
def jpg(img,name):
    f=io.BytesIO();img.save(f,format="JPEG",quality=94,subsampling=0);raw=f.getvalue()
    print(json.dumps({"image":name,"base64":base64.b64encode(raw).decode(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"size":img.size}),flush=True)
def run(kind,w,nearest=False,S=8,frames=2):
    src=maps(kind);alpha=.012 if kind<2 else .018;F0=np.array([.86,.48,.15] if kind<2 else [.72,.78,.87],np.float32)
    clusters={K:build_clusters(src,K,nearest) for K in [4,8]}
    prev=None;rows=[]
    for t in range(frames):
        L=unit(np.array([.14+.023*t,.075+.018*t,1.],np.float32))
        x,y=fp(t,w)
        ref,ps,tile=rgb_reference(src,L,alpha,F0,x,y,w,S,nearest)
        m=moments(src,x,y,w,SUB,nearest)
        direct,rough,tok=native_like(m,L,alpha,F0)
        lean=closure(m,L,alpha,F0,5)
        lean_imp=lean_importance(m,L,alpha,F0)
        ss=direct_samples(src,L,alpha,F0,x,y,w,64,nearest)
        out={"native mean":direct,"native limiter":rough,"Toksvig":tok,"LEAN closure25":lean,"LEAN importance128":lean_imp,"direct64":ss}
        stats={}
        for K,c in clusters.items():
            cand,approx,ok,row=conditional(ps,tile,c,L,alpha,F0,x,y,w,S)
            out[f"guarded{K}"]=cand;out[f"unguarded{K}"]=approx;stats[K]=row
        out["reference"]=ref
        # independent direct reference check for 96 selected actual pixel queries,
        # 2× reference density (or exact nearest if declared).
        rng=np.random.default_rng(25+t);ids=rng.choice(W*H,96,replace=False);xx=x.ravel()[ids];yy=y.ravel()[ids]
        n=w*S*2;actual=np.zeros((len(ids),3))
        ofs=(np.arange(n)+.5)/n-.5
        # actual continuous bilinear or explicit nearest, direct ray grid.
        for j in range(0,n,16):
            u,vv=np.meshgrid(ofs,ofs[j:j+16])
            qx=xx[:,None]+u.ravel()[None,:]*w;qy=yy[:,None]+vv.ravel()[None,:]*w
            co=render_n(norm_xy(sample_xy(src,qx,qy,nearest)),L,alpha,F0)
            actual+=co.sum(axis=1)
        actual/=n*n
        check=err(ref.reshape(-1,3)[ids],actual)
        row={"kind":kind,"nearest":nearest,"width":w,"frame":t,"S":S,"reference_check_double_density_96":check,"metrics":{k:err(v,ref) for k,v in out.items()},"stats":stats}
        if prev is not None:row["temporal"]={k:float(np.sqrt(np.mean(((tone(v)-tone(ref))-(tone(prev[k])-tone(prev["reference"])))**2))) for k,v in out.items()}
        sh=Image.new("RGB",(W*3,(H+22)*2),(18,18,18));d=ImageDraw.Draw(sh)
        for j,k in enumerate(["native limiter","Toksvig","LEAN importance128","direct64","guarded4","reference"]):
            zx=j%3*W;zy=j//3*(H+22);d.text((zx+4,zy+4),k,fill="white");sh.paste(picture(out[k]),(zx,zy+22))
        jpg(sh,f"kind{kind}-{'nearest' if nearest else 'bilinear'}-w{w}-frame{t}.jpg")
        print(json.dumps(row),flush=True);prev=out
if __name__=="__main__":
    run(int(sys.argv[1]),int(sys.argv[2]),bool(int(sys.argv[3])) if len(sys.argv)>3 else False,int(sys.argv[4]) if len(sys.argv)>4 else 8,int(sys.argv[5]) if len(sys.argv)>5 else 2)

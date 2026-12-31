"""Height-correlated Smith GGX visibility arithmetic study; CPU only."""
import numpy as np, json, math
rng=np.random.default_rng(0x472e)
np.seterr(all='ignore')
def den(l,v,a):
    a2=a*a
    return l*np.sqrt(a2+(1-a2)*v*v)+v*np.sqrt(a2+(1-a2)*l*l)
def dens(l,v,a):
    p=l*v;x=l+v;a2=a*a
    chord=(1-a)*2*p+a*x
    rms=x*np.sqrt(a2+(1-a2)*p)
    k=a*(1-a)
    d=a2+k*x+(1-a)*(1-a)*p
    newton=chord-k*p*(a*(2-x)+(1-a)*(x-2*p))/d
    newton=np.where(d>0,newton,chord)
    return {'chord':chord,'rms':rms,'rmsmin':np.minimum(chord,rms),'newton':newton,'mixed':np.minimum(newton,rms),'exact2':den(l,v,a)}
def metric(val,ref,base=None):
    valid=np.isfinite(val)&np.isfinite(ref)&(ref>0)
    e=np.abs(val[valid]/ref[valid]-1)
    d={'n':int(len(val)),'invalid':int((~valid).sum()),'mean':float(e.mean()) if len(e) else 0,'rmse':float(np.sqrt(np.mean(e*e))) if len(e) else 0,'max':float(e.max()) if len(e) else 0,'p99':float(np.quantile(e,.99)) if len(e) else 0,'over':int((val[valid]>ref[valid]*(1+1e-7)).sum())}
    if base is not None:
        q=valid&np.isfinite(base)
        d['worse_than_base']=int((np.abs(val[q]/ref[q]-1)>np.abs(base[q]/ref[q]-1)+1e-7).sum())
    return d
def source_half(l,v,a,flush=False):
    h=lambda x: np.asarray(x,dtype=np.float16)
    if flush:
        h=lambda x: np.where(np.abs(np.asarray(x,dtype=np.float16))<np.float16(2**-14),np.float16(0),np.asarray(x,dtype=np.float16))
    # mix modeled as two rounded multiplications and addition (no FMA guarantee).
    d=h(h(h(2)*h(l*v))*h(h(1)-a)+h(h(l+v)*a))
    return np.minimum(h(h(.5)/d),h(65504)).astype(np.float64)
def highp_vis(l,v,a,dtype):
    l=l.astype(np.float32);v=v.astype(np.float32);a=a.astype(np.float32)
    out={k:(np.float32(.5)/d).astype(np.float32) for k,d in dens(l,v,a).items()}
    if dtype==np.float16:out={k:np.minimum(x.astype(np.float16),np.float16(65504)).astype(np.float64) for k,x in out.items()}
    return {k:x.astype(np.float64) for k,x in out.items()}
M=200000
families={}
for name in ['uniform','grazing','symmetric','asymmetric','very_smooth','near_rough','boundary']:
    if name=='uniform': l=rng.random(M);v=np.maximum(rng.random(M),1e-4);rough=rng.random(M)
    elif name=='grazing':l=10**rng.uniform(-6,-.2,M);v=10**rng.uniform(-4,-.2,M);rough=10**rng.uniform(-2,0,M)
    elif name=='symmetric': l=10**rng.uniform(-4,0,M);v=np.clip(l*(1+rng.uniform(-.03,.03,M)),1e-4,1);rough=rng.random(M)
    elif name=='asymmetric':l=10**rng.uniform(-6,-1,M);v=rng.uniform(.2,1,M);rough=rng.random(M)
    elif name=='very_smooth':l=rng.random(M);v=np.maximum(rng.random(M),1e-4);rough=10**rng.uniform(-5,-1,M)
    elif name=='near_rough':l=rng.random(M);v=np.maximum(rng.random(M),1e-4);rough=rng.uniform(.9,1,M)
    else:l=rng.choice([0.,1.,1e-7,.01,.5,1.],M);v=rng.choice([1e-4,.01,.5,1.],M);rough=rng.choice([0.,1e-6,.001,.1,.5,1.],M)
    # Physical positive cosine domain. Zero light and zero alpha separately counted.
    raw={'l_zero':int((l==0).sum()),'alpha_zero':int((rough==0).sum())}
    good=(l>0)&(rough>0)
    l=l[good];v=v[good];rough=rough[good]
    exact=.5/den(l,v,rough*rough);q={k:.5/d for k,d in dens(l,v,rough*rough).items()}
    z={'source_domain':raw,'math':{k:metric(x,exact,q['chord']) for k,x in q.items()}}
    for dt in [np.float32,np.float16]:
        ll=l.astype(dt);vv=v.astype(dt);rr=rough.astype(dt);aa=(rr*rr).astype(dt)
        mask=(ll>0)&(aa>0)
        z[str(dt)+'/refused_zero']=int((~mask).sum());ll=ll[mask];vv=vv[mask];aa=aa[mask]
        ref=.5/den(ll.astype(np.float64),vv.astype(np.float64),aa.astype(np.float64))
        if dt==np.float16:ref=np.minimum(ref,65504)
        vals=highp_vis(ll,vv,aa,dt)
        if dt==np.float16:
            vals['source_half']=source_half(ll,vv,aa);vals['source_half_ftz']=source_half(ll,vv,aa,True);base=vals['source_half']
        else:base=vals['chord']
        z[str(dt)]={k:metric(x,ref,base) for k,x in vals.items()}
    families[name]=z

# Uniform in half-vector distribution H~D(H)NoH; independent integration against
# exact correlated visibility. Reference using Hammersley prefixes with each count's own x=i/N.
def radical(n):
    x=np.arange(n,dtype=np.uint32)
    x=(x<<16)|(x>>16);x=((x&0x55555555)<<1)|((x&0xAAAAAAAA)>>1);x=((x&0x33333333)<<2)|((x&0xCCCCCCCC)>>2);x=((x&0x0F0F0F0F)<<4)|((x&0xF0F0F0F0)>>4);x=((x&0x00FF00FF)<<8)|((x&0xFF00FF00)>>8)
    return x.astype(np.float64)/2**32
def integrate(rough,nv,n,f0,compare_half=False):
    a=rough*rough;phi=2*np.pi*np.arange(n)/n;y=radical(n);hz=np.sqrt((1-y)/(1+(a*a-1)*y));hx=np.sqrt(np.maximum(0,1-hz*hz))*np.cos(phi);hy=np.sqrt(np.maximum(0,1-hz*hz))*np.sin(phi)
    vx=np.sqrt(1-nv*nv);lh=vx*hx+nv*hz;nl=2*lh*hz-nv;valid=(lh>0)&(nl>0)
    nl=nl[valid];lh=lh[valid];hz=hz[valid];hx=hx[valid];hy=hy[valid]
    V=np.full_like(nl,nv);A=np.full_like(nl,a)
    F=f0+(1-f0)*(1-lh)**5;fac=4*lh/hz*F*nl
    vals={k:float(np.sum(fac*.5/d)/n) for k,d in dens(nl,V,A).items()}
    if compare_half:
        # Isolate real_t visibility rounding with unrounded physical D,F,NL/pdf.
        ll=nl.astype(np.float16);vv=V.astype(np.float16);aa=(np.float16(rough)*np.float16(rough))*np.ones_like(ll)
        supported=(ll>0)&(aa>0);hi=highp_vis(ll[supported],vv[supported],aa[supported],np.float16)
        hs=source_half(ll[supported],vv[supported],aa[supported]);hi['source_half']=hs
        vals['half_visibility_only']={k:float(np.sum(fac[supported]*x)/n) for k,x in hi.items()}
        # Also source-like explicit half products with rounded D/F but exact geometry sampling PDF.
        D=(a*a)/(np.pi*(1-hz*hz+a*a*hz*hz)**2);pdf=D*hz/(4*lh)
        h=np.float16;hN=hz[supported].astype(h);hX=hx[supported].astype(h);hY=hy[supported].astype(h);alpha=aa[supported];hd=h(hN*alpha);kg=h(alpha/h(h(hX*hX)+h(hY*hY)+h(hd*hd)));Dh=np.minimum(h(h(kg*kg)*h(1/np.pi)),h(65504));Fh=F[supported].astype(h)
        vals['source_like_half_radiance']={}
        for k,x in hi.items():
            p=h(h(h(ll[supported]*Dh)*Fh)*x.astype(h)).astype(np.float64)
            vals['source_like_half_radiance'][k]={'energy':float(np.sum(p/pdf[supported])/n),'nonfinite':int((~np.isfinite(p)).sum())}
    return vals
energy={}
for rough in [.03,.1,.25,.5,.8,1.]:
    for nv in [.0001,.01,.05,.2,.5,.9,1.]:
        for f0 in [.04,.5,1.]:
            k=f'{rough}/{nv}/{f0}';a=integrate(rough,nv,131072,f0,False);b=integrate(rough,nv,262144,f0,True)
            b['ref_delta']=abs(a['exact2']-b['exact2']);energy[k]=b
def clean(x):
    if isinstance(x,dict): return {k:clean(v) for k,v in x.items()}
    if isinstance(x,float) and not math.isfinite(x): return None
    return x
print(json.dumps(clean({'visibility':families,'energy':energy}),allow_nan=False,indent=2))


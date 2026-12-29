import numpy as np,json,warnings
np.seterr(all='ignore')
rng=np.random.default_rng(7195026)
W=np.array([.2126,.7152,.0722],np.float64)
G=np.array([.07130343198685299,.1315141208431224,.18987923288883812,.21460642856237303,.18987923288883812,.1315141208431224,.07130343198685299])
Q=256.
def cast(a,typ):return np.asarray(a,dtype=typ)
def lum(a):return np.sum(a[...,:3]*W.astype(a.dtype),axis=-1)
def quant(a,mode):
    return a if mode.endswith('64') else a.astype(np.float32) if mode=='old32' else a.astype(np.float16).astype(np.float32)
def encode(c,alpha,mode):
    typ=np.float64 if mode.endswith('64') else np.float32
    c=cast(c,typ); alpha=cast(alpha,typ)
    den=1+lum(c);q=1/den;t=c/den[...,None]
    enc=np.concatenate([t,alpha[...,None]],axis=-1)
    if mode.startswith('extra'):enc=np.concatenate([enc,(Q*q)[...,None]],axis=-1)
    if mode.startswith('chroma'):enc=np.stack([Q*q,t[...,0]-t[...,1],t[...,2]-t[...,1],alpha],axis=-1)
    if mode.startswith('rb'):enc=np.stack([Q*q,t[...,0],t[...,2],alpha],axis=-1)
    if mode=='direct64':enc=np.concatenate([c,alpha[...,None]],axis=-1)
    return quant(enc,mode)
def sentinel(mode,typ,nc):
    z=np.zeros(nc,dtype=typ)
    if mode.startswith(('chroma','rb')):z[0]=Q
    if mode.startswith('extra'):z[4]=Q
    return z
def decode(a,mode):
    if mode=='direct64':return a.copy()
    if mode.startswith('extra'):
        q=a[...,4]/Q;t=a[...,:3]
    elif mode.startswith(('chroma','rb')):
        q=a[...,0]/Q
        if mode.startswith('chroma'):
            wr,wg,wb=W.astype(a.dtype)
            g=1-q-wr*a[...,1]-wb*a[...,2]
            t=np.stack([g+a[...,1],g,g+a[...,2]],axis=-1)
        else:
            wr,wg,wb=W.astype(a.dtype)
            g=(1-q-wr*a[...,1]-wb*a[...,2])/wg
            t=np.stack([a[...,1],g,a[...,2]],axis=-1)
        if 'proj' in mode:
            # Projection by clipping, then positive rescale to target luminance. Not original linear decode.
            t=np.maximum(t,0); l=lum(t)
            target=np.maximum(1-q,0)
            t*=np.divide(target,l,out=np.zeros_like(l),where=l>0)[...,None]
    else:
        t=a[...,:3];q=1-lum(t)
    c=t/q[...,None]
    if 'clip' in mode:c=np.clip(c,0,65504)
    return np.concatenate([c,a[...,3:4]],axis=-1)
def linear(a,uv):
    h,w,nc=a.shape
    p=uv.astype(np.float32)*np.array([w,h],dtype=np.float32)-np.float32(.5)
    i=np.floor(p).astype(np.int32);f=(p-i).astype(a.dtype)
    out=np.zeros((*uv.shape[:-1],nc),dtype=a.dtype)
    for x in (0,1):
     for y in (0,1):
      u=np.clip(i[...,0]+x,0,w-1);v=np.clip(i[...,1]+y,0,h-1)
      ww=(f[...,0] if x else 1-f[...,0])*(f[...,1] if y else 1-f[...,1])
      out+=a[v,u]*ww[...,None]
    return out
def filter_mip(a,m,mode):
    h,w,_=a.shape;h=max(h//2,1);w=max(w//2,1)
    # Source is sampled in output-grid coordinates, including virtual border positions.
    # Clamp occurs at ORIGINAL mip texture, not at a predownsampled intermediate.
    uv=np.stack(np.meshgrid((np.arange(-3,w+3)+.5)/w,(np.arange(-3,h+3)+.5)/h),axis=-1).astype(np.float32)
    d=linear(a,uv)
    for axis,n in [(1,w),(0,h)]:
      shape=(d.shape[0],w,d.shape[2]) if axis==1 else (h,d.shape[1],d.shape[2])
      out=np.zeros(shape,dtype=a.dtype);den=np.zeros(shape[:-1],dtype=a.dtype)
      for i,k in enumerate(G.astype(a.dtype)):
        z=np.take(d,np.arange(n)+i,axis=axis)
        weight=k*(np.clip(m*.2,0,1)+(1-np.clip(m*.2,0,1))*z[...,3])
        den+=weight;out+=z*weight[...,None]
      s=sentinel(mode,a.dtype,a.shape[-1])
      d=np.divide(out,den[...,None],out=np.broadcast_to(s,out.shape).copy(),where=den[...,None]>0)
    return quant(d,mode)
def pyramid(c,valid,mode):
    a=encode(c,valid,mode);out=[a];m=1
    while min(a.shape[:2])>1:
        a=filter_mip(a,m,mode);out.append(a);m+=1
    return out
def trilinear(p,uv,lod):
    L=len(p);q=np.clip(lod.astype(np.float32),0,L-1);i=np.floor(q).astype(np.int32);f=(q-i).astype(p[0].dtype)
    a=np.zeros((*uv.shape[:-1],p[0].shape[-1]),dtype=p[0].dtype)
    for m,x in enumerate(p):
      w=np.where(i==m,1-f,np.where(i+1==m,f,0)).astype(p[0].dtype)
      a+=linear(x,uv.astype(x.dtype))*w[...,None]
    return a
def half_resolve(p,uv4,lod4,weights,mode):
    c=decode(trilinear(p,uv4,lod4),mode)
    out=np.sum(c*weights.astype(c.dtype)[...,None],axis=1)/np.sum(weights.astype(c.dtype),axis=1)[...,None]
    # actual half-size path stores RGBA16F after decode and bilateral averaging. Hypothetical old32 comparator
    # uses same final actual RGBA16F unless reference/operator mode.
    if 'clip' in mode:out[...,:3]=np.clip(out[...,:3],0,65504)
    return out if mode.endswith('64') else out.astype(np.float16).astype(np.float32)
def filmic(x):
    A=.88;B=.6;C=.1;D=.2;E=.01;F=.3
    return ((x*(A*x+C*B)+D*E)/(x*(A*x+B)+D*F))-E/F
modes=['old64','old16','old32','extra16','extra_clip16','chroma16','chroma_proj16','chroma_proj_clip16','rb16','rb_proj16','rb_proj_clip16','chroma64','extra64','direct64']
rows={};data={}
def add(group,mode,y,ref):
    rr=rows.setdefault(group,{}).setdefault(mode,{'finite':[],'relative':[],'absolute':[],'low_cross':[],'ev':[],'negative':[],'tonemap':{str(z):[] for z in [.01,1,100,1000]},'reflection_only':{str(z):[] for z in [.01,1,100,1000]}})
    y=np.asarray(y,dtype=np.float64);ref=np.asarray(ref,dtype=np.float64)
    finite=np.all(np.isfinite(y),axis=-1);rr['finite'].extend(finite.tolist())
    y=y[finite];ref=ref[finite]
    if not len(y):return
    denom=np.maximum(np.max(abs(ref[...,:3]),axis=-1),1e-8)
    err=abs(y[...,:3]-ref[...,:3])
    rr['relative'].extend((np.max(err,axis=-1)/denom).tolist());rr['absolute'].extend(np.max(err,axis=-1).tolist())
    low=ref[...,:3]<1e-4*denom[...,None]
    rr['low_cross'].extend((np.max(np.where(low,err,0),axis=-1)/denom).tolist())
    rr['negative'].extend((np.min(y[...,:3],axis=-1)<-1e-7).tolist())
    # composition actual shader: fade SSR, premultiplied alpha, blend ordinary independent environment.
    # fixed roughness=.65, smoothstep->.5; environment RGB=.03,.06,.12. same for all methods.
    env=np.array([.03,.06,.12]);v=env*(1-.5*y[...,3:])+.5*y[...,:3]
    t=env*(1-.5*ref[...,3:])+.5*ref[...,:3]
    rr['ev'].extend(abs(np.log2(np.maximum(lum(v),1e-12)/np.maximum(lum(t),1e-12))).tolist())
    for e in [.01,1,100,1000]:
        a=np.clip(filmic(np.maximum(v*e,0))/filmic(4),0,1);b=np.clip(filmic(np.maximum(t*e,0))/filmic(4),0,1)
        rr['tonemap'][str(e)].extend(np.max(abs(a-b),axis=-1).tolist())
        a0=np.clip(filmic(np.maximum(y[...,:3]*e,0))/filmic(4),0,1);b0=np.clip(filmic(np.maximum(ref[...,:3]*e,0))/filmic(4),0,1)
        rr['reflection_only'][str(e)].extend(np.max(abs(a0-b0),axis=-1).tolist())
for scene in ['gray','saturated','dark_gray','mixed','bright_checker','validity_holes','near_zero_channel']:
 for j,scale in enumerate([1e-6,1e-4,.01,.2,1,10,100,1000,5000,16000,65504]):
    h,w=(32,32) if j%2==0 else (31,39)
    a=np.ones((h,w),np.float64)
    valid=np.ones((h,w),np.float64)
    if scene=='gray':c=np.tile(a[...,None],(1,1,3))*scale
    elif scene=='dark_gray':c=np.tile(rng.uniform(.000001,.01,(h,w))[...,None],(1,1,3))*scale
    elif scene=='saturated':
        c=np.eye(3)[rng.integers(0,3,(h,w))]*scale
    elif scene=='mixed':
        c=rng.uniform(0,1,(h,w,3))*10**rng.uniform(-4,0,(h,w,1))*scale
    elif scene=='bright_checker':
        f=(np.indices((h,w)).sum(axis=0)%2).astype(float);c=np.tile((.001+.999*f)[...,None],(1,1,3))*scale
    elif scene=='validity_holes':
        c=rng.uniform(0,1,(h,w,3))*scale;valid=rng.choice([0,.01,.1,.5,1],size=(h,w))
    else:
        c=rng.uniform(.2,1,(h,w,3))*scale
        # one channel near zero, heldout random choice
        idx=rng.integers(0,3,(h,w));c[np.arange(h)[:,None],np.arange(w)[None,:],idx]*=rng.uniform(0,1e-5,(h,w))
    # previous-frame source represented in half (synthetic samples, no screen trace here)
    c=c.astype(np.float16).astype(np.float64)*valid[...,None]
    n=128;uv=rng.uniform(.09,.91,(n,2));lod=rng.uniform(0,4,(n,))
    # include exact level-zero and sharp samples at texel centers as controls
    lod[:32]=0
    uv[:32]=np.stack([(rng.integers(1,w-1,32)+.5)/w,(rng.integers(1,h-1,32)+.5)/h],axis=1)
    px=rng.integers(2,2*w-2,n);py=rng.integers(2,2*h-2,n)
    pp=np.stack([px,py],axis=-1);base=(pp-1)//2
    offs=np.array([[0,0],[1,0],[0,1],[1,1]])
    uv4=(base[:,None,:]+offs+.5)/np.array([w,h])
    f=np.mod((pp+.5)*.5,1)
    b=np.stack([f[:,0]*f[:,1],(1-f[:,0])*f[:,1],f[:,0]*(1-f[:,1]),(1-f[:,0])*(1-f[:,1])],axis=1)
    wt=(b*np.exp(-2048*rng.uniform(0,.005,(n,4))-32*rng.uniform(0,.125,(n,4))-16*rng.uniform(0,.2,(n,4)))).astype(np.float32)
    # source per-half-pixel R8 mip encoding before actual mip-level multiplies 14
    lod4=(np.round(rng.uniform(0,4,(n,4))/14*255)/255)*14
    p=pyramid(c,valid,'old64')
    rfull=decode(trilinear(p,uv,lod),'old64')
    rhalf=half_resolve(p,uv4,lod4,wt,'old64')
    for mode in modes:
        p=pyramid(c,valid,mode)
        a=decode(trilinear(p,uv,lod),mode)
        ah=half_resolve(p,uv4,lod4,wt,mode)
        for group,yy,rr in [('full',a,rfull),('half',ah,rhalf)]:
            add(group,mode,yy,rr);add(group+'_'+scene,mode,yy,rr)
            if scale>=1000:add(group+'_HDR',mode,yy,rr)
            if scale<=.01:add(group+'_dark',mode,yy,rr)
def stats(x):
    a=np.asarray(x,dtype=np.float64)
    if not len(a):return {}
    return {'mean':float(a.mean()),'p95':float(np.quantile(a,.95)),'max':float(a.max())}
out={}
for gn,ms in rows.items():
 out[gn]={}
 for m,r in ms.items():
    out[gn][m]={'count':len(r['finite']),'nonfinite':len(r['finite'])-sum(r['finite']),'negative':int(sum(r['negative']))}
    for k in ['relative','absolute','low_cross','ev']:out[gn][m][k]=stats(r[k])
    out[gn][m]['tonemap']={e:stats(v) for e,v in r['tonemap'].items()}
    out[gn][m]['reflection_only']={e:stats(v) for e,v in r['reflection_only'].items()}
# White HDR transition control (quantized source, no filter, constant valid).
L=np.geomspace(1e-6,65504,6000).astype(np.float16).astype(np.float64)
C=np.repeat(L[:,None],3,axis=1)
out['uniform_ramp']={}
for m in modes:
    y=decode(encode(C,np.ones(len(C)),m),m)[:,0].astype(np.float64); f=np.isfinite(y)
    out['uniform_ramp'][m]={'nonfinite':int(np.sum(~f)),'negatives':int(np.sum(y<0)),
      'relative':stats(abs(y[f]-L[f])/L[f]),'decreases_on_increasing_input':int(np.sum(np.diff(y)<0)),
      'at_16000_approx':float(y[np.argmin(abs(L-16000))]) if np.isfinite(y[np.argmin(abs(L-16000))]) else None}
# Explicit wholly invalid/black source; affine or extra residual MUST store q*256=256.
empty=np.zeros((7,9,3));invalid=np.zeros((7,9));uv=np.array([[.25,.25],[.5,.5],[.99,.99]])
out['zero_sentinel']={}
for m in modes:
    x=decode(trilinear(pyramid(empty,invalid,m),uv,np.array([0.,1.,2.])),m)
    out['zero_sentinel'][m]={'finite':bool(np.isfinite(x).all()),'all_zero':bool(np.max(abs(x))==0)}
# Domain arithmetic, NOT simulation of signed-light behavior. Signed input refused for positive-range clamp.
out['domain']={'q_scaled_min':Q/(1+65504),'q_scaled_max':Q,'half_min_normal':float(np.finfo(np.float16).tiny),'half_max':float(np.finfo(np.float16).max),
    'signed_gray_minus_point9999_qscaled':Q/(1-.9999),
    'black_correct_residual':Q,'black_wrong_rgba_zero_residual':0}
print(json.dumps(out,indent=2,allow_nan=False))
"""Deterministic source RG8, packed F16 cone preparation and F32 shader-shaped witness."""
from study import *
from coarse_guard import coarse
import argparse,pathlib

def assets(kind):
    src=maps(kind)
    raw=np.rint((src*.5+.5)*255).astype(np.uint8)
    # Reuse exact encoded normal samples; support in float32 previous source witness.
    n,r=support(src,2)
    c,rad=coarse(n,r,2)
    xy=c[...,:2].astype(np.float16)
    dec=norm_xy(xy.astype(np.float32)).astype(np.float64)
    rad=rad+np.linalg.norm(c-dec,axis=-1)+3e-6
    half=rad.astype(np.float16)
    half=np.where(half.astype(float)<rad,np.nextafter(half,np.float16(np.inf)),half)
    packed=np.concatenate((xy,half[...,None]),axis=-1).astype("<f2")
    # Actual 3 halfwords/block, unpadded. SSBO unpackHalf2x16 from uint32 pairs.
    words=np.frombuffer(packed.tobytes(),dtype="<u4")
    hwords=np.stack(((words&65535).astype("<u2"),(words>>16).astype("<u2")),axis=-1).ravel()
    assert np.array_equal(hwords.view("<f2").reshape(packed.shape),packed)
    return raw,packed
def unit32(v):
    v=np.asarray(v,np.float32)
    return (v/np.sqrt(np.sum(v*v,axis=-1,keepdims=True,dtype=np.float32))).astype(np.float32)
def decode32(xy):
    xy=np.asarray(xy,np.float32)
    z=np.sqrt(np.maximum(np.float32(0),np.float32(1)-np.sum(xy*xy,axis=-1,dtype=np.float32)))
    return unit32(np.concatenate((xy,z[...,None]),-1))
def pose32(t):
    L=unit32([.14+.060*t,.075-.018*t,1.]);V=unit32([-.018*t,.030*t,1.])
    return unit32(L),unit32(V)
def block_upper(packed,L,V,a,dtype):
    F=dtype;L=np.asarray(L,dtype);V=np.asarray(V,dtype);H=unit(L+V).astype(dtype)
    xy=packed[...,:2].astype(dtype)
    C=unit(np.concatenate((xy,np.sqrt(np.maximum(F(0),F(1)-np.sum(xy*xy,axis=-1,dtype=dtype)))[...,None]),-1)).astype(dtype)
    r=packed[...,2].astype(dtype)+F(.00002)
    nv=np.sum(C*V,axis=-1,dtype=dtype)-r
    good=(np.minimum(nv,np.minimum(np.sum(C*L,axis=-1,dtype=dtype)-r,np.sum(C*H,axis=-1,dtype=dtype)-r))>F(.05))
    dist=np.sqrt(np.sum((C-H)**2,axis=-1,dtype=dtype))
    chord=np.minimum(np.maximum(F(0),dist-r),np.sqrt(F(2)))
    q=a*a+(F(1)-a*a)*chord*chord*(F(1)-F(.25)*chord*chord)
    D=a*a/(F(np.pi)*q*q)
    G=F(.25)/(np.maximum(nv,F(.05))*(F(1)-a))
    return np.where(good,F(.045)*D*G,np.inf)
def source_grid(raw,S):
    # Actual manual normalized UNORM interpolation in float32, dyadic positions.
    u=raw.astype(np.float32)/np.float32(255)
    p=(np.arange(512*S,dtype=np.float32)+.5)/S-.5
    i=np.floor(p).astype(np.int32);f=(p-i).astype(np.float32);i=i&511;j=(i+1)&511
    out=np.empty((512*S,512*S,3),np.float32)
    for y in range(0,len(p),64):
        iy=i[y:y+64];jy=j[y:y+64];fy=f[y:y+64,None,None];fx=f[None,:,None]
        a=u[iy[:,None],i[None,:]];b=u[iy[:,None],j[None,:]];c=u[jy[:,None],i[None,:]];d=u[jy[:,None],j[None,:]]
        e=a*(1-fx)+b*fx;g=c*(1-fx)+d*fx
        out[y:y+len(iy)]=decode32((e*(1-fy)+g*fy)*np.float32(2)-np.float32(1))
    return out
def shade32(n,L,V,a,F0):
    H=unit32(L+V);nl=np.clip(np.sum(n*L,axis=-1,dtype=np.float32),1e-5,1);nv=np.clip(np.sum(n*V,axis=-1,dtype=np.float32),1e-5,1);nh=np.clip(np.sum(n*H,axis=-1,dtype=np.float32),0,1)
    cr=np.cross(n,H);z=np.sum(cr*cr,axis=-1,dtype=np.float32)+(a*nh)**2
    D=a*a/(np.float32(np.pi)*np.maximum(z*z,np.float32(1e-20)))
    G=np.float32(.5)/(np.float32(2)*(1-a)*nl*nv+a*(nl+nv))
    F=F0+(1-F0)*np.float32(np.clip(1-np.sum(L*H,dtype=np.float32),0,1)**5)
    return (np.float32(.045)*nl*D*G)[...,None]*F
def mip_chain(arr):
    a=arr.astype(np.float16);levels=[a]
    while a.shape[0]>1:
        a=a.astype(np.float32);a=(.25*(a[::2,::2]+a[::2,1::2]+a[1::2,::2]+a[1::2,1::2])).astype(np.float16)
        levels.append(a)
    return levels
def sample_level(a,x,y):
    N=a.shape[0];u=x*N-.5;v=y*N-.5;i=np.floor(u).astype(int);j=np.floor(v).astype(int);f=(u-i)[...,None];g=(v-j)[...,None]
    return (a[j%N,i%N].astype(float)*(1-f)+a[j%N,(i+1)%N].astype(float)*f)*(1-g)+(a[(j+1)%N,i%N].astype(float)*(1-f)+a[(j+1)%N,(i+1)%N].astype(float)*f)*g
def draw_mip(levels,x,y,w):
    lod=np.log2(w*levels[0].shape[0]/512);i=int(lod);f=lod-i
    return sample_level(levels[i],x/512,y/512)*(1-f)+sample_level(levels[i+1],x/512,y/512)*f
def baseline_draw_cpu(src,L,V,a,F0,x,y,w,S=8):
    # finite reference 8x actual continuous bilinear source, same exact-area model as earlier
    from dynamic import query
    return query(src,L,V,a,F0,x,y,w,S)
def selftest(kind):
    raw,packed=assets(kind);n4=source_grid(raw,4)
    F0=np.array([.86,.48,.15] if kind==1 else [.72,.78,.87],np.float32);a=np.float32(.012 if kind==1 else .018);w=24 if kind==1 else 16
    src=raw.astype(np.float32)*(2/255)-1
    rows=[];prev=None
    for t in [0,1,2,3,4]:
        L,V=pose32(t);u32=block_upper(packed,L,V,a,np.float32);u64=block_upper(packed,L,V,np.float64(a),np.float64)
        ok32=u32<=np.float32(.003*.999);ok64=u64<=.003*.999
        rgb4=shade32(n4,L,V,a,F0)
        # Same shader sum order: top-left, top-right, bottom-left, bottom-right
        full=(np.float32(.25)*(rgb4[::2,::2]+rgb4[::2,1::2]+rgb4[1::2,::2]+rgb4[1::2,1::2])).astype(np.float16)
        exactmask=np.repeat(np.repeat(ok32,2,0),2,1)
        candidate=np.where(exactmask[...,None] if kind==1 else False,np.float16(0),full)
        x,y=fp(t,w)
        out={"ordinary4-mip":draw_mip(mip_chain(rgb4),x,y,w),"collapsed4-mip":draw_mip(mip_chain(full),x,y,w),"sparse-mip":draw_mip(mip_chain(candidate),x,y,w)}
        # Independent exact area reference; optional slow for full control.
        ref=baseline_draw_cpu(src,L,V,a,F0,x,y,w,8)
        row={"kind":kind,"pose":t,"actual_half_raw_missed_forced":int(np.sum(exactmask&(full.max(-1)>.003+2e-6))),"forced_skip_fraction":float(ok32.mean()),"authorized_skip_fraction":float(ok32.mean()) if kind==1 else 0.0,
             "f32_f64_gate_disagreements":int(np.sum(ok32!=ok64)),"f32_only":int(np.sum(ok32&~ok64)),"f64_only":int(np.sum(ok64&~ok32)),
             "max_omitted_full_half":float(full[exactmask].max()) if exactmask.any() else 0,
             "metrics":{k:err(v,ref) for k,v in out.items()},
             "sparse_vs_collapsed_mip":err(out["sparse-mip"],out["collapsed4-mip"])}
        if prev is not None:row["temporal"]={k:float(np.sqrt(np.mean(((tone(v)-tone(ref))-(tone(prev[k])-tone(prev["ref"])))**2))) for k,v in out.items()}
        prev={**out,"ref":ref};print(json.dumps(row),flush=True);rows.append(row)
    return rows
def box_axis_segment(a,W,axis):
    # GPU-shaped float32 row/column segment32 with actual order, no global prefix.
    v=np.asarray(a,np.float32)
    if axis==0:v=v.transpose(1,0,2)
    N=v.shape[1];out=np.empty_like(v)
    for k in range(0,N,32):
        acc=np.zeros((N,v.shape[2]),np.float32)
        for j in range(W):acc+=v[:,(k+j)%N]
        for j in range(min(32,N-k)):
            i=k+j;out[:,i]=np.maximum(acc,0)/np.float32(W)
            if j<31 and i+1<N:
                acc-=v[:,i];acc+=v[:,(i+W)%N]
    if axis==0:out=out.transpose(1,0,2)
    return out
def box_atlas(a,W):
    return box_axis_segment(box_axis_segment(a,W,1),W,0).astype(np.float16)
def exact_box_atlas(a,W):
    def axis(v):
        N=v.shape[1];ex=np.concatenate((v,v[:,:W-1]),axis=1).astype(np.float64)
        cs=np.zeros((v.shape[0],ex.shape[1]+1,v.shape[2]),np.float64);cs[:,1:]=np.cumsum(ex,axis=1,dtype=np.float64)
        return (cs[:,W:W+N]-cs[:,:N])/W
    return axis(axis(a).transpose(1,0,2)).transpose(1,0,2)
def draw_box(atlas,x,y,w):
    N=atlas.shape[0];W=w*N/512
    return sample_level(atlas,(x*N/512-W*.5+.5)/N,(y*N/512-W*.5+.5)/N)
def box_selftest(kind,frames=(0,1,2,3,4)):
    raw,packed=assets(kind);n4=source_grid(raw,4);src=raw.astype(np.float32)*(2/255)-1
    F0=np.array([.86,.48,.15] if kind==1 else [.72,.78,.87],np.float32);a=np.float32(.012 if kind==1 else .018);w=24 if kind==1 else 16
    W=2*w;prev=None
    for t in frames:
        L,V=pose32(t);u32=block_upper(packed,L,V,a,np.float32);u64=block_upper(packed,L,V,np.float64(a),np.float64);ok=u32<=np.float32(.003*.999)
        rgb4=shade32(n4,L,V,a,F0)
        full=(np.float32(.25)*(rgb4[::2,::2]+rgb4[::2,1::2]+rgb4[1::2,::2]+rgb4[1::2,1::2])).astype(np.float16)
        mask=np.repeat(np.repeat(ok,2,0),2,1)
        sparse=np.where(mask[...,None] if kind==1 else False,np.float16(0),full)
        x,y=fp(t,w);ref=baseline_draw_cpu(src,L,V,a,F0,x,y,w,8)
        out={};stats={}
        for label,raw_field in [("full",full),("sparse",sparse)]:
            atlas=box_atlas(raw_field,W);exact=exact_box_atlas(raw_field,W)
            exact_h=exact.astype(np.float16)
            bits=atlas.view("<u2").astype(np.int32)-exact_h.view("<u2").astype(np.int32)
            out[label]=draw_box(atlas,x,y,w)
            out[label+" exact atlas"]=draw_box(exact,x,y,w)
            from adaptive_cache import cache_val
            direct=cache_val(raw_field.astype(np.float32),x,y,w,2)
            stats[label]={"max_abs_half_atlas":float(np.max(np.abs(atlas.astype(float)-exact_h.astype(float)))),"more_than_one_half_ulp":int(np.sum(np.abs(bits)>1)),"max_exact_bilinear_vs_direct_box":float(np.max(np.abs(out[label+" exact atlas"]-direct))),"max_quantized_bilinear_vs_direct_box":float(np.max(np.abs(out[label]-direct)))}
        row={"kind":kind,"pose":t,"stats":stats,"metrics":{k:err(v,ref) for k,v in out.items()},"f32_accepted_above_ideal_point003":int(np.sum(ok&(u64>.003))),"shade_count":int(4*mask.size-4*mask.sum()) if kind==1 else int(4*mask.size)}
        if prev is not None:row["temporal"]={k:float(np.sqrt(np.mean(((tone(v)-tone(ref))-(tone(prev[k])-tone(prev["ref"])))**2))) for k,v in out.items()}
        prev={**out,"ref":ref};print(json.dumps(row),flush=True)

def prepare(path):
    path=pathlib.Path(path);path.mkdir(parents=True,exist_ok=True);meta={}
    for kind in [1,2]:
        raw,packed=assets(kind)
        for name,b in [(f"kind{kind}.rg8",raw.tobytes()),(f"kind{kind}.cone6",packed.tobytes())]:
            (path/name).write_bytes(b);meta[name]={"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
    (path/"input-manifest.json").write_text(json.dumps(meta,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out");p.add_argument("--selftest",type=int,choices=[1,2]);p.add_argument("--box-test",type=int,choices=[1,2]);args=p.parse_args()
    if args.out:prepare(args.out)
    if args.selftest:selftest(args.selftest)
    if args.box_test:box_selftest(args.box_test,(0,1,2,3,4) if args.box_test==1 else (1,4))

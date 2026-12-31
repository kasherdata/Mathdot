"""Dynamic direction cache, actual authored RG8 normal maps, CPU finite reference.
Includes exact current cone bound (ideal arithmetic), not GPU certification.
"""
from study import *
from adaptive_cache import cache_val
from scipy.stats import qmc

def shade(n,L,V,a,F0):
    Hh=unit(L+V);nl=np.clip(n@L,1e-5,1);nv=np.clip(n@V,1e-5,1);nh=np.clip(n@Hh,0,1)
    D=a*a/(np.pi*(np.sum(np.cross(n,Hh)**2,-1)+(a*nh)**2)**2)
    G=.5/(2*(1-a)*nl*nv+a*(nl+nv))
    F=F0+(1-F0)*(1-np.dot(L,Hh))**5
    return (ENERGY*nl*D*G)[...,None]*F

def interval(n,r,L,V,a,F0):
    Hh=unit(L+V);h0,h1=dot_interval(n,r,Hh);l0,l1=dot_interval(n,r,L);v0,v1=dot_interval(n,r,V)
    # Work in float64 bounds, source samples float32, not hardware interval rounding.
    h0=np.clip(h0,0,1);h1=np.clip(h1,0,1)
    D0=a*a/(np.pi*(1-h0*h0+(a*h0)**2)**2)
    D1=a*a/(np.pi*(1-h1*h1+(a*h1)**2)**2)
    G0=.5/(2*(1-a)*np.maximum(v1,1e-5)+a*(1+np.maximum(v1,1e-5)/np.maximum(l0,1e-5)))
    G1=.5/(2*(1-a)*np.maximum(v0,1e-5)+a*(1+np.maximum(v0,1e-5)/np.maximum(l1,1e-5)))
    F=F0+(1-F0)*(1-np.dot(L,Hh))**5
    lo=ENERGY*(D0*G0)*F.max(); hi=ENERGY*(D1*G1)*F.max()
    bad=(l0<=1e-5)|(v0<=1e-5)|(h0<=0)
    return (np.where(bad,0,lo),np.where(bad,np.inf,hi))

def refine(src,n,ids,L,V,a,F0):
    s=n.shape[0];y=(ids//s+.5)/2;x=(ids%s+.5)/2
    out=np.zeros((len(ids),3))
    for dy in [-.125,.125]:
        for dx in [-.125,.125]:
            out+=shade(norm_xy(sample_xy(src,x+dx,y+dy)),L,V,a,F0)
    return out/4

def query(src,L,V,a,F0,x,y,w,S):
    n=grid_norm(src,S);arr=shade(n,L,V,a,F0);return cache_val(arr,x,y,w,S)
def direct(src,L,V,a,F0,x,y,w,count=64):
    q=qmc.Sobol(2,scramble=True,seed=712).random_base2(int(np.log2(count)))-.5
    out=np.zeros(x.shape+(3,))
    for u,v in q:out+=shade(norm_xy(sample_xy(src,x+u*w,y+v*w)),L,V,a,F0)
    return out/count
def pose(t,mode):
    if mode=="slow": L=unit(np.array([.14+.006*t,.075+.002*t,1.]));V=unit(np.array([.002*t,-.003*t,1.]))
    elif mode=="fast": L=unit(np.array([.14+.060*t,.075-.018*t,1.]));V=unit(np.array([-.018*t,.030*t,1.]))
    else: L=unit(np.array([.14,.075,1.]));V=unit(np.array([0.,0.,1.]))
    return L.astype(np.float32),V.astype(np.float32)
def run(kind,mode,frames=5):
    src=maps(kind);a=.012 if kind<2 else .018;F0=np.array([.86,.48,.15] if kind<2 else [.72,.78,.87],np.float32);w=24 if kind<2 else 16
    n,r=support(src,2);r64=r.astype(np.float64);n64=n.astype(np.float64)
    # Quantized radius alternative corrected upward, source centers recomputed from exact RG8.
    rh=r.astype(np.float16);rh=np.where(rh.astype(np.float32)<r,np.nextafter(rh,np.float16(np.inf)),rh).astype(np.float64)
    k=int(np.ceil(.2*r.size));stale={e:None for e in [.001,.003,.005]};old=None;prev=None
    for t in range(frames):
        L,V=pose(t,mode);x,y=fp(t,w)
        lo,hi=interval(n64,rh,L.astype(float),V.astype(float),a,F0)
        ids=np.argpartition((hi-lo).ravel(),-k)[-k:]
        selected=np.zeros(r.size,bool);selected[ids]=True
        base=shade(n,L,V,a,F0);ranked=base.copy();ranked.reshape(-1,3)[ids]=refine(src,n,ids,L,V,a,F0)
        rankhalf=ranked.astype(np.float16).astype(np.float32)
        ref=query(src,L,V,a,F0,x,y,w,8)
        out={"reference":ref,"cache2":cache_val(base,x,y,w,2),"rebuild20":cache_val(rankhalf,x,y,w,2),"cache4":query(src,L,V,a,F0,x,y,w,4),"direct64":direct(src,L,V,a,F0,x,y,w)}
        if old is None:old=rankhalf.copy()
        out["stale0"]=cache_val(old,x,y,w,2)
        stats={}
        for e,c in stale.items():
            # Every current value and old stored value in [0,e] ensures absolute stale error <=e.
            # No incremental angle integration, old anchor may be arbitrarily old.
            if c is None: keep=np.zeros(r.shape,bool);c=rankhalf.copy()
            else:
                keep=(hi<=e)&(np.max(c,axis=-1)<=e);c=np.where(keep[...,None],c,rankhalf)
            stale[e]=c
            upd=~keep;changed=(np.max(np.abs(c-rankhalf),axis=-1)>e+1e-7)
            stats[str(e)]={"update_fraction":float(upd.mean()),"shade_work":int(upd.sum()+4*np.sum(upd.ravel()&selected)),"guard_violations_against_current_half":int(changed.sum()),"max_cache_delta":float(np.max(np.abs(c-rankhalf))),"storage_bytes_half_RGB":int(r.size*6),"radius_half_bytes":int(r.size*2)}
            out[f"guard{e}"]=cache_val(c,x,y,w,2)
        # conventional future-key angular linear interpolation, same cache size per key (2x storage)
        # keyframe interval 4 steps: rebuilding current exact rank20 only at endpoints.
        # endpoints measured independently by separate run only; compare actual future lookahead.
        if t in [1,2,3]:
            Ln,Vn=pose(4,mode);lon,hin=interval(n64,rh,Ln.astype(float),Vn.astype(float),a,F0)
            idn=np.argpartition((hin-lon).ravel(),-k)[-k:]
            newer=shade(n,Ln,Vn,a,F0);newer.reshape(-1,3)[idn]=refine(src,n,idn,Ln,Vn,a,F0)
            newer=newer.astype(np.float16).astype(np.float32)
            out["angular lerp4"]=cache_val(old*(1-t/4)+newer*(t/4),x,y,w,2)
        else:out["angular lerp4"]=out["rebuild20"]
        row={"kind":kind,"mode":mode,"frame":t,"metrics":{k:err(v,ref) for k,v in out.items()},"guards":stats,"rebuild_shades":int(r.size+4*k),"cache4_shades":int(16*N*N),"direct64_shades":int(W*H*64)}
        if prev is not None:row["temporal"]={key:float(np.sqrt(np.mean(((tone(v)-tone(ref))-(tone(prev[key])-tone(prev["reference"])))**2))) for key,v in out.items()}
        if t in [2,4]:
            sh=Image.new("RGB",(W*3,(H+22)*2),(18,18,18));d=ImageDraw.Draw(sh)
            for j,key in enumerate(["stale0","angular lerp4","direct64","guard0.003","rebuild20","reference"]):
                zx=j%3*W;zy=j//3*(H+22);d.text((zx+4,zy+4),key,fill="white");sh.paste(picture(out[key]),(zx,zy+22))
            jpg(sh,f"dynamic-kind{kind}-{mode}-frame{t}.jpg")
        print(json.dumps(row),flush=True);prev=out
if __name__=="__main__":run(int(sys.argv[1]),sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 5)

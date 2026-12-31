"""Strong conventional fixed-light/view pre-shaded radiance baseline.
Actual same bilinear or nearest source BRDF at 1,2,4 and 8 subtexel grids;
weighted periodic footprint integration. No inferred normal reconstruction.
"""
from study import *
def cached_case(kind,w,nearest=False,frames=2):
    src=maps(kind);alpha=.012 if kind<2 else .018;F0=np.array([.86,.48,.15] if kind<2 else [.72,.78,.87],np.float32)
    prev=None
    for t in range(frames):
        L=unit(np.array([.14+.023*t,.075+.018*t,1.],np.float32));x,y=fp(t,w);ref,ps,_=rgb_reference(src,L,alpha,F0,x,y,w,8 if not nearest else 2,nearest);del ps
        out={}
        for S in [1,2,4]:
            value,ps,_=rgb_reference(src,L,alpha,F0,x,y,w,S,nearest)
            del ps
            out[f"radiance_cache{S}"]=value
        m=moments(src,x,y,w,SUB,nearest)
        direct,rough,tok=native_like(m,L,alpha,F0)
        out["native limiter"]=rough;out["Toksvig"]=tok;out["LEAN importance128"]=lean_importance(m,L,alpha,F0)
        out["direct64"]=direct_samples(src,L,alpha,F0,x,y,w,64,nearest)
        out["reference"]=ref
        row={"kind":kind,"nearest":nearest,"width":w,"frame":t,"metrics":{k:err(v,ref) for k,v in out.items()},"source_shade_evals_fixed_direction":{"cache1":N*N,"cache2":4*N*N,"cache4":16*N*N,"raw_per_pixel64":W*H*64},"source_normal_bytes_RG8":2*N*N}
        if prev is not None:row["temporal"]={k:float(np.sqrt(np.mean(((tone(v)-tone(ref))-(tone(prev[k])-tone(prev["reference"])))**2))) for k,v in out.items()}
        sh=Image.new("RGB",(W*3,(H+22)*2),(18,18,18));d=ImageDraw.Draw(sh)
        for j,k in enumerate(["native limiter","LEAN importance128","direct64","radiance_cache1","radiance_cache2","reference"]):
            zx=j%3*W;zy=j//3*(H+22);d.text((zx+4,zy+4),k,fill="white");sh.paste(picture(out[k]),(zx,zy+22))
        jpg(sh,f"cache-kind{kind}-{'nearest' if nearest else 'bilinear'}-w{w}-frame{t}.jpg")
        print(json.dumps(row),flush=True);prev=out
if __name__=="__main__":
    cached_case(int(sys.argv[1]),int(sys.argv[2]),bool(int(sys.argv[3])) if len(sys.argv)>3 else False,int(sys.argv[4]) if len(sys.argv)>4 else 2)

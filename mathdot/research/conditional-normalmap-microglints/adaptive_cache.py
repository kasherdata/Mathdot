"""Fixed direction radiance cache: conditional subtexel quadrature, no hidden normals.
Same cache resolution and same actual extra shade counts for ranked vs random.
"""
from study import *
def risk_field(n,rad,L,alpha,F0):
    Hh=unit(L+np.array([0.,0.,1.],np.float32))
    h0,h1=dot_interval(n,rad,Hh);l0,l1=dot_interval(n,rad,L);v0,v1=dot_interval(n,rad,np.array([0.,0.,1.],np.float32))
    h0=np.clip(h0,0,1);h1=np.clip(h1,0,1)
    D0=alpha*alpha/(np.pi*(1-h0*h0+(h0*alpha)**2)**2)
    D1=alpha*alpha/(np.pi*(1-h1*h1+(h1*alpha)**2)**2)
    G0=.5/(2*(1-alpha)*np.maximum(v1,1e-6)+alpha*(1+np.maximum(v1,1e-6)/np.maximum(l0,1e-6)))
    G1=.5/(2*(1-alpha)*np.maximum(v0,1e-6)+alpha*(1+np.maximum(v0,1e-6)/np.maximum(l1,1e-6)))
    F=F0+(1-F0)*(1-np.dot(L,Hh))**5
    lo=ENERGY*(D0*G0)[...,None]*F;hi=ENERGY*(D1*G1)[...,None]*F
    return np.max(hi-lo,-1)
def cache_val(a,x,y,w,S):
    p=sat(a);res=box(p,(x-w/2)*S,(y-w/2)*S,(x+w/2)*S,(y+w/2)*S)/(w*S)**2;del p
    return res
def refine(src,base,ids,S,L,alpha,F0,n=2):
    # Actual finer subcell quadrature, centered on selected known normal-map cell.
    w=base.shape[1];y=(ids//w+.5)/S;x=(ids%w+.5)/S
    acc=np.zeros((len(ids),3),float)
    for dy in (np.arange(n)+.5)/n-.5:
        for dx in (np.arange(n)+.5)/n-.5:
            acc+=render_n(norm_xy(sample_xy(src,x+dx/S,y+dy/S)),L,alpha,F0)
    out=base.copy();out.reshape(-1,3)[ids]=acc/(n*n)
    return out
def adaptive_case(kind,w,frames=2):
    src=maps(kind);alpha=.012 if kind<2 else .018
    F0=np.array([.86,.48,.15] if kind<2 else [.72,.78,.87],np.float32)
    S=2;n,rad=support(src,S,False)
    prev=None
    for t in range(frames):
        L=unit(np.array([.14+.023*t,.075+.018*t,1.],np.float32));x,y=fp(t,w)
        ref,ps,_=rgb_reference(src,L,alpha,F0,x,y,w,8,False);del ps
        base=render_n(n,L,alpha,F0)
        risk=risk_field(n,rad,L,alpha,F0)
        # Additional actual 2x2 rays per selected S2 subcell, same sample count and
        # storage as randomized uniform selected subset (not same gradient read cost).
        k=int(np.ceil(risk.size*.20));ranked=np.argpartition(risk.ravel(),-k)[-k:]
        random=np.random.default_rng(551+t).choice(risk.size,k,replace=False)
        ar=refine(src,base,ranked,S,L,alpha,F0,2)
        rr=refine(src,base,random,S,L,alpha,F0,2)
        out={"uniform cache2":cache_val(base,x,y,w,S),"ranked20 cache2":cache_val(ar,x,y,w,S),"random20 cache2":cache_val(rr,x,y,w,S)}
        val,p,_=rgb_reference(src,L,alpha,F0,x,y,w,3,False);del p;out["uniform cache3"]=val
        out["reference"]=ref
        row={"kind":kind,"width":w,"frame":t,"metrics":{k2:err(v,ref) for k2,v in out.items()},
             "base_actual_shades":int(risk.size),"extra_actual_shades_each_variant":4*k,"refined_count":k,"cache_payload_RGB16F":int(risk.size*6),"support_radius_payload_F16":int(risk.size*2),"uniform3_actual_shades":9*N*N}
        if prev is not None:row["temporal"]={k2:float(np.sqrt(np.mean(((tone(v)-tone(ref))-(tone(prev[k2])-tone(prev["reference"])))**2))) for k2,v in out.items()}
        sh=Image.new("RGB",(W*2,(H+22)*2),(18,18,18));d=ImageDraw.Draw(sh)
        for j,k2 in enumerate(["uniform cache2","ranked20 cache2","random20 cache2","reference"]):
            zx=j%2*W;zy=j//2*(H+22);d.text((zx+4,zy+4),k2,fill="white");sh.paste(picture(out[k2]),(zx,zy+22))
        jpg(sh,f"adaptive-cache-kind{kind}-w{w}-frame{t}.jpg")
        print(json.dumps(row),flush=True);prev=out
if __name__=="__main__":
    adaptive_case(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 2)

"""Conditional positive distribution with exact spatial subtile counts and actual residual rays.
No dense-reference fallback in conditional sample path; same-frame fixed directional material.
"""
from study import *
def build_sub(src,K=4,nearest=False):
    n,rr=support(src,SUB,nearest);Q=TILE*SUB;C=N//TILE;B=2
    nv=n.reshape(C,Q,C,Q,3).transpose(0,2,1,3,4).reshape(C*C,Q*Q,3)
    rv=rr.reshape(C,Q,C,Q).transpose(0,2,1,3).reshape(C*C,Q*Q)
    packed=np.empty((len(nv),K),dtype=np.dtype([("xy","<f2",(2,)),("rad","<f2"),("count","<u2")]))
    counts=np.zeros((len(nv),B,B,K),np.uint16)
    for j,(v,r) in enumerate(zip(nv,rv)):
        anchors=[int(np.argmax(v@v.mean(0)))]
        for k in range(1,K):
            dist=np.min(1-v@v[anchors].T,axis=1);anchors.append(int(np.argmax(dist)))
        centers=v[anchors].copy()
        for _ in range(4):
            ids=np.argmax(v@centers.T,axis=1)
            for k in range(K):
                b=v[ids==k]
                if len(b):centers[k]=unit(b.mean(0))
        ids=np.argmax(v@centers.T,axis=1);igrid=ids.reshape(Q,Q)
        for k in range(K):
            mask=ids==k;packed["count"][j,k]=mask.sum()
            if not mask.any():
                packed["xy"][j,k]=[0,0];packed["rad"][j,k]=0;continue
            rep=norm_xy(unit(v[mask].mean(0))[:2].astype(np.float16).astype(np.float32))
            rad=float(np.max(2*np.arcsin(np.minimum(1,.5*np.linalg.norm(v[mask]-rep,axis=-1)))+r[mask]))+3e-6
            half=np.float16(rad)
            if float(half)<rad:half=np.nextafter(half,np.float16(np.inf))
            packed["xy"][j,k]=rep[:2];packed["rad"][j,k]=half
            queries=(igrid==k).reshape(B,Q//B,B,Q//B)
            counts[j,:,:,k]=queries.sum(axis=(1,3))
    assert np.all(counts.sum(-1)==(Q//2)**2)
    assert np.all(counts.sum((1,2))==packed["count"])
    return packed,counts
def responses(cluster,L,alpha,F0,tol=.005):
    pack,cnt=cluster;rep=norm_xy(pack["xy"].astype(np.float32));rad=pack["rad"].astype(np.float32)
    Hh=unit(L+np.array([0.,0.,1.],np.float32))
    h0,h1=dot_interval(rep,rad,Hh);l0,l1=dot_interval(rep,rad,L);v0,v1=dot_interval(rep,rad,np.array([0.,0.,1.],np.float32))
    bad=(l0<=0)|(v0<=0)|(h0<=0)
    h0=np.clip(h0,0,1);h1=np.clip(h1,0,1)
    D0=alpha*alpha/(np.pi*(1-h0*h0+(h0*alpha)**2)**2)
    D1=alpha*alpha/(np.pi*(1-h1*h1+(h1*alpha)**2)**2)
    G0=.5/(2*(1-alpha)*np.maximum(v1,1e-6)+alpha*(1+np.maximum(v1,1e-6)/np.maximum(l0,1e-6)))
    G1=.5/(2*(1-alpha)*np.maximum(v0,1e-6)+alpha*(1+np.maximum(v0,1e-6)/np.maximum(l1,1e-6)))
    F=F0+(1-F0)*(1-np.dot(L,Hh))**5
    weights=cnt.astype(float)/(TILE//2*SUB)**2
    def combine(q):return np.einsum("txyk,tkc->txyc",weights,q)
    mean=combine(render_n(rep,L,alpha,F0))
    lo=combine(ENERGY*(D0*G0)[...,None]*F);hi=combine(ENERGY*(D1*G1)[...,None]*F)
    invalid=np.any((cnt>0)&bad[:,None,None,:],axis=-1)
    ok=(np.max(hi-lo,-1)<=tol)&~invalid
    C=N//TILE
    def grid(a):
        if a.ndim==4:return a.reshape(C,C,2,2,3).transpose(0,2,1,3,4).reshape(C*2,C*2,3)
        return a.reshape(C,C,2,2).transpose(0,2,1,3).reshape(C*2,C*2)
    return grid(mean),grid(lo),grid(hi),grid(ok)
def actual_residual(src,L,alpha,F0,x,y,w,mean,ok,K,strict=False,nearest=False):
    st=TILE//2;C=N//st
    tx0=np.ceil((x-w/2)/st).astype(int);ty0=np.ceil((y-w/2)/st).astype(int)
    tx1=np.maximum(tx0,np.floor((x+w/2)/st).astype(int));ty1=np.maximum(ty0,np.floor((y+w/2)/st).astype(int))
    full=(tx1-tx0)*(ty1-ty0)
    accepted=box(sat(ok[...,None].astype(float)),tx0,ty0,tx1,ty1)[...,0]
    known=box(sat(mean*ok[...,None]),tx0,ty0,tx1,ty1)*(st*st)/(w*w)
    fraction=accepted*(st*st)/(w*w)
    # Number of distinct parent clusters queried, before cache. All queried full
    # subtiles share their actual parent representatives/response.
    px=np.where(tx1>tx0,(tx1-1)//2-tx0//2+1,0)
    py=np.where(ty1>ty0,(ty1-1)//2-ty0//2+1,0)
    group_cost=K*px*py
    # Strict logical shade budget64, plus metadata/sat/branch overhead not free.
    # Geometry precheck when no remaining sample budget: ordinary baseline.
    enabled=(accepted>0)&(fraction<1)
    if strict:enabled&=(group_cost<=56)
    M=np.where(enabled,(64-group_cost if strict else 64),64).astype(int)
    # For disabled pixels use ordinary direct Sobol sample; no cluster shading
    # credit claimed when runtime had to evaluate acceptance before deciding.
    known=np.where(enabled[...,None],known,0)
    fraction=np.where(enabled,fraction,0)
    cnt=np.zeros(x.shape,int);acc=np.zeros(x.shape+(3,))
    tab=qmc.Sobol(2,scramble=True,seed=581).random_base2(10)-.5
    for fx,fy in tab:
        if np.all(cnt>=M):break
        xx=x+fx*w;yy=y+fy*w
        sx=np.floor(xx/st).astype(int);sy=np.floor(yy/st).astype(int)
        inside=(sx>=tx0)&(sx<tx1)&(sy>=ty0)&(sy<ty1)&ok[sy%C,sx%C]&enabled
        m=(cnt<M)&~inside
        if m.any():
            co=render_n(norm_xy(sample_xy(src,xx[m],yy[m],nearest)),L,alpha,F0)
            acc[m]+=co;cnt[m]+=1
    if np.any(cnt!=M):raise ValueError("insufficient deterministic conditional rays")
    val=known+(1-fraction[...,None])*acc/M[...,None]
    return val,{"enabled":int(enabled.sum()),"mean_covered_fraction":float(fraction.mean()),"actual_raw_samples":int(cnt.sum()),"mean_raw":float(cnt.mean()),"modeled_uncached_group_eval_per_pixel":float(np.mean(np.where(enabled,group_cost,0))),
                "logical_group_plus_raw":float(np.mean(cnt+np.where(enabled,group_cost,0))),"note":"strict disabled path may still need metadata acceptance query; cache-aware path charges real extra group work separately"}
def sobol_direct(src,L,alpha,F0,x,y,w,nearest=False):
    val=np.zeros(x.shape+(3,))
    for fx,fy in qmc.Sobol(2,scramble=True,seed=581).random_base2(6)-.5:
        val+=render_n(norm_xy(sample_xy(src,x+fx*w,y+fy*w,nearest)),L,alpha,F0)
    return val/64
def sub_run(kind,w,nearest=False,S=8):
    src=maps(kind);alpha=.012 if kind<2 else .018;F0=np.array([.86,.48,.15] if kind<2 else [.72,.78,.87],np.float32)
    cluster=build_sub(src,4,nearest);prev=None
    for t in range(2):
        L=unit(np.array([.14+.023*t,.075+.018*t,1.],np.float32));x,y=fp(t,w)
        ref,ps,_=rgb_reference(src,L,alpha,F0,x,y,w,S,nearest)
        mean,lo,hi,ok=responses(cluster,L,alpha,F0)
        nc=N//(TILE//2);yy,xx=np.mgrid[:nc,:nc];st=TILE//2*S
        tile=box(ps,xx*st,yy*st,(xx+1)*st,(yy+1)*st)/st**2
        violation=int(np.sum((tile[ok]<lo[ok]-2e-5)|(tile[ok]>hi[ok]+2e-5)))
        del ps,tile
        ordinary=sobol_direct(src,L,alpha,F0,x,y,w,nearest)
        a,stats=actual_residual(src,L,alpha,F0,x,y,w,mean,ok,4,False,nearest)
        b,strict=actual_residual(src,L,alpha,F0,x,y,w,mean,ok,4,True,nearest)
        # metadata bytes actual encoded counts/records, raw normal source separate.
        out={"Sobol64":ordinary,"conditional64raw":a,"strict64logical":b,"reference":ref}
        row={"kind":kind,"nearest":nearest,"width":w,"frame":t,"accepted_subtiles":int(ok.sum()),"tiles":int(ok.size),"interval_violations_vs_dense_ref":violation,
             "cluster_bytes":cluster[0].nbytes,"subcount_bytes":cluster[1].nbytes,"metrics":{k:err(v,ref) for k,v in out.items()},"cache_assumed":stats,"strict":strict}
        if prev is not None:row["temporal"]={k:float(np.sqrt(np.mean(((tone(v)-tone(ref))-(tone(prev[k])-tone(prev["reference"])))**2))) for k,v in out.items()}
        sh=Image.new("RGB",(2*W,2*(H+22)),(18,18,18));d=ImageDraw.Draw(sh)
        for j,(label,v) in enumerate(out.items()):
            ox=(j%2)*W;oy=(j//2)*(H+22);d.text((ox+4,oy+4),label,fill="white");sh.paste(picture(v),(ox,oy+22))
        jpg(sh,f"sub-kind{kind}-{'nearest' if nearest else 'bilinear'}-w{w}-frame{t}.jpg")
        print(json.dumps(row),flush=True);prev=out
if __name__=="__main__":
    sub_run(int(sys.argv[1]),int(sys.argv[2]),bool(int(sys.argv[3])) if len(sys.argv)>3 else False,int(sys.argv[4]) if len(sys.argv)>4 else 8)

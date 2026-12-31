"""Cheap conservative block guards for dynamic source cache.
Coarse angular cone encloses all represented bilinear subcells. No per-cell trig.
Analytic ideal bound plus finite measured comparisons; no GPU precision certification.
"""
from dynamic import *
def coarse(n,r,B):
    S=n.shape[0];q=S//B
    v=n.reshape(q,B,q,B,3).transpose(0,2,1,3,4).astype(np.float64)
    rr=r.reshape(q,B,q,B).transpose(0,2,1,3)
    center=unit(v.mean((2,3)))
    # Angular support chord <= angular radius; conservative triangle inequality in chord metric.
    rad=np.max(np.linalg.norm(v-center[:,:,None,None,:],axis=-1)+rr,(2,3))+3e-6
    return center,rad
def upper(center,r,L,V,a):
    Hh=unit(L.astype(float)+V.astype(float))
    c=np.maximum(0,np.linalg.norm(center-Hh,axis=-1)-r)
    nv=center@V-r
    # valid if forward-facing cone and H in positive hemisphere for entire cone.
    good=(nv>.05)&(center@L-r>.05)&(center@Hh-r>.05)
    # For positive half-vector dot, sin²(theta)=c²*(1-c²/4), increasing until sqrt2.
    c=np.minimum(c,np.sqrt(2))
    D=a*a/(np.pi*(a*a+(1-a*a)*c*c*(1-c*c/4))**2)
    G=.25/(np.maximum(nv,.05)*(1-a))
    return np.where(good,ENERGY*D*G,np.inf)
def blocks(x,B,how):
    S=x.shape[0];q=S//B
    a=x.reshape(q,B,q,B)
    return np.max(a,(1,3)) if how=="max" else np.min(a,(1,3))
def runs(kind,mode):
    src=maps(kind);a=.012 if kind<2 else .018;F0=np.array([.86,.48,.15] if kind<2 else [.72,.78,.87],np.float32)
    n,r=support(src,2); S=n.shape[0]; cs={B:coarse(n,r,B) for B in [1,2,4,8,16]};old=None
    # Directed quick bound includes all colors F<=1; previous decoded half cache max.
    for t in range(5):
        L,V=pose(t,mode);lo,hi=interval(n.astype(float),r.astype(float),L.astype(float),V.astype(float),a,F0);k=int(np.ceil(.2*r.size));ids=np.argpartition((hi-lo).ravel(),-k)[-k:]
        ranked=shade(n,L,V,a,F0);ranked.reshape(-1,3)[ids]=refine(src,n,ids,L,V,a,F0);ranked=ranked.astype(np.float16).astype(np.float32)
        if old is None:old=ranked
        results={}
        for B,(center,rad) in cs.items():
            u=upper(center,rad,L,V,a);prev=blocks(old.max(-1),B,"max");real=blocks(ranked.max(-1),B,"max")
            # allow one half step at most: require max current bound < .999e to avoid a one-code overrun.
            keep=(u<=.999*.003)&(prev<=.003)
            actual=np.repeat(np.repeat(keep,B,0),B,1)
            results[str(B)]={"guard_reads":int(keep.size),"keep fraction":float(keep.mean()),"incorrect":int(np.sum(actual&(np.max(np.abs(old-ranked),axis=-1)>.003))),"upper_underestimate":int(np.sum(real>u+1e-3)),"metadata_bytes_F16_xy_radius":int(keep.size*6)}
        print(json.dumps({"kind":kind,"mode":mode,"frame":t,"blocks":results}),flush=True)
        old=ranked
if __name__=="__main__":runs(int(sys.argv[1]),sys.argv[2])

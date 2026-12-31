"""Cheaper ranking-only cone chord envelope (not a full radiance certificate)."""
from adaptive_cache import *
def cheap_rank(n,rad,L,alpha):
    Hh=unit(L+np.array([0.,0.,1.],np.float32))
    # Chord distance triangle inequality; conservative D range in ideal arithmetic.
    q=np.linalg.norm(n-Hh,axis=-1);rho=2*np.sin(rad*.5) # precompute per material, half round outward in hardware
    d0=np.maximum(0,q-rho);d1=np.minimum(np.sqrt(2.),q+rho)
    h1=np.clip(1-.5*d0*d0,0,1);h0=np.clip(1-.5*d1*d1,0,1)
    D0=alpha*alpha/(np.pi*(1-h0*h0+(h0*alpha)**2)**2)
    D1=alpha*alpha/(np.pi*(1-h1*h1+(h1*alpha)**2)**2)
    return D1-D0
def go(kind,w,frames):
    src=maps(kind);alpha=.012 if kind<2 else .018;F0=np.array([.86,.48,.15] if kind<2 else [.72,.78,.87],np.float32)
    S=2;n,rad=support(src,S,False);prev=None
    for t in range(frames):
        L=unit(np.array([.14+.023*t,.075+.018*t,1.],np.float32));x,y=fp(t,w)
        ref,ps,_=rgb_reference(src,L,alpha,F0,x,y,w,8,False);del ps
        base=render_n(n,L,alpha,F0);risk=cheap_rank(n,rad,L,alpha);full=risk_field(n,rad,L,alpha,F0)
        k=int(np.ceil(risk.size*.20));idx=np.argpartition(risk.ravel(),-k)[-k:];fullidx=np.argpartition(full.ravel(),-k)[-k:]
        overlap=len(np.intersect1d(idx,fullidx))/k
        val=cache_val(refine(src,base,idx,2,L,alpha,F0,2),x,y,w,S)
        out={"cheap":val,"reference":ref}
        r={"kind":kind,"width":w,"frame":t,"tone_error":err(val,ref),"selected_overlap_full_risk":overlap,"actual_shades":int(risk.size+4*k)}
        if prev is not None:r["temporal"]=float(np.sqrt(np.mean(((tone(val)-tone(ref))-(tone(prev["cheap"])-tone(prev["reference"])))**2)))
        print(json.dumps(r),flush=True);prev=out
if __name__=="__main__":
    go(1,24,2);go(2,16,1)

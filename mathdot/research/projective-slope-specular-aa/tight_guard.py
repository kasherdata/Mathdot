"""Tighter correlated weight bounds, same fixed refusal thresholds.
Actual high-sample geometric BRDF integration on truly same affine region only.
"""
from witness import *
def tight(t):
    n,ax,ay,r,F0,b,i,tag=shape(X,Y,t);L=light(t);hh=unit(L+V);T=unit(np.cross([0.,1.,0.],hh));B=np.cross(hh,T)
    valid=tag.copy();corners=[]
    for dx,dy in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]:
        other,_,_,_,_,_,ids,_=shape(X+dx,Y+dy,t);valid&=ids==i;corners.append(n+ax*dx+ay*dy)
    raw=np.stack(corners,-2);den=raw@hh;dmin=den.min(-1);dmax=den.max(-1)
    det=np.sum(n*np.cross(ax,ay),-1);a=r*r
    poly=np.stack((raw@T/den,raw@B/den),-1)
    m,terms=mass(poly,a)
    normhi=np.linalg.norm(raw,axis=-1).max(-1);normlo=np.linalg.norm(raw,axis=-1).min(-1)
    target=-n[...,:2]
    dx=(ay[...,1]*target[...,0]-ay[...,0]*target[...,1])/np.maximum(det,1e-20)
    dy=(-ax[...,1]*target[...,0]+ax[...,0]*target[...,1])/np.maximum(det,1e-20)
    # Exact convex quadratic minimum on box: unconstrained normal midpoint or edge optimum.
    normlo=np.where((abs(dx)<=.5)&(abs(dy)<=.5),1.,normlo)
    for A,B2 in [(ax,ay),(ay,ax)]:
        for f in [-.5,.5]:
            raw0=n+A*f
            v=np.clip(-np.sum(raw0*B2,-1)/np.maximum(np.sum(B2*B2,-1),1e-30),-.5,.5)
            normlo=np.minimum(normlo,np.linalg.norm(raw0+B2*v[...,None],axis=-1))
    lm=(raw@L).min(-1);lM=(raw@L).max(-1);vm=(raw@V).min(-1);vM=(raw@V).max(-1)
    denlo=2*(1-a)*vm+a*(1+vm/np.maximum(lM,1e-20))*normlo
    denhi=2*(1-a)*vM+a*(1+vM/np.maximum(lm,1e-20))*normhi
    wlo=.5*normlo**5/np.maximum(dmax*denhi,1e-30);whi=.5*normhi**5/np.maximum(dmin*denlo,1e-30)
    target=hh[:2]/hh[2]-n[...,:2]
    dx=(ay[...,1]*target[...,0]-ay[...,0]*target[...,1])/np.maximum(det,1e-20)
    dy=(-ax[...,1]*target[...,0]+ax[...,0]*target[...,1])/np.maximum(det,1e-20)
    inside=(abs(dx)<=.5)&(abs(dy)<=.5)
    rep=n+np.where(inside,dx,0)[...,None]*ax+np.where(inside,dy,0)[...,None]*ay
    rn=unit(rep);rl=rn@L;rv=rn@V;G=.5/np.maximum((1-a)*2*rl*rv+a*(rl+rv),1e-30)
    wrep=np.linalg.norm(rep,axis=-1)**4/np.maximum(rep@hh,1e-20)*G*rl
    F=F0+(1-F0)*(1-np.dot(L,hh))**5
    est=b+(.045*m/np.maximum(det,1e-30)*wrep)[...,None]*F
    rel=(whi-wlo)/np.maximum(wrep,1e-30)
    bound=(.045*m/np.maximum(det,1e-30)*np.maximum(abs(wrep-wlo),abs(whi-wrep)))[...,None]*F
    valid&=(dmin>.7)&(det>1e-7)&(m>=0)&(m<=1+1e-10)&(m>1e-8*terms)&(lm/normhi>.55)&(vm/normhi>.55)&(rel<.30)&np.all(np.isfinite(est),-1)
    return est,valid,bound
def actual_smooth(t,mask,npts):
    n,ax,ay,r,f,b,_,_=shape(X[mask],Y[mask],t)
    offsets=(np.arange(npts)+.5)/npts-.5
    pairs=np.array([(dx,dy) for dy in offsets for dx in offsets])
    al=r*r;L=light(t);val=np.zeros_like(b)
    # Direct high-resolution BRDF actual affine patch samples. Domain is wholly inside
    # convex disjoint authored patch, same check as main. Check independent geometry below.
    for j in range(0,len(pairs),128):
        z=pairs[j:j+128]
        nn=n[None,:,:]+z[:,0,None,None]*ax[None,:,:]+z[:,1,None,None]*ay[None,:,:]
        val+=brdf(nn,al,f,L).sum(0)
    return b+val/(npts*npts)
if __name__=="__main__":
    for t in [0,1]:
        base=ss(t,4);old,oldmask,oldb,_,_=candidate(t,base);new,newmask,newbound=tight(t)
        mask=oldmask|newmask
        ref=actual_smooth(t,mask,128);r64=actual_smooth(t,mask,64)
        # Verify actual full scene evaluation agrees at 4x4 on the union.
        full4=ss(t,4,mask);special4=actual_smooth(t,mask,4)
        d={"frame":t,"old_count":int(oldmask.sum()),"tight_count":int(newmask.sum()),"new_only":int((newmask&~oldmask).sum()),"lost":int((oldmask&~newmask).sum()),
           "geometry_check":float(np.max(abs(full4-special4))),"reference_convergence":err(ref,r64),
           "old_error":err(old[mask][oldmask[mask]],ref[oldmask[mask]]),
           "new_error":err(new[mask][newmask[mask]],ref[newmask[mask]]),
           "direct16_new":err(base[mask][newmask[mask]],ref[newmask[mask]]),
           "violations":int(np.sum(abs(new[mask][newmask[mask]]-ref[newmask[mask]])>newbound[mask][newmask[mask]]+.004))}
        if (newmask&~oldmask).any():
            q=(newmask&~oldmask)[mask];d["new_only_error"]=err(new[mask][q],ref[q]);d["base16_new_only"]=err(base[mask][q],ref[q])
        print(json.dumps(d),flush=True)

"""Independent sampling, clear/frost coverage and visible receiver comparison."""
import io,base64
from PIL import Image
import numpy as np
from model import trace,compact,gaussian,functions,snell

def visual_fields(p):
    x,y=p[...,0],p[...,1]
    # architecture-like colored pane grid, clear sharp outlines mixed with smooth gradients
    R=.18+.7*np.exp(-((x+.6)**2+(y-.1)**2)*2)
    G=.1+.6*np.exp(-((x-.55)**2+(y+.3)**2)*2)+.2*np.cos(x*2)**2
    B=.15+.65*np.exp(-((x-.2)**2+(y-.6)**2)*2)
    wood=(np.minimum(abs(np.sin(4*x)),abs(np.sin(4*y)))<.18)
    z=np.stack([R,G,B],-1)
    return np.where(wood[...,None],z*.2,z)

def checks():
    # Alternate NDF sampling with actual unbiased visible-normal density ratio.
    cfgs=[(.95,.06,.06,1.5,.15,1.,.02),(.8,.2,.2,1.5,.15,1.,.02),
          (.5,.2,.2,1.5,.15,1.,.02),(.25,.2,.2,1.5,.15,1.,.02),
          (.7,.3,.1,1.3,.5,.6,.05)]
    for i,c in enumerate(cfgs):
        P,W,_,_=trace(c,18,45+i,vndf=True)
        p,w,_,_=trace(c,18,101+i,vndf=False)
        r=W@functions(P);q=w@functions(p)
        print('alt NDF',c,'transmission mass',W.sum(),w.sum(),'field relative L2',np.linalg.norm(q-r)/np.linalg.norm(r),flush=True)
    # Exact area mixture of distinct clear/frost classes, compare single mean roughness.
    rng=np.random.default_rng(1196);pts=rng.uniform(-1,1,(64,2))
    cfg=(.8,.28,.10,1.5,.15,1.,0.)
    p,w,cen,_=trace(cfg,17,1)
    pp,ww,C,t=compact(p,w,16,5)
    # clear exact plane path
    mu,ax,ay,eta,tplate,gap,sig=cfg;wi=np.array([np.sqrt(1-mu*mu),0,mu])
    d,F1,_=snell(-wi,np.array([0.,0,1.]),1/eta);e,F2,_=snell(d,np.array([0.,0,1.]),eta)
    cw=(1-F1)*(1-F2)*np.exp(-sig*tplate/-d[2])
    exact=np.stack([w@functions(p+s) for s in pts]);approx=np.stack([ww@functions(pp+s)+.5*t for s in pts])
    clear=cw*functions(pts)
    for f in [.1,.3,.5,.75,.9]:
        true=(1-f)*clear+f*exact;mix=(1-f)*clear+f*approx
        for typ in ['alpha','perceptual-roughness']:
            scale=f if typ=='alpha' else f*f
            avg=list(cfg);avg[1]*=scale;avg[2]*=scale
            q,v,_,_=trace(tuple(avg),17,4)
            a=np.stack([v@functions(q+s) for s in pts])
            print('coverage',f,typ,'mean rough/mix relative',np.linalg.norm(a-true)/np.linalg.norm(true),np.linalg.norm(mix-true)/np.linalg.norm(true),flush=True)
    # Independent rays for displayed scene, compact test using 16 receiver taps; bound not for hard edges.
    N=72;u=(np.arange(N)+.5)/N*3-1.5;x,y=np.meshgrid(u,u);point=np.stack([x.ravel(),y.ravel()],1)
    cfg=(.8,.3,.1,1.5,.15,1.,.02)
    p,w,_,_=trace(cfg,14,5);P,W,_,_=trace(cfg,16,10)
    nc,wc,C,t=compact(p,w,16,5);ng,wg,_=gaussian(p,w,16,'cov',5)
    ref=np.empty((len(point),3))
    for i in range(0,len(point),16):
        s=point[i:i+16,None,:]+P[None,:,:]
        ref[i:i+16]=np.einsum('n,bnc->bc',W,visual_fields(s))
    def eval(q,z):return np.einsum('n,bnc->bc',z,visual_fields(point[:,None,:]+q[None,:,:]))+.5*t
    gs=eval(ng,wg);cp=eval(nc,wc)
    clear=visual_fields(point)*W.sum()
    print('visual relative compact/cov',np.linalg.norm(cp-ref)/np.linalg.norm(ref),np.linalg.norm(gs-ref)/np.linalg.norm(ref),flush=True)
    im=np.concatenate([x.reshape(N,N,3) for x in [clear,gs,ref,cp]],axis=1)
    img=Image.fromarray(np.uint8(np.clip(im**(1/2.2)*255,0,255)))
    buf=io.BytesIO();img.save(buf,format='PNG')
    b64=base64.b64encode(buf.getvalue()).decode()
    labels=['unblurred receiver','fitted Gaussian 16 taps','rough microfacet reference','positive footprint 16 taps']
    print('SVG_BEGIN')
    print('<svg xmlns="http://www.w3.org/2000/svg" width="720" height="204"><rect width="720" height="204" fill="#202020"/><image href="data:image/png;base64,'+b64+'" x="0" y="22" width="720" height="180"/>'+''.join('<text x="'+str(i*180+90)+'" y="16" fill="white" text-anchor="middle" font-size="11">'+l+'</text>' for i,l in enumerate(labels))+'</svg>')
    print('SVG_END')
if __name__=='__main__':checks()

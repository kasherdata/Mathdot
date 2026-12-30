from lookup import *
def negatives():
    rows=[]
    for mu in [0.,.5,.72,.85]:
      for ratio in [.6,.8,1.,1.25,1.6]:
        geo=ray_geo(mu,1.55,ratio=ratio)
        for jj in [0,1,3]:
            r,tt=ray_hist(geo,TAUS[jj]);candidate=exact(mu,1.55,TAUS[jj])
            for sig in [.006,.02,.08]:
                y=blur(r,sig);v=blur(candidate,sig)
                rows.append(dict(mu=mu,ratio=ratio,tau=jj,sigma=sig,tir=geo['tir'],TRT=metric(v[:,:3],y[:,:3]),R=metric(v[:,3:],y[:,3:])))
    return rows
def native_front():
    rows=[]
    for eta in [1.55]:
      for mu in [0,.5,crit_mu(eta)-.001,.85,.95]:
        for tau in [0,1,3]:
          for sig in [.006,.08]:
            y=blur(exact(mu,eta,TAUS[tau]),sig);r=y[:,:3]+y[:,3,None];mask=np.abs(PHI)<=PI/2
            # Same fit freedom, restricted to the actual visible card-facing hemisphere.
            best=None
            for rough in np.linspace(.22,1,12):
              for a in [-.7,0,.5,.85]:
                sh=native_ggx(mu,rough,a)[mask];amp=np.maximum(0,sh@r[mask]/max(np.dot(sh,sh),1e-30));v=sh[:,None]*amp
                score=np.linalg.norm(v-r[mask])
                if best is None or score<best[0]:best=(score,v)
            rows.append(dict(eta=eta,mu=mu,tau=tau,sigma=sig,metric=metric(best[1],r[mask])))
    return rows
def ref_val(y,d,w=0):
    if w==0:return interp_cols(wrap(d),PHI,y)
    c=cdf_ref(y);e=c[-1];grid=np.linspace(0,PI,N//2+1)
    def F(q):
        a=wrap(q);cy=np.floor((q+PI)/(2*PI));return e+np.sign(a)[...,None]*interp_cols(np.abs(a),grid,c)+2*cy[...,None]*e
    return (F(d+w)-F(d-w))/(2*w)
def motion():
    rows=[];cache={};eta=1.55
    T=np.linspace(0,1,81);mus=.42+.45*T;crit=crit_mu(eta)
    # Both a camera-angle sweep around fold/merge and fixed observation near glint; no ray animation/longitudinal claim.
    phis=np.stack([.15+.10*np.sin(2*PI*T),.03+.20*(1-T),np.maximum(0,caustic(mus,eta))+.006*np.cos(12*T)],axis=-1)
    for jj in [0,1]:
      for sig in [.006,.02,.08]:
        ys=[np.maximum(blur(exact(mu,eta,TAUS[jj]),sig),0) for mu in mus]
        for w in [.0,.01,.05]:
          ref=np.stack([ref_val(y,ph,w) for y,ph in zip(ys,phis)])
          for mm,am in [('uniform','chord'),('critical','chord'),('critical','aligned')]:
            de,cf,en=build_table(eta,TAUS[jj],sig,33,257,mm,am,cache);de=de.astype(np.float16);cf=cf.astype(np.float32);en=en.astype(np.float32)
            preds=[]
            for mu,ph in zip(mus,phis):
                if w==0:pred=lookup_density(de,ph,mu,eta,sig,mm,am)
                else:pred=(lookup_cdf(cf,en,ph+w,mu,eta,sig,mm,am)-lookup_cdf(cf,en,ph-w,mu,eta,sig,mm,am))/(2*w)
                preds.append(pred)
            pred=np.stack(preds);a,b=pred[:,:,:3],ref[:,:,:3]
            motion_error=float(np.sqrt(np.mean((np.diff(a,axis=0)-np.diff(b,axis=0))**2)))
            rows.append(dict(tau=jj,sigma=sig,halfwidth=w,mu_mode=mm,az_mode=am,TRT=metric(a,b),motion_error=motion_error))
    return rows
if __name__=='__main__':print(json.dumps(dict(negative=negatives(),front=native_front(),motion=motion()),separators=(',',':')))

from study import *

def monte():
  rng=np.random.default_rng(3390); count=350000; rec=[]
  for t,w,l in [(.2,.85,.4),(1,.85,1),(2,.97,.2),(4,.65,.7),(8,1,.4),(1,.65,.9)]:
    for g in [0,.55,-.55]:
      # Independent photon random walk with direction vectors; HG positive
      # scattering anisotropy measured relative to incoming direction.
      pos=np.zeros(count); dz=np.full(count,l,dtype=float); keep=np.ones(count,dtype=bool)
      scat=np.zeros(count,dtype=int); R=np.zeros(12);T=np.zeros(12); A=0;B=0
      while np.any(keep):
        idx=np.flatnonzero(keep); m=dz[idx]; nx=pos[idx]+m*rng.exponential(1,len(idx))
        low=nx<0;high=nx>t;out=low|high
        R+=np.bincount(np.minimum(11,(abs(m[low])*12).astype(int)),minlength=12)
        ballistic=high&(scat[idx]==0);B+=np.count_nonzero(ballistic)
        hs=high&~ballistic
        T+=np.bincount(np.minimum(11,(abs(m[hs])*12).astype(int)),minlength=12)
        keep[idx[out]]=False
        idx=idx[~out]; nx=nx[~out]; pos[idx]=nx
        alive=rng.random(len(idx))<w;A+=np.count_nonzero(~alive);keep[idx[~alive]]=False
        idx=idx[alive]; scat[idx]+=1
        u=rng.random(len(idx));c=2*u-1 if g==0 else (1+g*g-((1-g*g)/(1-g+2*g*u))**2)/(2*g)
        m=dz[idx]; phi=rng.random(len(idx))*2*np.pi
        dz[idx]=np.clip(m*c+np.sqrt(np.maximum(0,(1-m*m)*(1-c*c)))*np.cos(phi),-1,1)
      s=Layer(t,w,512); z,wt=roots_legendre(24)
      lo=np.arange(12)/12; hi=lo+1/12
      v=(lo[:,None]+(hi-lo)[:,None]*(z+1)/2).ravel(); ww=(wt[None,:]*(hi-lo)[:,None]/2).ravel()
      f,q=s.angular(np.full_like(v,l),v)
      RP=(2*v*f/l*ww).reshape(12,-1).sum(axis=1); TP=(2*v*q/l*ww).reshape(12,-1).sum(axis=1)
      energy=s.energy(np.array([l])); AP=energy[2][0];BP=energy[3][0]
      pred=np.r_[RP,TP,AP,BP]; obs=np.r_[R,T,A,B]/count
      rec.append(dict(t=t,w=w,l=l,g=g,pred=pred.tolist(),obs=obs.tolist(),max_abs=float(max(abs(obs-pred))),l1=float(sum(abs(obs-pred))),sumobs=float(sum(obs)),sumpred=float(sum(pred))))
  print(json.dumps(dict(photons=count*len(rec),rows=rec)))
monte()

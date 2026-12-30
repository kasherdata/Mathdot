from study import *

def temporal_and_cheap():
  acc=[0,0,0];err=[0.,0.,0.];n=0;rows=[]
  threshold=2*np.tan(np.pi/360)
  for amp in [.002,.008,.02]:
    for W in [.005,.02,.08]:
      for tau in [.001,.005,.02]:
        x,y=rng.uniform(-.3,.3,(2,4096));A,B,ga,gb,z,gz=fields(x,y,amp,.012,W,.71)
        w,p,c=weights(A,B,z,tau);base=(1-p[:,None])*ga+p[:,None]*gb
        full=base+c[:,None]*gz;act=angle(normal(base),normal(full));D=np.linalg.norm(gz,axis=1);Dmax=np.sqrt(1+(2*np.pi*(.065*2+.019*5))**2)/W
        limits=[tau*np.tanh(abs(B-A)/(4*tau))*D,np.minimum(tau,abs(B-A)/4)*D,np.minimum(tau,abs(B-A)/4)*Dmax]
        for i,b in enumerate(limits):
          g=b<=threshold;acc[i]+=int(g.sum())
          if g.any():err[i]=max(err[i],float(act[g].max()))
        n+=len(x)
  for W in [.005,.02,.08]:
    # fixed geometry, moving painted transition boundary over time
    x,y=rng.uniform(-.16,.16,(2,4096));A,B,ga,gb,z0,gz=fields(x,y,.008,.012,W,.71);prev=None;rs=[]
    for t in np.linspace(0,1,121):
      z=z0-.08*np.sin(2*np.pi*t)/W
      w,p,c=weights(A,B,z,.005);base=(1-p[:,None])*ga+p[:,None]*gb;delta=c[:,None]*gz
      exact=normal(base+delta);b=.005*np.tanh(abs(B-A)/.02)*np.linalg.norm(gz,axis=1)
      g=b<threshold
      hard=normal(base+np.where(g[:,None],0,delta))
      u=np.clip((b/threshold-.25)/.75,0,1);fade=u*u*(3-2*u)
      # tighter guard uses global bound independent of logit phase, so no switch with varying z alone.
      smooth=normal(base+fade[:,None]*delta)
      # actual bound permits phase-specific omit; hard switch when actual term exceeds angular budget.
      a=np.linalg.norm(delta,axis=1);ph=a<threshold;phasehard=normal(base+np.where(ph[:,None],0,delta))
      uf=np.clip((a/threshold-.25)/.75,0,1);ff=uf*uf*(3-2*uf);phasesmooth=normal(base+ff[:,None]*delta)
      ns=[exact,hard,smooth,phasehard,phasesmooth]
      if prev is not None:
        d=exact-prev[0]
        rs.append([float(np.sqrt(np.mean(np.sum(((v-ov)-d)**2,axis=-1)))) for v,ov in zip(ns[1:],prev[1:])])
      prev=ns
    rows.append([W,np.mean(rs,axis=0).tolist(),np.max(rs,axis=0).tolist()])
  print(json.dumps(dict(cheap=dict(total=n,accepted=acc,max_angle=err),temporal=rows)))
temporal_and_cheap()

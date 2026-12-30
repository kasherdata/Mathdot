from study import *

def texnorm(n,fmt):
    q=(n[...,:2]+1)/2
    if fmt=='u8':q=np.floor(q*255+.5)/255;epsilon=np.sqrt(2)/255
    else:q=q.astype(np.float16).astype(float);epsilon=np.sqrt(2)/2048
    xy=q*2-1;r=np.linalg.norm(xy,axis=-1)
    z=np.sqrt(np.maximum(0,1-r*r));n2=np.c_[xy,z]
    # bound based only on decoded normal and per-component quantizer.
    rm=r+epsilon;ok=rm<1
    zmin=np.sqrt(np.maximum(0,1-rm*rm))
    err=np.full_like(r,np.inf);err[ok]=epsilon/(zmin[ok]**3)
    slope=-xy/np.maximum(z[:,None],1e-20)
    return n2,slope,err,ok
def normal_test():
  rows=[]
  x,y=rng.uniform(-.4,.4,(2,20000))
  for a in [.002,.008,.02,.06,.15]:
    A,B,ga,gb,z,gz=fields(x,y,a,.006,.02,.71);w,p,c=weights(A,B,z,.005)
    g=(1-p[:,None])*ga+p[:,None]*gb+c[:,None]*gz;r=normal(g)
    for fmt in ['u8','half']:
      na,sa,ea,oka=texnorm(normal(ga),fmt);nb,sb,eb,okb=texnorm(normal(gb),fmt)
      ok=oka&okb;gn=(1-p[:,None])*sa+p[:,None]*sb+c[:,None]*gz
      out=normal(gn);act=angle(out,r)
      E=np.full_like(p,np.inf);E[ok]=(1-p[ok])*ea[ok]+p[ok]*eb[ok]
      bound=2*np.arctan(E/2)*180/np.pi
      take=ok&(bound<2)
      rows.append([a,fmt,len(x),int(ok.sum()),int(take.sum()),float(act.mean()),float(act.max()),float(np.max(act[take])) if take.any() else 0,float(np.max(act-bound)),int(np.sum((na[:,2]==0)|(nb[:,2]==0)))])
  # hard mask and mismatch negatives: identical constant no-slope materials with arbitrary height offset.
  # if offset gauges differ, the seam gradient is physically meaningless.
  z=np.linspace(-10,10,1001);W=.005;offset=.03;tau=.001
  _,p,c=weights(np.zeros_like(z),np.full_like(z,offset),z,tau)
  tilt=np.arctan(abs(c/W))*180/np.pi
  # nonlinear blend vs average: alternating subpixel rock/sand height, same zero mean.
  mm=np.array([.025,-.025]);bb=-mm
  h=soft_height(mm,bb,np.zeros(2),.001)
  negative=dict(gauge_offset=offset,gradient_artifact_degrees=float(tilt.max()),mip_mean_surface=float(h.mean()),surface_from_filtered_heights=float(soft_height(mm.mean(),bb.mean(),0,.001)),mismatch_note='Gauge offsets and normal maps must be physically aligned; nonlinear height selection and filtering do not commute.')
  negative['pure_endpoint_example']=dict(z=-16,delta_over_tau=32,base_weight=float(expit(-16)),posterior_weight=float(expit(16)),height_above_A_in_tau_units=float(np.logaddexp(0,16)-np.logaddexp(0,-16)))
  print(json.dumps(dict(rows=rows,negative=negative)))
normal_test()

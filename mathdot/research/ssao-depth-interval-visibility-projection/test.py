import numpy as np, json
np.seterr(all='ignore')
rng=np.random.default_rng(3027906)
PAT=np.array([[.78488064,.56661671,1.5],[.26022232,-.29575172,1.5],[.10459357,.08372527,1.11],[-.682868,.04963045,1.09],[-.13570161,-.64190155,1.25],[-.26193795,-.08205118,.67],[-.61177456,.66664219,.71],[.43675563,.25119025,.61],[.07884444,.86618668,.64],[-.12790935,-.29869005,.60],[-.04031125,.02413622,.60],[.16201244,-.52851415,.79]])
def nrm(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
def obs(d,n,R):
    L=np.linalg.norm(d,axis=-1)
    x=np.divide(np.sum(d*n[:,None,:],axis=-1),L,out=np.zeros_like(L),where=L>0)
    return np.maximum(0,x-.06)*np.maximum(0,1-(L/R[:,None])**2)
def halo(dz,R,quality):
    if quality==0:return np.ones_like(dz)
    return .4+.6*np.clip(2-np.maximum(0,-dz)/R[:,None],0,1)
def fade(z):return np.clip(1+(50-z)/250,0,1)
def shade(o,f):return np.clip(1-np.minimum(2*o,.98)*f,0,1)**1.5
def edges(z,nei):
    v=nei-z[:,None];s=v+v[:,[1,0,3,2]]
    return np.clip(1.3-np.minimum(abs(v),abs(s))/(z[:,None]*.04),0,1)
def edgefade(e):
    return np.clip(1-np.clip((1-e[:,0]-e[:,1])*.35,0,1)-np.clip((1-e[:,2]-e[:,3])*.35,0,1),0,1)
def norm(a):return np.linalg.norm(a,axis=-1)
def qhalf(z):return z.astype(np.float16).astype(np.float64)
def eb_exact(z):
    x=z.astype(np.float16)
    hi=np.nextafter(x,np.float16(np.inf),dtype=np.float16).astype(np.float64)
    lo=np.nextafter(x,np.float16(-np.inf),dtype=np.float16).astype(np.float64)
    return .5*np.maximum(hi-z,z-lo)
def eb_fast(z):return np.maximum(z*2**-11,2**-25)
def get_pos(ray,z,projection):
    if projection=='ortho':
        p=np.broadcast_to(ray,np.broadcast_shapes(ray.shape,z.shape+(3,))).copy()
        p[...,2]=z;return p
    return ray*z[...,None]
def get_deriv(ray,projection):
    if projection=='ortho':
        p=np.zeros_like(ray);p[...,2]=1;return p
    return ray
def intervals(delta,dc,ds,ec,es,n,R,kind):
    # Same sample positions, fixed effective radius. Conservative exact-arithmetic interval reference.
    # Directional dot uncertainty, triangle length bound, and explicit 0-distance ambiguity.
    v=np.sum(delta*n[:,None,:],axis=-1)
    ed=np.abs(np.sum(ds*n[:,None,:],axis=-1))*es+np.abs(np.sum(dc*n,axis=-1))[:,None]*ec[:,None]
    el=norm(ds)*es+norm(dc)[:,None]*ec[:,None]
    if kind=='fp_margin':
        # Conservative empirical extra margin for the straightforward FP32 d, not a formal native certificate.
        extra=16*np.finfo(np.float32).eps*(norm(delta)+np.maximum(ec[:,None],es)*2048)
        ed+=extra;el+=extra
    L=norm(delta);lo=np.maximum(0,L-el);hi=L+el
    # positive numerator required, negative simply yields zero because horizon >=0
    lower_ratio=np.divide(np.maximum(v-ed,0),hi,out=np.zeros_like(v),where=hi>0)
    upper_ratio=np.divide(np.maximum(v+ed,0),lo,out=np.ones_like(v),where=lo>0)
    lower=np.maximum(0,np.minimum(lower_ratio,1)-.06)*np.maximum(0,1-(hi/R[:,None])**2)
    upper=np.maximum(0,np.minimum(upper_ratio,1)-.06)*np.maximum(0,1-(lo/R[:,None])**2)
    return lower,upper
def tight_interval(zc,zs,ec,es,ray,rayS,n,R,projection):
    # Angle extremum reduces to 1D ratio in perspective or depth difference in orthographic.
    zl=zc-ec;zh=zc+ec;sl=zs-es;sh=zs+es
    A=get_deriv(rayS,projection)
    if projection=='perspective':
        B=rayS-ray[:,None,:]
        ulo=(sl-zh[:,None])/zh[:,None]
        uhi=(sh-zl[:,None])/zl[:,None]
    else:
        B=rayS-ray[:,None,:];B[...,2]=0
        ulo=sl-zh[:,None];uhi=sh-zl[:,None]
    a=np.sum(A*n[:,None,:],axis=-1);b=np.sum(B*n[:,None,:],axis=-1)
    c=np.sum(A*A,axis=-1);d=np.sum(A*B,axis=-1);e=np.sum(B*B,axis=-1)
    slope=a*d-b*c;intercept=a*e-b*d
    ur=-np.divide(intercept,slope,out=np.zeros_like(slope),where=slope!=0)
    ur=np.clip(ur,ulo,uhi)
    def angle(u):
        V=A*u[...,None]+B
        L=norm(V)
        return np.divide(np.sum(V*n[:,None,:],axis=-1),L,out=np.zeros_like(L),where=L>0)
    f0=angle(ulo);f1=angle(uhi);fr=angle(ur)
    amin=np.minimum(np.minimum(f0,f1),fr);amax=np.maximum(np.maximum(f0,f1),fr)
    # Degenerate zero-distance possibility (same sampling ray) explicitly ambiguous.
    deg=e==0
    amin=np.where(deg,-1,amin);amax=np.where(deg,1,amax)
    if projection=='ortho':
        # Fixed transverse displacement; interval absolute depth difference.
        abmin=np.where((ulo<=0)&(uhi>=0),0,np.minimum(abs(ulo),abs(uhi)))
        abmax=np.maximum(abs(ulo),abs(uhi))
        lmin=np.sqrt(e+abmin**2);lmax=np.sqrt(e+abmax**2)
    else:
        # Positive z intervals and distinct rays: convex norm maximum at 4 corners.
        # Distance minimum either at a rectangle edge or at the common origin (excluded by positive depths);
        # for parallel rays, same-ray uncertainty remains degenerate and guard refuses.
        C=ray[:,None,:]
        Rs=rayS
        dd=np.sum(C*Rs,axis=-1);rr=np.sum(Rs*Rs,axis=-1);cc=np.sum(C*C,axis=-1)
        def length(zc_,zs_):return norm(Rs*zs_[...,None]-C*zc_[...,None])
        zL=zl[:,None];zH=zh[:,None]
        lmax=np.maximum.reduce([length(zL,sl),length(zL,sh),length(zH,sl),length(zH,sh)])
        lmin=np.minimum.reduce([length(zL,np.clip(zL*dd/rr,sl,sh)),length(zH,np.clip(zH*dd/rr,sl,sh)),
                                length(np.clip(sl*dd/cc,zL,zH),sl),length(np.clip(sh*dd/cc,zL,zH),sh)])
    # Deliberately leave small numerical slack in float64 witness; native FP32 outward certification still needed.
    lo=np.maximum(0,np.minimum(1,amin-1e-12)-.06)*np.maximum(0,1-((lmax+1e-12)/R[:,None])**2)
    hi=np.maximum(0,np.minimum(1,amax+1e-12)-.06)*np.maximum(0,1-(np.maximum(0,lmin-1e-12)/R[:,None])**2)
    return lo,hi
rows={};checks={'tap_interval_violations':0,'tight_tap_violations':0,'tight_visibility_violations':0,'project_worse':0,'tight_project_worse':0,'project_quantized_worse':0,'visibility_interval_violations':0,'fast_radius_underbounds':0,'depth_error_bound_violations':0,'guard_violations':0,'tap_count':0,'pixel_count':0,'degenerate_taps':0,'outside_refused_pixels':0,'plane_nonzero_reference':0}
def append(group,method,vis,ref,plane,guard=None,lower=None,upper=None):
    a=rows.setdefault(group,{}).setdefault(method,{'err':[],'signed':[],'false_dark':[],'guard':[],'width':[]})
    a['err'].extend(abs(vis-ref).tolist());a['signed'].extend((vis-ref).tolist())
    if plane:a['false_dark'].extend(np.maximum(0,ref-vis).tolist())
    if guard is not None:a['guard'].extend(guard.tolist())
    if lower is not None:a['width'].extend((upper-lower).tolist())
for projection in ['perspective','ortho']:
 for quality in [0,1]:
  for zcenter in [.5,2,10,25,50,100,200,300]:
   for h,w in [(720,1280),(1080,1920),(2160,3840)]:
    for family in ['flat','sloped','contact','microcontact','large_step','mixed']:
      N=48
      tan_y=np.tan(np.deg2rad(65/2));tan_x=tan_y*w/h
      if projection=='ortho':tan_y=10.;tan_x=tan_y*w/h
      # random location well inside screen, exact same center and tap rays in every method
      uv=rng.uniform(.25,.75,(N,2))
      ray=np.stack([(uv[:,0]*2-1)*tan_x,(1-uv[:,1]*2)*tan_y,np.ones(N)],axis=-1)
      if family=='flat':n=np.repeat([[0.,0.,-1.]],N,axis=0)
      else:n=nrm(np.column_stack([rng.uniform(-.65,.65,N),rng.uniform(-.65,.65,N),-np.ones(N)]))
      center_z=np.full(N,zcenter)+rng.uniform(-.001,.001,N)*zcenter
      P=get_pos(ray,center_z,projection)
      # AO normal represented on native RGB8 and decoded/normalized; geometry uses original normal.
      ne=nrm(np.round((n*.5+.5)*255)/255*2-1)
      Rbase=10**rng.uniform(-.6,.4,N)
      # source quality0 low (not very-low), 1 medium; quality0 near-limit *1.5.
      zq=qhalf(center_z.astype(np.float32).astype(np.float64))
      Pq=get_pos(ray,zq,projection)
      radnear=Rbase*1.2*(1.5 if quality==0 else 1.)/tan_y
      R=Rbase*(np.clip(norm(Pq)/radnear,0,1)*.8+.2)
      # 2 full pixels per deinterleaved texel, same full-size nearest raw LOD0 path
      pixdx=4*tan_x/w*(zq if projection=='perspective' else np.ones(N))
      pixdy=-4*tan_y/h*(zq if projection=='perspective' else np.ones(N))
      lookup=.85*R/pixdx
      if quality>=1:
          lookup*=np.minimum(1,10*np.min(np.minimum(uv,1-uv),axis=1)+.6)
      npat=3 if quality==0 else 5
      a=rng.uniform(0,2*np.pi,N);co=np.cos(a);si=np.sin(a);pat=PAT[:npat,:2]
      off=np.stack([co[:,None]*pat[:,0]-si[:,None]*pat[:,1],si[:,None]*pat[:,0]+co[:,None]*pat[:,1]],axis=-1)
      off=np.rint(off*lookup[:,None,None]);off=np.concatenate([off,-off],axis=1)
      weight=np.tile(PAT[:npat,2],2)
      neigh=np.array([[-1.,0.],[1.,0.],[0.,-1.],[0.,1.]])
      offall=np.concatenate([off,np.broadcast_to(neigh,(N,4,2))],axis=1)
      suv=uv[:,None,:]+offall*np.array([2/w,2/h])
      sr=np.stack([(suv[...,0]*2-1)*tan_x,(1-suv[...,1]*2)*tan_y,np.ones(suv.shape[:2])],axis=-1)
      ndotP=np.sum(n*P,axis=1)
      # candidate scope refuses off-screen taps/mirrored sampling, back-facing/grazing plane rays, near clip
      if projection=='perspective':
          den=np.sum(sr*n[:,None,:],axis=-1)
          zs=ndotP[:,None]/den
      else:
          den=n[:,2:3]
          zs=(ndotP[:,None]-np.sum(sr[...,:2]*n[:,None,:2],axis=-1))/den
      # parallel foreground displaced toward plane's camera-facing normal, in selected ray region (never center)
      direction=nrm(rng.normal(size=(N,2)))
      signed=np.sum(offall*direction[:,None,:],axis=-1)
      active=signed>np.maximum(.25,lookup[:,None]*rng.uniform(.05,.35,(N,1)))
      if family in ['flat','sloped']:height=np.zeros(N)
      elif family=='contact':height=R*rng.uniform(.1,.5,N)
      elif family=='microcontact':height=R*rng.uniform(.002,.04,N)
      elif family=='large_step':height=R*rng.uniform(.8,2,N)
      else:height=R*rng.uniform(.02,1.3,N);active &= rng.random(active.shape)>.35
      zs+=active*height[:,None]/den
      finite=np.all(np.isfinite(zs)&(zs>.05)&(zs<60000),axis=1)&np.all((suv>=0)&(suv<=1),axis=(1,2))
      checks['outside_refused_pixels']+=int(np.sum(~finite))
      if not finite.any():continue
      # reference is pre-storage float32 linear depth, not exact raw hardware projection
      zc=center_z.astype(np.float32).astype(np.float64)[finite];zt=zs.astype(np.float32).astype(np.float64)[finite]
      ray=ray[finite];sr=sr[finite];R=R[finite];Rbase=Rbase[finite];ne=ne[finite];zq=zq[finite];Pq=Pq[finite];pixdx=pixdx[finite];pixdy=pixdy[finite]
      zt=zt.astype(np.float64);zsq=qhalf(zt)
      P0=get_pos(ray,zc,projection);H0=get_pos(sr,zt,projection);Hq=get_pos(sr,zsq,projection)
      k=2*npat;zs0=zt[:,:k];zsh=zsq[:,:k];H0=H0[:,:k];Hq=Hq[:,:k]
      rayS=sr[:,:k];dc=get_deriv(ray,projection);ds=get_deriv(rayS,projection)
      # legacy ancillary detail + depth edge and fade remain frozen; source detail approximate positions, not physical ground truth
      if quality:
          ed=edges(zq,zsq[:,k:])
          dxy=np.stack([np.column_stack([-pixdx,np.zeros(len(zq))]),np.column_stack([pixdx,np.zeros(len(zq))]),np.column_stack([np.zeros(len(zq)),-pixdy]),np.column_stack([np.zeros(len(zq)),pixdy])],axis=1)
          norm_dir=np.column_stack([Pq[:,:2]/Pq[:,2,None],np.ones(len(Pq))])
          deta=np.concatenate([dxy,np.zeros((*dxy.shape[:2],1))],axis=-1)+norm_dir[:,None,:]*(zsq[:,k:]-.99*zq[:,None])[...,None]
          detail=.5*np.sum(obs(deta,ne,R/2)*ed,axis=1)
          F=fade(.99*zq)*edgefade(ed)
      else:detail=np.zeros(len(zq));F=fade(.99*zq)
      D0=H0-P0[:,None,:];Dq=Hq-Pq[:,None,:];Dlegacy=Hq-.99*Pq[:,None,:]
      Dref_bias=H0-.99*P0[:,None,:]
      Dsmall=Hq-(1-2**-10)*Pq[:,None,:]
      def aggregate(d):
          o=np.sum(obs(d,ne,R)*weight,axis=1)+detail
          den=np.sum(halo(d[...,2],Rbase,quality)*weight,axis=1)
          return shade(o/den,F)
      ref=aggregate(D0);legacy=aggregate(Dlegacy)
      # strong ordinary F32 unbiased position arithmetic, same pre-storage values.
      d32=(get_pos(rayS.astype(np.float32),zs0.astype(np.float32),projection)-get_pos(ray.astype(np.float32),zc.astype(np.float32),projection)[:,None,:]).astype(np.float64)
      d16_32=(Hq.astype(np.float32)-Pq[:,None,:].astype(np.float32)).astype(np.float64)
      # stable relative form, same half samples, representable projection; eliminates subtraction of large x/y
      if projection=='perspective':
          dstable=(rayS.astype(np.float32)*(zsh.astype(np.float32)-zq.astype(np.float32)[:,None])[...,None]+(rayS.astype(np.float32)-ray[:,None,:].astype(np.float32))*zq.astype(np.float32)[:,None,None]).astype(np.float64)
      else:dstable=d16_32
      ec=eb_fast(zq);es=eb_fast(zsh);ecx=eb_exact(zq);esx=eb_exact(zsh)
      checks['fast_radius_underbounds']+=int(np.sum(ec<ecx)+np.sum(es<esx))
      checks['depth_error_bound_violations']+=int(np.sum(abs(zc-zq)>ec)+np.sum(abs(zs0-zsh)>es))
      obs0=obs(D0,ne,R)
      lo,hi=intervals(Dq,dc,ds,ec,es,ne,R,'exact')
      lex,hex=intervals(Dq,dc,ds,ecx,esx,ne,R,'exact')
      checks['tap_interval_violations']+=int(np.sum((obs0<lo-1e-12)|(obs0>hi+1e-12)))
      tlo,thi=tight_interval(zq,zsh,ec,es,ray,rayS,ne,R,projection)
      checks['tight_tap_violations']+=int(np.sum((obs0<tlo-1e-10)|(obs0>thi+1e-10)))
      checks['degenerate_taps']+=int(np.sum(norm(D0)==0))
      # halo denominator monotonic; tap with positive falloff necessarily halo=1 (R_eff<=R_base)
      ezz=es+ec[:,None]
      dwmin=halo(Dq[...,2]-ezz,Rbase,quality);dwmax=halo(Dq[...,2]+ezz,Rbase,quality)
      hmin=np.sum(dwmin*weight,axis=1);hmax=np.sum(dwmax*weight,axis=1)
      Olo=(np.sum(lo*weight,axis=1)+detail)/hmax;Ohi=(np.sum(hi*weight,axis=1)+detail)/hmin
      Vlo=shade(Ohi,F);Vhi=shade(Olo,F)
      checks['visibility_interval_violations']+=int(np.sum((ref<Vlo-1e-12)|(ref>Vhi+1e-12)))
      # lower obscurance yields conservative brighter visibility. Midpoint only admitted for <= .01 full visibility width,
      # fallback existing production value; no guarantee for fallback.
      nondeg=np.all(np.any(off[finite]!=0,axis=-1),axis=1)
      guard=(Vhi-Vlo<=.01)&nondeg
      candidate=np.where(guard,(Vhi+Vlo)/2,legacy)
      proj=np.where(nondeg,np.clip(legacy,Vlo,Vhi),legacy)
      tOlo=(np.sum(tlo*weight,axis=1)+detail)/hmax;tOhi=(np.sum(thi*weight,axis=1)+detail)/hmin
      tVlo=shade(tOhi,F);tVhi=shade(tOlo,F)
      checks['tight_visibility_violations']+=int(np.sum((ref<tVlo-1e-10)|(ref>tVhi+1e-10)))
      tproj=np.where(nondeg,np.clip(legacy,tVlo,tVhi),legacy)
      tguard=(tVhi-tVlo<=.01)&nondeg
      tmid=np.where(tguard,(tVhi+tVlo)/2,legacy)
      checks['project_worse']+=int(np.sum(abs(proj-ref)>abs(legacy-ref)+1e-12))
      checks['tight_project_worse']+=int(np.sum(abs(tproj-ref)>abs(legacy-ref)+1e-10))
      checks['project_quantized_worse']+=int(np.sum(abs(np.rint(255*tproj)-np.rint(255*ref))>abs(np.rint(255*legacy)-np.rint(255*ref))))
      qref=np.rint(255*ref)/255;qlegacy=np.rint(255*legacy)/255;qtproj=np.rint(255*tproj)/255

      checks['guard_violations']+=int(np.sum(guard & (abs(candidate-ref)>.005+1e-12)))
      # quality0 full fade guard: actual legacy fade uses biased z; independent unbiased reference uses pre-storage z.
      # interval for fade combines positive monotonic obscurance and decreasing fade(depth).
      if quality==0:
          Oref=np.sum(obs0*weight,axis=1)/np.sum(weight)
          ref_full=shade(Oref,fade(zc))
          full_lo=shade(Ohi,fade(zq-ec));full_hi=shade(Olo,fade(zq+ec))
          checks['visibility_interval_violations']+=int(np.sum((ref_full<full_lo-1e-12)|(ref_full>full_hi+1e-12)))
          fullguard=(full_hi-full_lo<=.01)&nondeg
          fullcand=np.where(fullguard,(full_hi+full_lo)/2,legacy)
          fullproj=np.where(nondeg,np.clip(legacy,full_lo,full_hi),legacy)
          tfull_lo=shade(tOhi,fade(zq-ec));tfull_hi=shade(tOlo,fade(zq+ec))
          tfullproj=np.where(nondeg,np.clip(legacy,tfull_lo,tfull_hi),legacy)
          checks['tight_visibility_violations']+=int(np.sum((ref_full<tfull_lo-1e-10)|(ref_full>tfull_hi+1e-10)))
          checks['tight_project_worse']+=int(np.sum(abs(tfullproj-ref_full)>abs(legacy-ref_full)+1e-10))

          checks['guard_violations']+=int(np.sum(fullguard & (abs(fullcand-ref_full)>.005+1e-12)))
      checks['tap_count']+=int(obs0.size);checks['pixel_count']+=len(ref)
      plane=family in ['flat','sloped']
      if plane:checks['plane_nonzero_reference']+=int(np.sum(ref<.9999))
      groups=['all',projection,'q'+str(quality),family,'z'+str(zcenter)]
      for group in groups:
          for method,v in [('legacy16',legacy),('legacy32',aggregate(Dref_bias)),('raw16',aggregate(Dq)),('raw16_direct32',aggregate(d16_32)),('raw16_stable32',aggregate(dstable)),('raw32',aggregate(d32)),('small_bias16',aggregate(Dsmall)),('lower_interval',Vhi),('midpoint_all',(Vhi+Vlo)/2),('guard_midpoint',candidate),('project_interval',proj),('tight_project',tproj),('tight_midpoint',tmid)]:
              append(group,method,v,ref,plane,guard if method=='guard_midpoint' else (tguard if method=='tight_midpoint' else (proj!=legacy if method=='project_interval' else (tproj!=legacy if method=='tight_project' else None))), (Vlo if method in ('lower_interval','guard_midpoint','project_interval') else (tVlo if method in ('tight_midpoint','tight_project') else None)),(Vhi if method in ('lower_interval','guard_midpoint','project_interval') else (tVhi if method in ('tight_midpoint','tight_project') else None)))
      append('unorm8_all','legacy',qlegacy,qref,plane)
      append('unorm8_all','tight_project',qtproj,qref,plane)
      if quality==0:
          for group in ['q0_full_fade','q0_full_fade_'+family]:
              append(group,'legacy16',legacy,ref_full,plane)
              append(group,'guard_midpoint',fullcand,ref_full,plane,fullguard,full_lo,full_hi)
              append(group,'project_interval',fullproj,ref_full,plane,fullproj!=legacy,full_lo,full_hi)
              append(group,'tight_project',tfullproj,ref_full,plane,tfullproj!=legacy,tfull_lo,tfull_hi)
def stats(a):
    a=np.asarray(a)
    if not len(a):return {}
    return {'n':len(a),'mean':float(np.mean(a)),'p95':float(np.quantile(a,.95)),'max':float(np.max(a))}
# Adversarial interval witness independent of authored scene family, random depth combinations and exact corners.
adv={}
for projection in ['perspective','ortho']:
    N=16000
    ray=np.column_stack([rng.uniform(-1.5,1.5,N),rng.uniform(-1,1,N),np.ones(N)])
    rayS=ray[:,None,:].copy();rayS[...,:2]+=rng.uniform(-1,1,(N,1,2))*10**rng.uniform(-7,-.2,(N,1,1))
    zq=qhalf(10**rng.uniform(-1,3,N));zsq=qhalf(zq[:,None]*(1+rng.uniform(-.2,.2,(N,1))))
    ec=eb_fast(zq);es=eb_fast(zsq)
    n=nrm(rng.normal(size=(N,3)));R=10**rng.uniform(-4,2,N)
    tlo,thi=tight_interval(zq,zsq,ec,es,ray,rayS,n,R,projection)
    violations=0;maxexcess=0
    trials=[(-1,-1),(-1,1),(1,-1),(1,1)]+[(rng.uniform(-1,1,N),rng.uniform(-1,1,N)) for _ in range(8)]
    for x,y in trials:
        zz=zq+ec*x;ss=zsq+es*np.asarray(y).reshape(-1,1)
        actual=obs(get_pos(rayS,ss,projection)-get_pos(ray,zz,projection)[:,None,:],n,R)
        ex=np.maximum(tlo-actual,actual-thi)
        violations+=int(np.sum(ex>1e-10));maxexcess=max(maxexcess,float(ex.max()))
    adv[projection]={'checks':N*len(trials),'violations':violations,'maximum_positive_excess':maxexcess}
out={'checks':checks,'adversarial':adv,'groups':{}}
for g,ms in rows.items():
 out['groups'][g]={}
 for m,v in ms.items():
    out['groups'][g][m]={'error':stats(v['err']),'signed_mean':float(np.mean(v['signed'])),'plane_false_dark':stats(v['false_dark']),'guard_fraction':float(np.mean(v['guard'])) if v['guard'] else None,'visibility_interval_width':stats(v['width'])}
print(json.dumps(out,indent=2,allow_nan=False))
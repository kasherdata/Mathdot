from lookup import *
def fine_suite():
    rng=np.random.default_rng(83);rows=[]
    for pi,p in enumerate(PROFILES):
        mu=MU_MIN+(1-MU_MIN)*rng.random(1000)**1.5;d=rng.uniform(0,DMAX,1000);ref=airy(p,mu,d)
        for na,nx in [(33,1025),(65,513),(65,1025)]:
          for mode in ['thickness','optical']:
            tab=table_point(p,na,nx,mode).astype(np.float16);v=point_lookup(p,tab,mu,d,mode)
            rows.append(dict(profile=pi,size=[na,nx],mode=mode,metric=metric(v,ref)))
    return rows
def temporal_suite():
    rows=[]
    for pi in [2,3,5,6]:
      p=PROFILES[pi];mu=np.array([.22,.61,.87]);d_base=np.array([280.,510.,760.])
      # Linear film ramp in the image, translated across one pixel in 65 frames.
      for half_d in [30.,100.,180.]:
        phase=np.linspace(-1,1,65)
        mm=np.broadcast_to(mu[:,None],(3,65)).reshape(-1);dd=(d_base[:,None]+half_d*phase[None,:]).reshape(-1)
        tau=optical_tau(p,mm,dd);half=optical_tau(p,mm,np.full_like(dd,half_d))
        ref=box_reference(p,mm,tau,half,96).reshape(3,65,3)
        raw,a,g,dc=dense_tables(p,33,4097);raw=raw[:,::8].astype(np.float16);g=g[:,::8].astype(np.float16);dc=dc.astype(np.float16)
        point=bilinear(raw,mm,tau/(2*p[1]*DMAX)).reshape(3,65,3)
        filtered=lookup_average(p,g,mm,tau,half,'residual',dc).reshape(3,65,3)
        def temporal(x):
          e=np.diff(x,axis=1)-np.diff(ref,axis=1)
          return float(np.sqrt(np.mean(e*e)))
        rows.append(dict(profile=pi,half_d=half_d,point=metric(point,ref),filtered=metric(filtered,ref),motion_error_point=temporal(point),motion_error_filtered=temporal(filtered)))
    return rows
if __name__=='__main__':print(json.dumps(dict(fine=fine_suite(),temporal=temporal_suite()),separators=(',',':')))

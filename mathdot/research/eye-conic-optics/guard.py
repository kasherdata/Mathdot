from probe import *
def guarded(g,a):
    R,Q,Rp,Qp,h,z,cap,ri,nc,na=g
    th=np.deg2rad(a);V=np.array([np.sin(th),0,np.cos(th)]);U=np.array([np.cos(th),0,-np.sin(th)]);B=np.array([0,1,0])
    yy,xx=np.meshgrid(np.linspace(-7,7,N),np.linspace(-7,7,N),indexing='ij')
    o=xx[...,None]*U+yy[...,None]*B+V*32.;d=np.broadcast_to(-V,o.shape)
    p,n,v=hitquad(o,d,R,Q,0.,cap);dc,vc=refract(d,n,1,nc)
    # Bound posterior crossing domain WITHOUT finding its root.
    # The posterior sag decreases monotonically in radius. At its lowest cap z,
    # the ray must be below the chart if both endpoints of that segment stay in cap.
    zmin=sag(np.array(cap*cap),Rp,Qp)[0]-h
    valid=v&vc&(dc[...,2]<-1e-8)
    t=np.divide(zmin-p[...,2],dc[...,2],out=np.zeros_like(p[...,2]),where=valid)
    end=p+np.maximum(t,0)[...,None]*dc
    r0=np.linalg.norm(p[...,:2],axis=-1);r1=np.linalg.norm(end[...,:2],axis=-1)
    rmax=np.maximum(r0,r1)
    localz=sag(rmax*rmax,Rp,Qp)[0]-h
    pz=sag(r0*r0,Rp,Qp)[0]-h
    tilt=np.arccos(np.clip(-dc[...,2],-1,1))
    nt=np.arctan2(rmax,np.sqrt(np.maximum(Rp*Rp-(1+Qp)*rmax*rmax,0)))
    crit=np.arcsin(min(1,na/nc))
    return valid&(t>0)&(p[...,2]>pz+1e-7)&(rmax<cap-1e-5)&(localz>-z+1e-5)&(tilt+nt<crit-1e-6)
if __name__=='__main__':
    rows=[]
    for j,g in enumerate(EYES):
      for a in [0,15,30,45,60,70]:
        e=eye(g,a);gate=guarded(g,a)
        target=e['valid_ref']&(np.linalg.norm(e['ref'],axis=-1)<=e['iris_r'])
        exact=e['valid_exact'];valid=e['valid_one']
        gate &= valid
        e['hybrid']=np.where(gate[...,None],e['one'],e['exact']);e['valid_hybrid']=np.where(gate,valid,exact)
        rows.append(dict(g=j,a=a,accepted=int(np.sum(gate&target)),all_gate=int(np.sum(gate)),gate_invalid_domain=int(np.sum(gate&~e['valid_ref'])),result=report(e,'hybrid')))
    print(json.dumps(rows,separators=(',',':')))

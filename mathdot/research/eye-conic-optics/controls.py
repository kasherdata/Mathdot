from probe import *
def hit32(o,d,R,Q,apex,cap):
    o=o.astype(np.float32);d=d.astype(np.float32);R,Q,apex,cap=map(np.float32,(R,Q,apex,cap))
    v=o.copy();v[...,2]-=apex;m=np.array([1,1,1+Q],dtype=np.float32)
    a=dot(d,d*m);b=2*dot(v,d*m)+2*R*d[...,2];c=dot(v,v*m)+2*R*v[...,2]
    disc=b*b-4*a*c;k=-.5*(b+np.copysign(np.sqrt(np.maximum(disc,0)),b))
    t1=k/a;t2=np.divide(c,k,out=np.full_like(c,np.inf),where=np.abs(k)>1e-12);t=np.minimum(np.where(t1>1e-6,t1,np.inf),np.where(t2>1e-6,t2,np.inf))
    valid=(disc>=0)&np.isfinite(t);p=o+np.where(valid,t,0)[...,None]*d
    n=(p-np.array([0,0,apex],dtype=np.float32))*m+np.array([0,0,R],dtype=np.float32); n=n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),np.float32(1e-30))
    valid&=(p[...,2]>=apex-R/(1+Q))&(np.linalg.norm(p[...,:2],axis=-1)<=cap)&(dot(d,n)<-1e-6)
    return p,n,valid
def refr32(d,n,n1,n2):
    eta=np.float32(n1/n2);cos=-dot(d,n);k=1-eta*eta*(1-cos*cos)
    out=eta*d+(eta*cos-np.sqrt(np.maximum(k,0)))[...,None]*n
    return out/np.maximum(np.linalg.norm(out,axis=-1,keepdims=True),np.float32(1e-30)),(k>=0)&(cos>0)
def calc32(g,angle):
    R,Q,Rp,Qp,h,z,cap,ri,nc,na=g
    th=np.deg2rad(angle);V=np.array([np.sin(th),0,np.cos(th)],dtype=np.float32);U=np.array([np.cos(th),0,-np.sin(th)],dtype=np.float32);B=np.array([0,1,0],dtype=np.float32)
    yy,xx=np.meshgrid(np.linspace(-7,7,N,dtype=np.float32),np.linspace(-7,7,N,dtype=np.float32),indexing='ij')
    o=xx[...,None]*U+yy[...,None]*B+V*np.float32(32);d=np.broadcast_to(-V,o.shape)
    p,n,v=hit32(o,d,R,Q,0,cap);dc,vc=refr32(d,n,1,nc);q,m,w=hit32(p,dc,Rp,Qp,-h,cap);dq,wv=refr32(dc,m,nc,na);out,eiv=iris(q,dq,np.float32(z))
    assert p.dtype==np.float32 and dq.dtype==np.float32 and out.dtype==np.float32
    return out,v&vc&w&wv&eiv
def controls():
    data=[]
    for j,g in enumerate(EYES):
      for a in [0,15,30,45,60,70]:
        e=eye(g,a);out,valid=calc32(g,a);e['fp32']=out;e['valid_fp32']=valid
        data.append(dict(g=j,a=a,domain_difference=int(np.sum(valid!=e['valid_ref'])),result=report(e,'fp32')))
    sanity=[]
    for case,nc,na in [('no_index_change',1,1),('equal_internal',1.336,1.336)]:
      g=(*EYES[0][:-2],nc,na)
      for a in [0,30,60]:
        e=eye(g,a);sanity.append(dict(case=case,angle=a,modes={m:report(e,m) for m in ['un','one','exact']}))
    return dict(fp32=data,sanity=sanity)
if __name__=='__main__': print(json.dumps(controls(),separators=(',',':')))

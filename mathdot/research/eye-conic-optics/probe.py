import numpy as np,json
N=65
def norm(x):
    return x / np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-300)
def dot(a,b): return np.sum(a*b,axis=-1)
def hitquad(o,d,R,Q,apex,cap):
    # Stable quadratic solve. Coordinates in mm; o,d may be arrays.
    q=o.copy();q[...,2]-=apex
    m=np.array([1,1,1+Q]);a=dot(d,d*m);b=2*dot(q,d*m)+2*R*d[...,2];c=dot(q,q*m)+2*R*q[...,2]
    discriminant=b*b-4*a*c;v=discriminant>=0
    sd=np.sqrt(np.maximum(discriminant,0))
    k=-.5*(b+np.copysign(sd,b));t1=k/a;t2=np.divide(c,k,out=np.full_like(c,np.inf),where=np.abs(k)>1e-15)
    t=np.minimum(np.where(t1>1e-8,t1,np.inf),np.where(t2>1e-8,t2,np.inf))
    valid=v&np.isfinite(t)
    p=o+np.where(valid,t,0)[...,None]*d
    n=norm((p-np.array([0.,0.,apex]))*m+np.array([0.,0.,R]))
    valid=valid&(p[...,2]>=apex-R/(1+Q))&(np.linalg.norm(p[...,:2],axis=-1)<=cap)&(dot(d,n)<-1e-8)
    return p,n,valid
def sag(r2,R,Q):
    disc=R*R-(1+Q)*r2
    return -r2/(R+np.sqrt(np.maximum(disc,0))),disc>=0
def hitref(o,d,R,Q,apex,cap,max_t):
    # Independent reference: bracket the first crossing of explicit sag graph with 256 uniform steps; bisection.
    # Deliberately never uses discriminant/roots of ray intersection.
    def fun(t):
        p=o+t[...,None]*d;rr=dot(p[...,:2],p[...,:2]);z,v=sag(rr,R,Q)
        return p[...,2]-apex-z, v
    T=np.zeros(o.shape[:-1]);prev,okp=fun(T);found=np.zeros_like(prev,dtype=bool);lo=T.copy();hi=T.copy()
    for st in range(1,257):
        t=T+max_t*st/256
        fn,ok=fun(t)
        crossed=(~found)&ok&okp&(prev>=0)&(fn<=0)
        lo=np.where(crossed,t-max_t/256,lo);hi=np.where(crossed,t,hi);found|=crossed
        prev=fn;okp=ok
    for _ in range(56):
        m=(lo+hi)*.5;fn,valid=fun(m);lo=np.where(fn>0,m,lo);hi=np.where(fn>0,hi,m)
    p=o+((lo+hi)*.5)[...,None]*d
    # Explicit derivative from sag graph, independent of implicit-gradient construction.
    rr=dot(p[...,:2],p[...,:2]);den=np.sqrt(np.maximum(R*R-(1+Q)*rr,1e-300))
    n=norm(np.stack([p[...,0]/den,p[...,1]/den,np.ones_like(den)],axis=-1))
    found=found&(dot(d,n)<-1e-8)&(rr<=cap*cap)
    return p,n,found
def refract(d,n,n1,n2):
    cosi=-dot(d,n);eta=n1/n2;k=1-eta*eta*(1-cosi*cosi)
    out=eta*d+(eta*cosi-np.sqrt(np.maximum(k,0)))[...,None]*n
    return norm(out),(k>=0)&(cosi>0)
def refract_ref(d,n,n1,n2):
    # Independent direction via tangent basis and Snell angle.
    ca=np.clip(-dot(d,n),-1,1);t=d+ca[...,None]*n;tlen=np.linalg.norm(t,axis=-1);sa=(n1/n2)*tlen
    tb=np.divide(t,tlen[...,None],out=np.zeros_like(t),where=tlen[...,None]>1e-13)
    ang=np.arcsin(np.clip(sa,0,1));out=tb*np.sin(ang)[...,None]-n*np.cos(ang)[...,None]
    return norm(out),(sa<=1)&(ca>0)
def iris(p,d,z):
    with np.errstate(divide='ignore',invalid='ignore'):
        t=(-z-p[...,2])/d[...,2]
        out=p[...,:2]+t[...,None]*d[...,:2]
    return out,(t>0)&(d[...,2]<-1e-8)
def eye(g,angle,screen_k=None):
    R,Q,Rp,Qp,h,z,cap,ri,nc,na=g
    th=np.deg2rad(angle);V=np.array([np.sin(th),0,np.cos(th)]);U=np.array([np.cos(th),0,-np.sin(th)]);B=np.array([0,1,0])
    yy,xx=np.meshgrid(np.linspace(-7,7,N),np.linspace(-7,7,N),indexing='ij')
    o=xx[...,None]*U+yy[...,None]*B+V*32.;d=np.broadcast_to(-V,o.shape)
    p,n,v=hitquad(o,d,R,Q,0.,cap)
    pr,nr,vr=hitref(o,d,R,Q,0.,cap,50.)
    dr,dvr=refract_ref(d,nr,1,nc)
    qr,mr,wr=hitref(pr,dr,Rp,Qp,-h,cap,16.)
    dqr,wvr=refract_ref(dr,mr,nc,na);ref,irv=iris(qr,dqr,z)
    valid_ref=vr&dvr&wr&wvr&irv
    dc,vc=refract(d,n,1,nc);q,m,w=hitquad(p,dc,Rp,Qp,-h,cap);dq,wv=refract(dc,m,nc,na);exact,eiv=iris(q,dq,z)
    valid_exact=v&vc&w&wv&eiv
    one_dir,ov=refract(d,n,1,na);one,oiv=iris(p,one_dir,z);valid_one=v&ov&oiv
    un,uv=iris(o,d,z);valid_un=v&uv
    mdir=(dot(n,U)[...,None]*U+dot(n,B)[...,None]*B)
    # Equivalent screen offset measured in image-plane millimetres, not a native GPU implementation.
    # Compute displacement resulting from unit image offset.
    shifted,sv=iris(o-mdir,d,z);delta=shifted-un
    data=dict(ref=ref,exact=exact,one=one,un=un,delta=delta,valid_ref=valid_ref,valid_exact=valid_exact,valid_one=valid_one,valid_un=valid_un,front=v,iris_r=ri,xx=xx,yy=yy)
    if screen_k is not None:data['screen']=un+screen_k*delta;data['valid_screen']=valid_un&sv
    return data
def report(e,mode):
    # Common oracle-visible iris rays: coordinate error; pupil-class/pattern error; missed candidate rays reported separately.
    r=np.linalg.norm(e['ref'],axis=-1);target=e['valid_ref']&(r<=e['iris_r'])
    overlap=target&e['valid_'+mode];diff=np.linalg.norm(e[mode]-e['ref'],axis=-1);err=diff[overlap]
    pupil=2.1; cand_r=np.linalg.norm(e[mode],axis=-1)
    class_mis=overlap&((r<=pupil)!=(cand_r<=pupil)); limbal_mis=overlap&(cand_r>e['iris_r'])
    return dict(target=int(np.sum(target)),overlap=int(np.sum(overlap)),miss=int(np.sum(target&~overlap)),rms=float(np.sqrt(np.mean(err**2))) if len(err) else None,max=float(np.max(err)) if len(err) else None,pupil_mis=int(np.sum(class_mis)),limbal_mis=int(np.sum(limbal_mis)),candidate_iris_only=int(np.sum((~target)&e['valid_'+mode]&(cand_r<=e['iris_r'])&e['valid_ref'])),out_of_domain_iris=int(np.sum((~e['valid_ref'])&e['valid_'+mode]&(cand_r<=e['iris_r']))))
EYES=[
(7.8,-.2,6.5,-.15,.55,3.1,5.8,5.6,1.376,1.336),
(7.5,-.35,6.3,-.25,.48,2.6,5.5,5.3,1.376,1.336),
(8.5,-.1,7.1,-.05,.65,3.8,6.1,5.8,1.376,1.336),
(7.8,0,6.5,0,.55,3.1,5.8,5.6,1.376,1.336),
(7.8,-.45,6.5,-.30,.65,3.5,5.8,5.6,1.39,1.34)]
def train():
    a=b=0.
    for theta in [0,20]:
        e=eye(EYES[0],theta);mask=e['valid_ref']&(np.linalg.norm(e['ref'],axis=-1)<=e['iris_r'])&e['valid_un']
        x=e['delta'][mask];y=e['ref'][mask]-e['un'][mask];a+=float(np.sum(x*y));b+=float(np.sum(x*x))
    return a/b
if __name__=='__main__':
    k=train();rows=[]
    for j,g in enumerate(EYES):
      for a in [0,15,30,45,60,70]:
        e=eye(g,a,k);rows.append(dict(geometry=j,angle=a,exact_domain_difference=int(np.sum(e['valid_ref']!=e['valid_exact'])),methods={m:report(e,m) for m in ['un','screen','one','exact']}))
    print(json.dumps(dict(screen_k=k,geometries=EYES,rows=rows),separators=(',',':')))

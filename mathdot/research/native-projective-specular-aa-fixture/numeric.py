"""Separate-rounded FP32-shaped shader arithmetic, actual analytic patch quadrature.
Not native GPU/FMA/GLSL driver execution; no outward FP32 certificate.
"""
import numpy as np,json
from numpy.polynomial.legendre import leggauss
rng=np.random.default_rng(99271)
def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-18)
def data():
    N=2048;ang=rng.uniform(-np.pi,np.pi,N);ca=np.cos(ang);sa=np.sin(ang)
    c1=.075+.024*(.5+.5*np.sin(3*ang));c2=.125+.036*(.5+.5*np.cos(5*ang))
    A=c1*ca*ca+c2*sa*sa;B=(c1-c2)*ca*sa;C=c1*sa*sa+c2*ca*ca
    rx=rng.choice([4.8,4.9,5.4],N);ry=rng.choice([3.7,3.9,4.1],N)
    theta=rng.uniform(-np.pi,np.pi,N);rho=np.sqrt(rng.uniform(0,1,N))
    # Extra near edge controls. All actual eligibility still checks four corners.
    rho[-256:]=rng.uniform(.88,1.08,256)
    local=np.column_stack((rx*rho*np.cos(theta),ry*rho*np.sin(theta)))
    p=np.column_stack((ca*local[:,0]-sa*local[:,1],sa*local[:,0]+ca*local[:,1]))
    tilt=np.column_stack((.035*np.cos(3*ang),.041*np.sin(5*ang)))
    curve=np.column_stack((A,B,C));f0=np.tile([.87,.49,.13],(N,1));f0[::3]=[.73,.84,.93]
    r=.065+.04*(.5+.5*np.sin(7*ang))
    L=unit(np.column_stack((rng.uniform(.17,.29,N),rng.uniform(.005,.235,N),np.ones(N))))
    pos=np.column_stack((rng.uniform(-75,75,N)*.005,rng.uniform(-75,75,N)*.005,-100+rng.uniform(.02,.05,N)))
    # Explicit incompatible metadata rows, plus actual point locations near ellipse.
    tag=np.ones(N,bool);tag[-128:]=False
    return tuple(np.asarray(x,dtype=np.float32) for x in [curve,p,tilt,f0,r,L,pos,rx,ry,ca,sa])+ (tag,)
def evaluate(data,dtype):
    cv,p,t,F0,r,L,pos,rx,ry,ca,sa,tag=data;cv,p,t,F0,r,L,pos,rx,ry,ca,sa=[x.astype(dtype) for x in [cv,p,t,F0,r,L,pos,rx,ry,ca,sa]]
    a=r*r
    nx=np.column_stack((cv[:,0],cv[:,1],np.zeros(len(r),dtype=dtype)))
    ny=np.column_stack((cv[:,1],cv[:,2],np.zeros(len(r),dtype=dtype)))
    n=nx*p[:,0,None]+ny*p[:,1,None]+np.column_stack((t,np.ones(len(r),dtype=dtype)))
    V=unit(-pos);H=unit(L+V);T=unit(np.cross(np.tile(np.array([0.,1.,0.],dtype=dtype),(len(r),1)),H));B=np.cross(H,T)
    xy=np.array([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]],dtype=dtype)
    raw=n[:,None,:]+nx[:,None,:]*xy[None,:,0,None]+ny[:,None,:]*xy[None,:,1,None]
    pp=p[:,None,:]+xy[None,:,:]
    q=((pp[...,0]*ca[:,None]+pp[...,1]*sa[:,None])/rx[:,None])**2+((-pp[...,0]*sa[:,None]+pp[...,1]*ca[:,None])/ry[:,None])**2
    eligible=tag&(np.max(q,1)<(np.cos(np.pi/64)-.00025)**2)
    det=np.sum(n*np.cross(nx,ny),-1)
    d=np.sum(raw*H[:,None,:],-1);dmin=d.min(-1);dmax=d.max(-1)
    poly=np.stack((np.sum(raw*T[:,None,:],-1)/d,np.sum(raw*B[:,None,:],-1)/d),-1)
    normhi=np.linalg.norm(raw,axis=-1).max(-1);normlo=np.linalg.norm(raw,axis=-1).min(-1)
    target=-n[:,:2]
    dx=(ny[:,1]*target[:,0]-ny[:,0]*target[:,1])/det
    dy=(-nx[:,1]*target[:,0]+nx[:,0]*target[:,1])/det
    normlo=np.where((abs(dx)<=.5)&(abs(dy)<=.5),dtype(1),normlo)
    for A,B2 in [(nx,ny),(ny,nx)]:
        for e in [-.5,.5]:
            z=n+A*dtype(e);q2=np.clip(-np.sum(z*B2,-1)/np.maximum(np.sum(B2*B2,-1),dtype(1e-8)),-.5,.5)
            normlo=np.minimum(normlo,np.linalg.norm(z+B2*q2[:,None],axis=-1))
    lm=np.min(np.sum(raw*L[:,None,:],-1),-1);lM=np.max(np.sum(raw*L[:,None,:],-1),-1)
    vm=np.min(np.sum(raw*V[:,None,:],-1),-1);vM=np.max(np.sum(raw*V[:,None,:],-1),-1)
    # conservative actual viewport camera delta, analytic slope gradient cap1.2.
    deltaP=dtype(.005*.707106782*np.sqrt(1+1.2**2))
    dv=deltaP/np.maximum(np.linalg.norm(pos,axis=-1)-deltaP,dtype(1e-8))
    dh=dv/np.maximum(np.linalg.norm(L+V,axis=-1)-dv,dtype(1e-8));dang=2*np.arcsin(np.clip(.5*dh,0,1))
    dlog=2*(1-a*a)*dang/a
    vm-=normhi*dv;vM+=normhi*dv
    denlo=2*(1-a)*vm+a*(1+vm/np.maximum(lM,dtype(1e-8)))*normlo
    denhi=2*(1-a)*vM+a*(1+vM/np.maximum(lm,dtype(1e-8)))*normhi
    wlo=.5*normlo**5/np.maximum(dmax*denhi,dtype(1e-8));whi=.5*normhi**5/np.maximum(dmin*denlo,dtype(1e-8))
    target=H[:,:2]/np.maximum(H[:,2,None],dtype(1e-8))-n[:,:2]
    dx=(ny[:,1]*target[:,0]-ny[:,0]*target[:,1])/det
    dy=(-nx[:,1]*target[:,0]+nx[:,0]*target[:,1])/det
    inside=(abs(dx)<=.5)&(abs(dy)<=.5)
    rep=n+np.where(inside,dx,0)[:,None]*nx+np.where(inside,dy,0)[:,None]*ny
    rn=unit(rep);rl=np.sum(rn*L,-1);rv=np.sum(rn*V,-1)
    gg=.5/np.maximum((1-a)*2*rl*rv+a*(rl+rv),dtype(1e-8))
    wr=np.linalg.norm(rep,axis=-1)**4/np.maximum(np.sum(rep*H,-1),dtype(1e-8))*gg*rl
    mass=np.zeros(len(r),dtype=dtype);terms=mass.copy()
    for i in range(4):
        aa=poly[:,i,:];bb=poly[:,(i+1)%4,:]
        edge=bb-aa;ell=np.linalg.norm(edge,axis=-1);q2=edge/np.maximum(ell[:,None],dtype(1e-8))
        no=np.stack((q2[:,1],-q2[:,0]),-1);h=np.sum(aa*no,-1);t0=np.sum(aa*q2,-1);t1=t0+ell;z=np.sqrt(a*a+h*h)
        term=h/(dtype(2*np.pi)*z)*np.arctan2(ell*z,z*z+t0*t1)
        mass+=term;terms+=abs(term)
    F=F0+(1-F0)*(1-np.clip(np.sum(L*H,-1),0,1))[:,None]**5
    df=5*(1-F0)*dh[:,None]
    coeff=dtype(.045)*mass/np.maximum(det,dtype(1e-8))
    est=coeff[:,None]*wr[:,None]*F
    lo=coeff[:,None]*wlo[:,None]*np.exp(-dlog)[:,None]*np.maximum(0,F-df)
    hi=coeff[:,None]*whi[:,None]*np.exp(dlog)[:,None]*np.minimum(1,F+df)
    b=np.maximum(abs(est-lo),abs(hi-est))
    valid=eligible&(det>1e-7)&(a>=.003)&(a<=.02)&(dmin>.7)&(lm/normhi>.55)&(vm/normhi>.55)&(dlog<.20)&(mass>1e-3*terms)&(mass>0)&(mass<=1.00001)&((whi-wlo)/np.maximum(wr,dtype(1e-8))<.30)&(np.max((hi-lo)/np.maximum(est,dtype(1e-8)),-1)<.60)&(np.min(est,-1)>=0)&(np.max(est,-1)<65500)&(np.max(b,-1)<65500)
    return valid,est,b,mass,eligible
def reference(data,mask,k):
    cv,p,t,F0,r,L,pos,rx,ry,ca,sa=[x[mask].astype(float) for x in data[:-1]]
    q,w=leggauss(k);q*=.5;w*=.5
    xy=np.array([(x,y) for y in q for x in q]);weight=np.outer(w,w).ravel()
    acc=np.zeros((len(r),3));A,B,C=cv.T
    def height(x,y):return -.005*(.5*(A*x*x+2*B*x*y+C*y*y)+t[:,0]*x+t[:,1]*y)
    h0=height(p[:,0],p[:,1])
    for j in range(0,len(xy),128):
        z=xy[j:j+128]
        x=p[:,0,None]+z[:,0][None,:];y=p[:,1,None]+z[:,1][None,:]
        raw=np.stack((A[:,None]*x+B[:,None]*y+t[:,0,None],B[:,None]*x+C[:,None]*y+t[:,1,None],np.ones_like(x)),-1)
        dz=-.005*(.5*(A[:,None]*x*x+2*B[:,None]*x*y+C[:,None]*y*y)+t[:,0,None]*x+t[:,1,None]*y)-h0[:,None]
        point=pos[:,None,:]+np.stack((np.broadcast_to(.005*z[:,0],x.shape),np.broadcast_to(.005*z[:,1],y.shape),dz),-1)
        V=unit(-point);H=unit(L[:,None,:]+V);N=unit(raw);al=(r*r)[:,None]
        nl=np.clip(np.sum(N*L[:,None,:],-1),0,1);nv=np.clip(np.sum(N*V,-1),0,1)
        nh=np.clip(np.sum(N*H,-1),0,1);lh=np.clip(np.sum(L[:,None,:]*H,-1),0,1)
        D=al*al/(np.pi*(1-nh*nh+(nh*al)**2)**2)
        G=.5/((1-al)*2*nl*nv+al*(nl+nv))
        F=F0[:,None,:]+(1-F0[:,None,:])*(1-lh)[...,None]**5
        col=.045*(nl*D*G)[...,None]*F
        acc+=np.sum(col*weight[j:j+len(z)][None,:,None],1)
    return acc
if __name__=="__main__":
    d=data()
    v32,e32,b32,m32,eligible=evaluate(d,np.float32)
    v64,e64,b64,m64,_=evaluate(d,np.float64)
    both=v32&v64
    ref=reference(d,v32,128);ref64=reference(d,v32,64)
    diff=abs(e32[v32]-ref)
    rec={"cases":len(v32),"source_eligible":int(eligible.sum()),"fp32_admitted":int(v32.sum()),"fp64_admitted":int(v64.sum()),"gate_disagree":int(np.sum(v32!=v64)),
         "unsupported_admitted":int(np.sum(v32&~d[-1])),"outside_authored_admitted":int(np.sum(v32&~eligible)),
         "fp32_est_relative_max":float(np.max(abs(e32[both]-e64[both])/(1+abs(e64[both])))),
         "fp32_mass_absolute_max":float(np.max(abs(m32[both]-m64[both]))),"reference64_128_max_hdr":float(np.max(abs(ref-ref64))),
         "actual_hdr_error_max":float(diff.max()),"actual_tone_rms":float(np.sqrt(np.mean((e32[v32]/(1+e32[v32])-ref/(1+ref))**2))),
         "observed_bound_excess_no_slack":int(np.sum(diff>b32[v32])),"observed_bound_excess_reference_delta_plus_005":int(np.sum(diff>b32[v32]+abs(ref-ref64)+.005))}
    print(json.dumps(rec,indent=2))

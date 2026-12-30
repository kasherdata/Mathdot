import numpy as np, json, base64, io
from scipy.special import roots_legendre
from scipy.integrate import quad
from PIL import Image, ImageDraw
PI=np.pi
rng=np.random.default_rng(12129)
def fres(mu, ni, nt):
    mu=np.asarray(mu,dtype=float)
    c2=1-(ni/nt)**2*(1-mu*mu)
    ct=np.sqrt(np.maximum(c2,0))
    rs=(ni*mu-nt*ct)/np.maximum(ni*mu+nt*ct,1e-30)
    rp=(nt*mu-ni*ct)/np.maximum(nt*mu+ni*ct,1e-30)
    return np.where(c2<=0,1,(rs*rs+rp*rp)/2)
def t(mu,n,tau):
    mu=np.asarray(mu)
    mut=np.sqrt(1-(1-mu*mu)/n**2)
    return (1-fres(mu,1,n))*np.exp(-tau/mut)
def return_fraction(n,tau,order=192):
    # endpoint splitting & x^2 change of variables above critical angle
    z,w=roots_legendre(order); u=(z+1)/2; w=w/2
    c=np.sqrt(1-1/n**2)
    lo=c*u; hi=c+(1-c)*u*u
    fun=lambda m:2*m*fres(m,n,1)*np.exp(-2*tau/np.maximum(m,1e-30))
    return np.dot(w,fun(lo)*c+fun(hi)*2*(1-c)*u)
def ref(n,tau,rho,l,v):
    b=return_fraction(n,tau,512)
    return rho*t(l,n,tau)*t(v,n,tau)/(n*n*(1-rho*b))
def lut(n,tau,rho,l,v,k,half=True):
    # linearly sampled positive table p(mu); offline return scalar, one reciprocal folded in
    x=np.linspace(0,1,k); y=t(x,n,tau)
    if half: y=y.astype(np.float16).astype(float)
    g=rho/(n*n*(1-rho*return_fraction(n,tau)))
    if half: g=float(np.float32(g))
    lq=np.interp(l,x,y); vq=np.interp(v,x,y)
    return g*lq*vq
def schlick(mu,f0): return f0+(1-f0)*(1-mu)**5
def fit_scale(a,b): return np.dot(a,b)/np.dot(a,a)
# all comparisons report f*pi, not specular delta. Strong baseline uses a free fitted
# albedo per material/optical depth; exact same fitted value held out for light directions.
def directions(count):
    l=rng.uniform(.001,1,count); v=rng.uniform(.001,1,count); az=rng.uniform(0,2*PI,count)
    lh=np.sqrt((1+np.clip(l*v+np.sqrt(1-l*l)*np.sqrt(1-v*v)*np.cos(az),-1,1))/2)
    return l,v,lh
def baselines(n,l,v,lh):
    f0=((n-1)/(n+1))**2
    return [1-schlick(lh,.04),1-schlick(lh,f0),(1-schlick(l,f0))*(1-schlick(v,f0)),(1-fres(l,1,n))*(1-fres(v,1,n))]
def metric(a,b): return [float(np.linalg.norm(a-b)/max(1e-20,np.linalg.norm(b))),float(np.max(np.abs(a-b)))]
def run():
    l,v,h=directions(1024); l2,v2,h2=directions(4096)
    rec=[]
    for n in [1.29,1.333,1.4,1.46,1.5,1.65]:
      for tau in [0,.015,.05,.15,.35,.8,1.5]:
       for rho in [.035,.15,.4,.72,.92,.995]:
        r=ref(n,tau,rho,l,v); q=ref(n,tau,rho,l2,v2)
        a=baselines(n,l,v,h); b=baselines(n,l2,v2,h2)
        scales=[fit_scale(x,r) for x in a]
        metrics=[metric(s*x,q) for s,x in zip(scales,b)]
        metrics+= [metric(lut(n,tau,rho,l2,v2,k),q) for k in [17,33,65,129]]
        # independent scalar adaptive integral and explicit iteration
        c=np.sqrt(1-1/n**2)
        fun=lambda m:2*m*float(fres(m,n,1))*np.exp(-2*tau/max(m,1e-30))
        qb=quad(fun,0,c,epsabs=1e-12)[0]+quad(fun,c,1,epsabs=1e-12)[0]
        b0=return_fraction(n,tau)
        tail=(rho*qb)**150
        series=sum((rho*qb)**i for i in range(150))
        seriesq=rho*t(l2,n,tau)*t(v2,n,tau)*series/(n*n)
        # directional hemispherical energy: diffuse + exact specular
        o,w=roots_legendre(192); o=(o+1)/2;w=w/2
        et=np.dot(w,2*o*t(o,n,tau))
        e=fres(l2,1,n)+rho*t(l2,n,tau)*et/(n*n*(1-rho*b0))
        rec.append([n,tau,rho,metrics,abs(qb-b0),float(np.max(np.abs(seriesq-q))),float(tail),float(e.max()),float(e.min()),float(np.max(np.abs(fres(l2,1,n)+rho*t(l2,n,tau)*et/(n*n*(1-rho*b0))-1)))])
    m=np.asarray([x[3] for x in rec])
    print(json.dumps(dict(cases=len(rec),queries=len(rec)*len(l2),methods=['stock-fit-half-angle','correct-ior-half-angle-fit','two-sided-schlick-fit','two-sided-exact-fresnel-fit','lut17','lut33','lut65','lut129'],means=m.mean(axis=0).tolist(),maxima=m.max(axis=0).tolist(),max_quad=max(x[4] for x in rec),max_series=max(x[5] for x in rec),max_tail=max(x[6] for x in rec),max_energy=max(x[7] for x in rec),worst_clean_conservation=max(x[9] for x in rec if x[1]==0 and x[2]==.995), data=[[x[0],x[1],x[2],*[round(v[0],7) for v in x[3]]] for x in rec])))
if __name__=='__main__': run()

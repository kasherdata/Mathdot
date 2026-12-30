import numpy as np,json,io,base64
from scipy.special import expit,logsumexp
from PIL import Image,ImageDraw
rng=np.random.default_rng(291229)
def fields(x,y,a,off,W,phase):
    # physically authored heights in meters; analytic slopes in common local x,y tangent axes.
    f=2*np.pi
    ax=f*7*x+phase;ay=f*5*y
    bx=f*19*x-.4*phase;by=f*17*y
    cx=f*13*x+.7*phase;cy=f*11*y
    A=a*(.68*np.sin(ax)*np.cos(ay)+.28*np.sin(cx+cy))
    ga=np.stack([a*(.68*f*7*np.cos(ax)*np.cos(ay)+.28*f*13*np.cos(cx+cy)),a*(-.68*f*5*np.sin(ax)*np.sin(ay)+.28*f*11*np.cos(cx+cy))],-1)
    B=off+a*(.20*np.sin(bx)*np.cos(by)+.08*np.cos(f*4*x+f*6*y))
    gb=np.stack([a*(.20*f*19*np.cos(bx)*np.cos(by)-.08*f*4*np.sin(f*4*x+f*6*y)),a*(-.20*f*17*np.sin(bx)*np.sin(by)-.08*f*6*np.sin(f*4*x+f*6*y))],-1)
    z=(x-.065*np.sin(f*2*y)-.019*np.sin(f*5*y+phase))/W
    gz=np.stack([np.ones_like(x)/W,(-.065*f*2*np.cos(f*2*y)-.019*f*5*np.cos(f*5*y+phase))/W],-1)
    return A,B,ga,gb,z,gz
def soft_height(A,B,z,tau):
    # independent logaddexp reference; stable for wide logits.
    return A+tau*(np.logaddexp(0,z+(B-A)/tau)-np.logaddexp(0,z))
def weights(A,B,z,tau):
    d=(B-A)/tau; w=expit(z);p=expit(z+d)
    return w,p,tau*(p-w)
def stable_weights(A,B,z,tau,dtype=np.float32):
    z=np.asarray(z,dtype=dtype);dh=np.asarray(B-A,dtype=dtype);T=dtype(tau);d=dh/T
    # robust sigmoid pair without subtracting each other, including near-unity.
    e=np.exp(-abs(z)); w=np.where(z>=0,1/(1+e),e/(1+e)); v=np.where(z>=0,e/(1+e),1/(1+e))
    t=abs(d);f=np.exp(-t)
    # p and q positive, denominator stable for practical z,d; use logistic of z+d for extreme.
    den=np.where(d>=0,w+v*f,v+w*f)
    den0=np.maximum(den,np.finfo(dtype).tiny)
    p=np.where(d>=0,w/den0,w*f/den0);q=np.where(d>=0,v*f/den0,v/den0)
    # stable posterior pair for opposing extreme z, d: direct sigmoid sums, no products underflow
    ez=np.exp(-abs(z+d));p=np.where(z+d>=0,1/(1+ez),ez/(1+ez));q=np.where(z+d>=0,ez/(1+ez),1/(1+ez))
    # small d protects tau*(p-w), using exprel local polynomial; for practical non-small d use direct difference,
    # but difference from opposite sigmoid complements chosen by sign reduces near-unity cancellation.
    ts=np.minimum(t,dtype(.05));phi=1-ts/2+ts*ts/6-ts*ts*ts/24+ts**4/120
    small=abs(d)<.05
    csmall=dh*w*v*phi/den0
    diff=np.where(z>0,v-q,p-w)
    coef=np.where(small,csmall,T*diff)
    return w,p,q,coef
def normal(g):
    n=np.concatenate((-g,np.ones(g.shape[:-1]+(1,))),-1)
    return n/np.linalg.norm(n,axis=-1,keepdims=True)
def xy_mix(a,b,p):
    xy=(1-p[...,None])*a[...,:2]+p[...,None]*b[...,:2]
    z=np.sqrt(np.maximum(0,1-np.sum(xy*xy,axis=-1)))
    return np.concatenate((xy,z[...,None]),-1)
def nlerp(a,b,p):
    d=(1-p[...,None])*a+p[...,None]*b
    return d/np.linalg.norm(d,axis=-1,keepdims=True)
def angle(a,b):
    return np.arctan2(np.linalg.norm(np.cross(a,b),axis=-1),np.sum(a*b,axis=-1))*180/np.pi
def met(n,r,light):
    an=angle(n,r); dl=np.maximum(0,np.sum(n*light,axis=-1))-np.maximum(0,np.sum(r*light,axis=-1))
    return [float(an.mean()),float(np.sqrt(np.mean(an*an))),float(an.max()),float(np.sqrt(np.mean(dl*dl))),float(abs(dl).max())]
def grad_ref(x,y,a,off,W,tau,ph,linear=False):
    eps=1.e-7
    def f(x,y):
       A,B,ga,gb,z,gz=fields(x,y,a,off,W,ph)
       if linear:return A+expit(z)*(B-A)
       return soft_height(A,B,z,tau)
    return np.stack([(f(x+eps,y)-f(x-eps,y))/(2*eps),(f(x,y+eps)-f(x,y-eps))/(2*eps)],-1)
def study():
    rec=[]
    for a in [.002,.008,.02]:
      for off in [0,.012,-.012]:
       for W in [.005,.02,.08]:
        for tau in [.001,.005,.02]:
         ph=.71
         y=rng.uniform(-.5,.5,4096);mx=.065*np.sin(2*np.pi*2*y)+.019*np.sin(2*np.pi*5*y+ph);x=mx+rng.uniform(-6,6,len(y))*W
         A,B,ga,gb,z,gz=fields(x,y,a,off,W,ph);w,p,c=weights(A,B,z,tau)
         baseA=normal(ga);baseB=normal(gb)
         g0=(1-p[:,None])*ga+p[:,None]*gb;g=g0+c[:,None]*gz
         ref=normal(grad_ref(x,y,a,off,W,tau,ph));rl=normal(grad_ref(x,y,a,off,W,tau,ph,linear=True))
         nl=normal((1-w[:,None])*ga+w[:,None]*gb+((B-A)*w*(1-w))[:,None]*gz)
         light=np.array([.5,-.7,.51]);light/=np.linalg.norm(light)
         bound=tau*np.tanh(abs(B-A)/(4*tau))*np.linalg.norm(gz,axis=1)
         guard=2*np.arctan(bound/2)<np.pi/180
         nh=normal(np.where(guard[:,None],g0,g))
         _,pf,qf,cf=stable_weights(A,B,z,tau)
         gf=qf[:,None]*ga.astype(np.float32)+pf[:,None]*gb.astype(np.float32)+cf[:,None]*gz.astype(np.float32)
         vals=[xy_mix(baseA,baseB,w),xy_mix(baseA,baseB,p),nlerp(baseA,baseB,p),normal(g0),normal(g),nh,normal(gf)]
         linear=[met(xy_mix(baseA,baseB,w),rl,light),met(normal((1-w[:,None])*ga+w[:,None]*gb),rl,light),met(nl,rl,light)]
         # actual error of guard bound
         bnd=2*np.arctan(bound/2)*180/np.pi
         true=angle(normal(g0),normal(g))
         rec.append([a,off,W,tau,[met(v,ref,light) for v in vals],linear,int(guard.sum()),float(np.max(true-bnd)),float(np.max(abs(c)*np.linalg.norm(gz,axis=1)-bound)),float(np.min(ref[:,2])),float(np.max(true[guard])) if guard.any() else 0])
    print(json.dumps(rec))
if __name__=='__main__':study()

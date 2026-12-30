import numpy as np,json,base64,io
from scipy.special import expn, roots_legendre
from scipy.linalg import cho_factor,cho_solve
from PIL import Image,ImageDraw
rng=np.random.default_rng(291227)
def nodes(t,k,grade):
    u=np.linspace(0,1,k+1)
    if grade: u=(1-np.cos(np.pi*u))/2
    return t*u
class Layer:
    def __init__(self,t,w,k,grade=True):
        self.t=t;self.w=w;self.z=z=nodes(t,k,grade); self.h=h=np.diff(z)
        lo=z[:-1];hi=z[1:]
        # off-diagonal exact double integral of E1(|x-y|)/2
        dist=lambda a,b: np.abs(a[:,None]-b[None,:])
        P=(expn(3,dist(hi,lo))+expn(3,dist(lo,hi))-expn(3,dist(hi,hi))-expn(3,dist(lo,lo)))/2
        np.fill_diagonal(P,h+expn(3,h)-.5)
        self.K=P/np.sqrt(h[:,None]*h[None,:])
        self.factor=cho_factor(np.eye(k)-w*self.K,lower=True)
        self.eleft=(expn(3,lo)-expn(3,hi))/(2*np.sqrt(h))
        self.eright=self.eleft[::-1]
    def p(self,m,side=0):
        m=np.asarray(m);z=self.z
        # first collision density integrated through intervals, normalized sqrt(cell width)
        p=np.exp(-z[:-1,None]/m[None,:])*(-np.expm1(-self.h[:,None]/m[None,:]))/np.sqrt(self.h[:,None])
        return p if side==0 else p[::-1]
    def angular(self,l,v):
        p=self.p(l); q=cho_solve(self.factor,p)
        po=self.p(v)
        # pi*f times incident cosine. Both exiting sides.
        F=self.w/4*l*np.sum(q*po,axis=0)
        T=self.w/4*l*np.sum(q*po[::-1],axis=0)
        return F,T
    def energy(self,l):
        p=self.p(l);q=cho_solve(self.factor,p)
        escape=self.w*((self.eleft+self.eright)@q)
        # absorption counts all collisions with (1-w)
        absorb=(1-self.w)*(np.sqrt(self.h)@q)
        ballistic=np.exp(-self.t/l)
        return escape+absorb+ballistic,escape,absorb,ballistic
def metrics(a,b):
    return (float(np.linalg.norm(a-b)/max(1e-15,np.linalg.norm(b))),float(np.max(abs(a-b))))
def fit(x,y):
    return np.clip(x@y/max(1e-30,x@x),0,100)
def solve():
    # Reference convergence 256->512 graded. Uniform q across positive cos, stress grazing separate.
    l=rng.uniform(.015,1,1024);v=rng.uniform(.015,1,1024)
    lt=rng.uniform(.015,1,2048);vt=rng.uniform(.015,1,2048)
    g=np.geomspace(.0005,1,2048); gv=g[rng.permutation(len(g))]
    rows=[]
    for t in [.075,.2,.5,1,2,4,8]:
      for w in [.15,.4,.65,.85,.97,1.0]:
        r=Layer(t,w,512); rs=Layer(t,w,256)
        f,q=r.angular(l,v);f2,q2=r.angular(lt,vt); fg,qg=r.angular(g,gv)
        rb=rs.angular(lt,vt)
        # native baseline Lambert BACKLIGHT backside constant; wrap at best roughness and tint;
        # generic SSS: shadow segment equal normal thickness / incoming cosine, boost linear,
        # oracle fit exponent scale, bias. All fit training.
        b=fits(l,q)
        ba=preds(lt,b)
        bm=[metrics(x,q2) for x in ba]
        alts=[]
        for k in [4,8,16,32,64]:
            s=Layer(t,w,k);a=s.angular(lt,vt);ag=s.angular(g,gv)
            err=[metrics(a[0],f2),metrics(a[1],q2),metrics(ag[0],fg),metrics(ag[1],qg)]
            en=s.energy(g)
            alts.append([k,err,float(np.max(abs(en[0]-1))),float(np.max(en[1]+en[3])),float(np.min(s.K))])
        rows.append(dict(t=t,w=w,ref256=[metrics(rb[0],f2),metrics(rb[1],q2)],base=bm,alts=alts,ref_energy=float(np.max(abs(r.energy(g)[0]-1)))))
    print(json.dumps(dict(cases=len(rows),test_pairs=len(lt)*len(rows),grazing_pairs=len(g)*len(rows),rows=rows)))
def fits(l,y):
    coeff=[fit(np.ones_like(l),y),fit(l,y)]
    err=1e30;wrap=(0,0)
    for r in np.linspace(0,1,101):
        shape=np.maximum(0,r-l)/(1+r)**2
        a=fit(shape,y); e=np.linalg.norm(a*shape-y)
        if e<err:err=e;wrap=(r,a)
    err=1e30;sss=(0,0,0)
    for k in np.r_[0,np.geomspace(.001,20,50)]:
      for b in [0,.1,.25,.5,1]:
        shape=np.exp(-k/l)*np.minimum(1,b+l)
        a=fit(shape,y);e=np.linalg.norm(a*shape-y)
        if e<err:err=e;sss=(k,b,a)
    return coeff+list(wrap)+list(sss)
def preds(l,opt):
    c,d,r,a,k,b,e=opt
    return [np.ones_like(l)*c,l*d,np.maximum(0,r-l)/(1+r)**2*a,np.exp(-k/l)*np.minimum(1,b+l)*e]
if __name__=='__main__':solve()

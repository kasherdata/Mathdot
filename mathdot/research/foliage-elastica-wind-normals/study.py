import numpy as np, json,io,base64
from scipy.integrate import solve_bvp, solve_ivp
from scipy.optimize import root_scalar
from scipy.special import roots_legendre
from numpy.polynomial import Polynomial as P
from PIL import Image,ImageDraw
rng=np.random.default_rng(291229)
# t=1-u, power series in t^3, expressed polynomials in t.
t=P([0,1]);f1=1-t**3
def term(known):
    # f''= t*(-lambda+known). f(0)=f'(0)=f(1)=0 in t coordinates.
    F=(t*known).integ(2); lam=6*F(1);f=F-lam*t**3/6
    return f,lam
f3,l3=term(3*f1**2)
f5,l5=term(l3*f1**2/2+6*f1*f3-6*f1**4/24)
f7,l7=term(l5*f1**2/2+l3*f1*f3-l3*f1**4/24+3*(2*f1*f5+f3*f3)-f1**3*f3+f1**6/120)
def poly(a,u,order=5):
    z=1-u
    th=a*f1(z);kp=-a*f1.deriv()(z)
    if order>=3: th+=a**3*f3(z);kp-=a**3*f3.deriv()(z)
    if order>=5: th+=a**5*f5(z);kp-=a**5*f5.deriv()(z)
    if order>=7: th+=a**7*f7(z);kp-=a**7*f7.deriv()(z)
    return th,kp
def ref(a,u,kind='uniform'):
    # parameter lambda chosen for specified tip angle; negative bend symmetry.
    if abs(a)<1e-14:return np.stack((np.zeros_like(u),np.asarray(u),np.zeros_like(u),np.zeros_like(u)),-1),0.
    x=np.linspace(0,1,161)
    # EI profile if taper negative; load variants tip or twist not same model.
    def fun(x,y,p):
      lam=p[0];ei=(1-.65*x)**3 if kind=='taper' else np.ones_like(x)
      load=(1-x) if kind!='tip' else np.ones_like(x)
      return np.vstack((y[1]/ei,-lam*load*np.cos(y[0]),np.sin(y[0]),np.cos(y[0])))
    def bc(ya,yb,p):return np.array([ya[0],yb[0]-a,yb[1],ya[2],ya[3]])
    th=a*(1-(1-x)**3);kp=3*a*(1-x)**2
    y0=np.vstack((th,kp,np.zeros_like(x),x))
    r=solve_bvp(fun,bc,x,y0,p=[6*a],tol=2e-11,max_nodes=6000)
    if not r.success:raise RuntimeError(r.message)
    v=r.sol(u);ei=(1-.65*u)**3 if kind=='taper' else np.ones_like(u)
    return np.stack((v[2],v[3],v[0],v[1]/ei),axis=-1),float(r.p[0])
def integrate(a,u,order=5,quad=4):
    z,w=roots_legendre(quad);z=(z+1)/2;w=w/2
    vals=poly(a[...,None] if isinstance(a,np.ndarray) else a,u[...,None]*z,order)[0]
    x=u*np.sum(np.sin(vals)*w,axis=-1);y=u*np.sum(np.cos(vals)*w,axis=-1);theta,kp=poly(a,u,order)
    return np.stack((x,y,theta,kp),axis=-1)
def circle(a,u):
    xx=np.where(abs(a)>1e-10,(2*np.sin(a*u/2)**2)/np.maximum(abs(a),1e-30)*np.sign(a),0.)
    yy=u*np.sinc(a*u/np.pi)
    return np.stack((xx,yy,a*u,np.zeros_like(u)+a),-1)
def naive(a,u,tipx,tipy,matching=True):
    # common positional polynomial bending; fair tip position-matched version
    # versus stale normals. Root anchored and zero root tangent.
    q=tipx*u*u;h=u+(tipy-1)*u*u if matching else u
    dx=2*tipx*u;dy=1+2*(tipy-1)*u if matching else np.ones_like(u)
    theta=np.arctan2(dx,dy);k=(dy*2*tipx-dx*(2*(tipy-1) if matching else 0))/(dx*dx+dy*dy)
    return np.stack((q,h,theta,k),-1)
def metrics(v,r):
    d=np.linalg.norm(v[:,:2]-r[:,:2],axis=1);n=abs(v[:,2]-r[:,2]);k=abs(v[:,3]-r[:,3])
    length=float(np.sum(np.linalg.norm(np.diff(v[:,:2],axis=0),axis=1)))
    return [float(np.sqrt(np.mean(d*d))),float(d.max()),float(np.sqrt(np.mean(n*n))*180/np.pi),float(n.max()*180/np.pi),float(k.max()),length]
def table(alpha_count,u_count):
    a=np.linspace(0,1.5,alpha_count);u=np.linspace(0,1,u_count)
    z=np.stack([ref(q,u)[0] for q in a],0)
    return z
def query(tab,a,u):
    x=abs(a)/1.5*(tab.shape[0]-1);y=u*(tab.shape[1]-1)
    i=np.minimum(int(x),tab.shape[0]-2);j=np.minimum(y.astype(int),tab.shape[1]-2)
    f=x-i;g=y-j
    v=((1-f)*((1-g[:,None])*tab[i,j]+g[:,None]*tab[i,j+1])+f*((1-g[:,None])*tab[i+1,j]+g[:,None]*tab[i+1,j+1]))
    v[:,0]*=np.sign(a);v[:,2:]*=np.sign(a)
    return v
def shoot(a,L):
    # independent IVP starts at free tip with target angle and zero moment
    s=solve_ivp(lambda x,y:[y[1],-L*(1-x)*np.cos(y[0]),np.sin(y[0]),np.cos(y[0])],(1,0),[a,0,0,0],rtol=1e-11,atol=1e-13,dense_output=True)
    return s
def study():
    tables=[table(n,n).astype(np.float16).astype(float) for n in [17,33,65]]
    u=np.linspace(0,1,1025);results=[]
    for a in np.r_[np.linspace(.025,1.5,31),-np.linspace(.05,1.5,11),rng.uniform(.01,1.5,24)]:
       r,L=ref(float(a),u);iv=shoot(float(a),L)
       sh=iv.sol(u); xy=sh[2:,:].T-iv.sol(0)[2:][None,:]
       r2=np.c_[xy,sh[:2,:].T]
       alternatives=[naive(a,u,*r[-1,:2],False),naive(a,u,*r[-1,:2],True),circle(a,u)]
       alternatives +=[integrate(a,u,o,q) for o,q in [(1,4),(3,4),(5,4),(7,4),(5,2),(7,3)]]
       alternatives += [query(t,a,u) for t in tables]
       results.append([float(a),L,metrics(r2,r),[metrics(v,r) for v in alternatives]])
    neg=[]
    for a in [.5,1.0,1.45]:
      for k in ['tip','taper']:
        r,L=ref(a,u,k);v=integrate(a,u,7,4)
        neg.append([a,k,L,metrics(v,r)])
    print(json.dumps(dict(coeffs=dict(f3=f3.coef.tolist(),lambda3=l3,f5=f5.coef.tolist(),lambda5=l5,f7=f7.coef.tolist(),lambda7=l7),methods=["position-only quadratic tip-x","tip-xy matched quadratic","circular arc","linear distributed cubic","asymptotic3 GL4","asymptotic5 GL4","asymptotic7 GL4","asymptotic5 GL2","asymptotic7 GL3","LUT17 half","LUT33 half","LUT65 half"],rows=results,neg=neg)))
if __name__=='__main__':study()

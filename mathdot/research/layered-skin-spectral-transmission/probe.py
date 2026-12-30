import numpy as np,json
from scipy.linalg import expm
from scipy.special import expn
from scipy.optimize import minimize_scalar
WL=np.arange(400.,721,10)
# Sparse numeric samples from Prahl/OMLC (Gratzer and Kollias) converted to whole-blood absorption in inverse mm.
# This is a coarse spectral rendering illustration, not tissue measurement or diagnostic use.
HB=np.array([[266232,223296],[466840,303956],[480360,407560],[246072,528600],[102580,413280],[62816,103292],[44480,23388.8],[33209.2,16156.4],[26629.2,14550],[23684.4,16684],[20932.8,20862],[20035.2,25773.6],[24202.4,31589.6],[39956.8,39036.4],[53236,46592],[43016,53412],[32613.2,53788],[44496,45072],[50104,37020],[14400.8,28324.4],[3200,14677.2],[1506,9443.6],[942,6509.6],[610,5148.8],[442,4345.2],[368,3750.12],[319.6,3226.56],[294,2795.12],[277.6,2407.92],[276,2051.96],[290,1794.28],[314,1540.48],[348,1325.88]])*(2.303*150/64500/10)
# Synthetic authored palettes: melanosome fraction, dermal equivalent blood fraction, O2-mix, epi mm each side, scatter scale.
PROFILES=[(.025,.002,.75,.06,1.),(.10,.004,.65,.08,1.),(.30,.003,.75,.07,1.),(.08,.015,.90,.06,1.),(.04,.015,.40,.06,1.),(.18,.008,.55,.10,.7)]
TRAIN=np.array([.08,.12,.2,.35,.55,.85,1.2,2.,3.,5.,8.])
TEST=np.array([.10,.17,.28,.47,.72,1.05,1.6,2.6,4.,6.,7.3])
TMAX=8.
def optical(p):
    m,b,o,e,k=p
    baseline=(.244+85.3*np.exp(-(WL-154)/66.2))/10
    mel=(6.6e11*WL**(-3.33))/10
    ae=m*mel+(1-m)*baseline;ad=b*(o*HB[:,0]+(1-o)*HB[:,1])+(1-b)*baseline
    s=k*(2e12*WL**(-4)+2e5*WL**(-1.5))/10
    return ae,ad,s,e
def ordinates(n):
    x,w=np.polynomial.legendre.leggauss(n);u=(x+1)/2;w=w/2
    return u,w,np.concatenate([u,-u]),np.concatenate([w,w])
def transport(a,s,n,phase=None):
    u,w,mu,ww=ordinates(n)
    P=np.ones((2*n,2*n)) if phase is None else phase
    diag=np.eye(2*n)
    M=-(a+s)[:,None,None]*diag[None,:,:]+s[:,None,None]*P[None,:,:]*ww[None,None,:]/2
    return M/mu[None,:,None]
def scattering(M,n):
    pp,pm,mp,mm=M[:,:n,:n],M[:,:n,n:],M[:,n:,:n],M[:,n:,n:]
    E=np.broadcast_to(np.eye(n),mm.shape)
    tr=np.linalg.solve(mm,E);rl=-np.linalg.solve(mm,mp)
    tl=pp+pm@rl;rr=pm@tr
    return rl,tl,rr,tr
def combine(A,B):
    arl,atl,arr,atr=A;brl,btl,brr,btr=B
    I=np.broadcast_to(np.eye(arr.shape[-1]),arr.shape)
    Q=I-arr@brl
    X=np.linalg.solve(Q,atl);Y=np.linalg.solve(Q,arr@btr)
    return arl+atr@brl@X,btl@X,brr+btl@Y,atr@(brl@Y+btr)
def slab(A,d,n):
    # Thin transfer matrix then stable scattering doubling; no ill-conditioned thick transfer exponential.
    k=max(0,int(np.ceil(np.log2(max(1.,float(np.max(np.sum(np.abs(A),axis=-1)))*d/.35)))))
    M=expm(A*(d/(2**k)));out=scattering(M,n)
    for _ in range(k):out=combine(out,out)
    return out
def flux(S,n):
    u,w,_,_=ordinates(n);f=u*w;inc=np.ones(n)
    R=((S[0]@inc)*f[None,:]).sum(axis=-1)/sum(f)
    T=((S[1]@inc)*f[None,:]).sum(axis=-1)/sum(f)
    return R,T
def solve_profile(p,thicks,n=8,phase=None,phase_g=None):
    ae,ad,s,e=optical(p)
    if phase_g is not None:s=s/(1-phase_g)
    EA=transport(ae,s,n,phase);DA=transport(ad,s,n,phase)
    cache={}
    out=[];refl=[]
    for d in np.atleast_1d(thicks):
        u=min(e,d/2);mid=max(0,d-2*u)
        if u not in cache:cache[u]=slab(EA,u,n)
        front=cache[u];center=slab(DA,mid,n)
        R,T=flux(combine(combine(front,center),front),n)
        out.append(T);refl.append(R)
    return np.array(out),np.array(refl)
def scalar_layer(a,s,d,mu=.5):
    A=(a+s/2)/mu;B=s/(2*mu);k=np.sqrt(np.maximum(a*(a+s),0))/mu
    x=k*d;tan=np.tanh(x);sech=2*np.exp(-x)/(1+np.exp(-2*x));g=np.divide(tan,k,out=np.full_like(k,d),where=k>1e-14)
    return B*g/(1+A*g),sech/(1+A*g)
def two_stream(p,thicks,mu=.5):
    ae,ad,s,e=optical(p);out=[]
    for d in np.atleast_1d(thicks):
        u=min(e,d/2);mid=max(0,d-2*u)
        A=scalar_layer(ae,s,u,mu);B=scalar_layer(ad,s,mid,mu)
        # Inline stable scalar stack preserving directional reflectance.
        R,T=A;S,U=B;q=1-R*S;left=R+T*T*S/q;tr=U*T/q;right=S+U*U*R/q
        q2=1-right*R;out.append(T*tr/q2)
    return np.array(out)
def gauss(mu,slo,shi):
    a=np.where(WL<mu,slo,shi)*(WL-mu);return np.exp(-.5*a*a)
# Analytic CIE 1931 fit (Wyman/Sloan/Shirley 2013), custom vectorized implementation.
XYZ=np.stack([.362*gauss(442,.0624,.0374)+1.056*gauss(599.8,.0264,.0323)-.065*gauss(501.1,.049,.0382),.821*gauss(568.8,.0213,.0247)+.286*gauss(530.9,.0613,.0322),1.217*gauss(437,.0845,.0278)+.681*gauss(459,.0385,.0725)],axis=0)
WGT=np.ones(len(WL));WGT[[0,-1]]=.5
XYZ=XYZ*WGT[None,:]
SRGB=np.array([[3.2404542,-1.5371385,-.4985314],[-.969266,1.8760108,.041556],[.0556434,-.2040259,1.0572252]])
C=SRGB@XYZ
WHITE=np.ones(len(WL));WHITE_RGB=C@WHITE
def rgb(T,spd=WHITE):return (T*spd)@C.T/WHITE_RGB
def xyz(T,spd=WHITE):return (T*spd)@XYZ.T/(XYZ@WHITE)[1]
def stock(th,k):
    q=-(np.asarray(th)*k)**2
    weights=np.array([[.233,.455,.649],[.1,.336,.344],[.118,.198,0],[.113,.007,.007],[.358,.004,0],[.078,0,0]])
    var=np.array([.0064,.0484,.187,.567,1.99,7.41])
    return np.exp(q[...,None]/var)@weights
def fit_stock(t,target,tint=False):
    def test(logk,ret=False):
        f=stock(t,np.exp(logk));amp=np.maximum(0,np.sum(f*target,axis=0)/np.maximum(np.sum(f*f,axis=0),1e-30)) if tint else max(0,float(np.sum(f*target)/np.sum(f*f)))
        if ret:return float(np.exp(logk)),np.asarray(amp).tolist()
        return np.mean((f*amp-target)**2)
    # Strong scalar scale fit over wide physically plausible and implausible range; no fixed default units assumption.
    r=minimize_scalar(test,bounds=(-5,5),method='bounded',options={'xatol':1e-8})
    return test(r.x,True)
def metric(pred,ref):
    d=pred-ref
    return dict(rel_L2=float(np.linalg.norm(d)/np.linalg.norm(ref)),max_abs=float(np.max(np.abs(d))),MAE=float(np.mean(np.abs(d))),neg=int(np.sum(pred<0)))
def main_suite():
    rows=[];conv=[];max_energy=0;min_flux=1
    for i,p in enumerate(PROFILES):
        tr,R=solve_profile(p,TRAIN,12);te,R2=solve_profile(p,TEST,12)
        max_energy=max(max_energy,float(np.max(tr+R)),float(np.max(te+R2)));min_flux=min(min_flux,float(np.min(tr)),float(np.min(R)),float(np.min(te)),float(np.min(R2)))
        a=rgb(tr);b=rgb(te);ks,amp=fit_stock(TRAIN,a);kt,tint=fit_stock(TRAIN,a,True)
        twos=two_stream(p,TEST)
        # Allow best training-fit effective cosine for two-stream as an extra strong comparator.
        f=lambda mu:np.mean((rgb(two_stream(p,TRAIN,mu))-a)**2)
        mu=minimize_scalar(f,bounds=(.25,.9),method='bounded').x
        rows.append(dict(profile=i,stock_params=[ks,amp],tinted_params=[kt,tint],mu_fit=mu,stock=metric(stock(TEST,ks)*amp,b),tinted=metric(stock(TEST,kt)*tint,b),two=metric(rgb(twos),b),fit_two=metric(rgb(two_stream(p,TEST,mu)),b),reference=b.tolist(),train_spectral=tr.tolist(),test_spectral=te.tolist()))
        for d in [.17,1.05,4.]:
            hi,_=solve_profile(p,[d],24)
            for n in [2,4,8,12]:
                lo,_=solve_profile(p,[d],n);conv.append(dict(profile=i,d=d,n=n,spectral=metric(lo,hi),rgb=metric(rgb(lo),rgb(hi))))
    return dict(profiles=PROFILES,train=TRAIN.tolist(),test=TEST.tolist(),rows=rows,convergence=conv,max_energy=max_energy,min_flux=min_flux)
def controls():
    rows=[]
    for a,s,d in [(0.,3.,.25),(0.,3.,5.),(.7,0.,.3),(.7,0.,5.),(.4,2.,2.)]:
        aa=np.array([a]);ss=np.array([s]);A=transport(aa,ss,24);r,t=flux(slab(A,d,24),24)
        ref=2*expn(3,a*d) if s==0 else None
        split=flux(combine(slab(A,d*.37,24),slab(A,d*.63,24)),24)
        rows.append(dict(a=a,s=s,d=d,R=float(r[0]),T=float(t[0]),energy=float(r[0]+t[0]),ballistic_reference=ref,split_error=float(max(abs(r-split[0]),abs(t-split[1]))[0])))
    return rows
if __name__=='__main__':print(json.dumps(dict(main=main_suite(),controls=controls()),separators=(',',':')))

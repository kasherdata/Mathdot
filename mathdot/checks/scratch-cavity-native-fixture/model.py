"""Actual authored extruded convex scratch cavity, positive specular path intervals."""
import numpy as np
from dataclasses import dataclass
from scipy.stats import qmc
PI=np.pi
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-30)
@dataclass
class Groove:
    name:str; width:float; depth:float; offset:float; bottom:float; rho:tuple
    def polygon(self):
        w=self.width/2;d=self.depth;o=self.offset*w;t=self.bottom*w
        if self.bottom:
            pts=[[-w,0],[o-t,-d],[o+t,-d],[w,0]]
        else:pts=[[-w,0],[o,-d],[w,0]]
        return np.array(pts,float)
def catalog():
    return [
        Groove('shallow',.08,.008,0.,0.,(.91,.94,.96)),
        Groove('shallow-asym',.12,.022,.46,0.,(.85,.9,.96)),
        Groove('right-angle',.14,.07,0.,0.,(.94,.86,.62)),
        Groove('deep-asym',.18,.16,-.35,0.,(.88,.92,.96)),
        Groove('flat-bottom',.21,.06,.13,.34,(.90,.83,.68))]
def walls(g):
    v=g.polygon();e=np.roll(v,-1,axis=0)-v;n=unit(np.column_stack([e[:,1],-e[:,0]]));c=np.sum(n*v,axis=1)
    return v,e,n,c

def clip(l,r,a,b):
    # Interval inequality a*x+b<=0, scale-aware near-zero coefficient.
    if abs(a)<1e-14:return (l,r) if b<=2e-13 else (1.,0.)
    x=-b/a
    return (l,min(r,x)) if a>0 else (max(l,x),r)

def partition(g,V,cap=32):
    verts,e,n,c=walls(g);top=len(n)-1
    # p(x)=p0+x*p1. Each interval follows a constant direction and path sequence.
    stack=[(-g.width/2,g.width/2,np.zeros(2),np.array([1.,0]),-V.copy(),np.ones(3),(),-1)]
    out=[];bad=0.
    while stack:
        lo,hi,p0,p1,d,w,seq,first=stack.pop()
        if hi<=lo:continue
        if len(seq)>=cap:
            bad+=hi-lo;continue
        dots=n@d[:2];ids=np.flatnonzero(dots>1e-12)
        cand=[]
        for j in ids:
            ta=-(n[j]@p1)/dots[j];tb=(c[j]-(n[j]@p0))/dots[j]
            cand.append((j,ta,tb))
        if not cand:
            bad+=hi-lo;continue
        for j,a,b in cand:
            l,r=clip(lo,hi,-a,-b)
            for jj,aa,bb in cand:
                if jj!=j:l,r=clip(l,r,a-aa,b-bb)
                if r<=l:break
            if r<=l+1e-14:continue
            q0=p0+b*d[:2];q1=p1+a*d[:2]
            if j==top:
                out.append(dict(lo=l,hi=r,d=d.copy(),rho=w.copy(),seq=seq,first=first,p0=q0,p1=q1))
            else:
                nd=d.copy();nd[:2]-=2*dots[j]*n[j]
                stack.append((l,r,q0,q1,nd,w*np.array(g.rho),seq+(int(j),),j if first<0 else first))
    out.sort(key=lambda x:x['lo'])
    covered=sum(x['hi']-x['lo'] for x in out)
    return out,bad,covered,n

def trace(g,V,X,cap=32):
    """Independent brute segment-intersection tracer, no interval partition equations."""
    verts,e,n,c=walls(g);top=len(n)-1
    N=len(X);p=np.column_stack([X,np.zeros(N)]);d=np.repeat(-V[None,:],N,axis=0)
    w=np.ones((N,3));cnt=np.zeros(N,int);first=np.full(N,-1,int);exitx=np.full(N,np.nan);active=np.arange(N)
    for k in range(cap+1):
        if not len(active):break
        P=p[active];D=d[active,:2];q=verts[None,:,:]-P[:,None,:]
        div=D[:,None,0]*e[None,:,1]-D[:,None,1]*e[None,:,0]
        t=(q[:,:,0]*e[None,:,1]-q[:,:,1]*e[None,:,0])/np.where(abs(div)>1e-14,div,np.nan)
        u=(q[:,:,0]*D[:,None,1]-q[:,:,1]*D[:,None,0])/np.where(abs(div)>1e-14,div,np.nan)
        valid=(t>1e-11)&(u>=-1e-9)&(u<=1+1e-9)&(abs(div)>1e-14)
        tt=np.where(valid,t,np.inf);j=np.argmin(tt,axis=1);t=tt[np.arange(len(active)),j];ok=np.isfinite(t)
        p[active[ok]]+=t[ok,None]*D[ok]
        done=(j==top)&ok;exitx[active[done]]=p[active[done],0]
        refl=(j!=top)&ok
        ids=active[refl];jj=j[refl];nd=n[jj];w[ids]*=np.array(g.rho);cnt[ids]+=1
        first[ids]=np.where(first[ids]<0,jj,first[ids])
        d[ids,:2]-=2*np.sum(d[ids,:2]*nd,axis=1)[:,None]*nd
        active=ids
    return d,w,cnt,first,exitx,np.isfinite(exitx)

def light(R,L,sigma=.055,hard=False,ambient=0.):
    dot=np.clip(np.sum(R*L,axis=-1),-1,1)
    if hard:return ambient+(1-ambient)*(dot>=np.cos(sigma)).astype(float)
    floor=np.exp((np.cos(3*sigma)-1)/(sigma*sigma))
    return ambient+(1-ambient)*np.maximum(0,(np.exp((dot-1)/(sigma*sigma))-floor)/(1-floor))
def flat(V):return np.array([-V[0],V[1],-V[2]])

def intervals(g,V,L,sigma,hard=False,ambient=0.):
    Q,bad,cov,n=partition(g,V);center=.5;rows=[]
    base=light(flat(V),L,sigma,hard,ambient)*np.array(g.rho)
    def normal_first(row):
        j=row['first'];d=-V.copy();d[:2]-=2*(d[:2]@n[j])*n[j]
        return light(d,L,sigma,hard,ambient)*np.array(g.rho) if d[1]>0 else np.zeros(3)
    # Channels: physical full RGB, single-escape only RGB, unoccluded single-normal RGB,
    # actual first-hit normal x/y/z + slope^2 + groove coverage. Flat first normal=(0,1,0).
    def bundle(full,single,normal,nn,slope2,coverage):
        return np.r_[full,single,normal,nn,slope2,coverage]
    outside=bundle(base,base,base,np.array([0.,1.,0.]),0.,0.)
    rows.append((0.,center-g.width/2,outside))
    pos=center-g.width/2
    for p in Q:
        lo=p['lo']+center;hi=p['hi']+center
        if lo>pos+1e-10:raise ValueError(('unresolved gap',g.name,bad,pos,lo))
        val=p['rho']*light(p['d'],L,sigma,hard,ambient)
        nn=np.r_[-n[p['first']],0.] # inward normal toward opening
        slope2=(nn[0]/max(nn[1],1e-8))**2
        rows.append((lo,hi,bundle(val,val if len(p['seq'])==1 else np.zeros(3),normal_first(p),nn,slope2,1.)))
        pos=hi
    rows.append((center+g.width/2,1.,outside))
    if bad>1e-10:raise ValueError(('unresolved cap',bad))
    # Reconcile roundoff only when actual coverage proved.
    if abs(cov-g.width)>1e-9:raise ValueError(('coverage',cov,g.width))
    bounds=np.r_[0.,[p[1] for p in rows]]
    vals=np.array([p[2] for p in rows])
    return bounds,vals,Q

def projected_cdf(x,c,a,b):
    a,b=abs(a),abs(b);x=np.asarray(x,float)-c
    if a<1e-12 and b<1e-12:return (x>=0).astype(float)
    if min(a,b)<1e-12:return np.clip(x/max(a,b)+.5,0,1)
    # Stable piecewise CDF of the centered sum of two independent uniforms.
    a,b=min(a,b),max(a,b);t=x+(a+b)/2
    return np.where(t<=0,0.,np.where(t<a,t*t/(2*a*b),np.where(t<=b,(t-.5*a)/b,
            np.where(t<a+b,1-(a+b-t)**2/(2*a*b),1.))))

def filter_cdf(bounds,values,c,a,b):
    c=c%1.;a,b=abs(a),abs(b)
    if a<1e-12 and b<1e-12:
        return values[np.clip(np.searchsorted(bounds,c,side='right')-1,0,len(values)-1)]
    lo=int(np.floor(c-(a+b)/2))-1;hi=int(np.ceil(c+(a+b)/2))+1
    out=np.zeros(values.shape[1])
    for k in range(lo,hi):
        f=projected_cdf(bounds+k,c,a,b);out+=np.diff(f)@values
    return out

def primitives(bounds,values):
    # Periodic first and second primitives of the mean-zero signal.
    dt=np.diff(bounds);m=dt@values;g=values-m
    F=np.vstack([np.zeros(values.shape[1]),np.cumsum(g*dt[:,None],axis=0)])
    H=np.vstack([np.zeros(values.shape[1]),np.cumsum(F[:-1]*dt[:,None]+.5*g*dt[:,None]**2,axis=0)])
    return m,g,F,H

def filter_prefix(bounds,values,c,a,b):
    a,b=abs(a),abs(b);c=c%1.
    m,g,F,H=primitives(bounds,values)
    def eval1(x):
        t=x%1.;i=np.clip(np.searchsorted(bounds,t,side='right')-1,0,len(g)-1)
        z=t-bounds[i];return F[i]+g[i]*z-H[-1]
    def eval2(x):
        t=x%1.;i=np.clip(np.searchsorted(bounds,t,side='right')-1,0,len(g)-1)
        z=t-bounds[i];return H[i]+F[i]*z+.5*g[i]*z*z-t*H[-1]
    # Near point/degenerate footprint: exact CDF fallback rather than tiny second differences.
    if min(a,b)<1e-8 or a*b<1e-8:
        return filter_cdf(bounds,values,c,a,b)
    return m+(eval2(c+(a+b)/2)-eval2(c+(a-b)/2)-eval2(c+(-a+b)/2)+eval2(c-(a+b)/2))/(a*b)

def brute(g,V,L,center,a,b,sigma,N=256,hard=False,seed=2,ambient=0.):
    # Independent subpixel Sobol sampled ray geometry, not using intervals.
    uv=qmc.Sobol(2,scramble=True,seed=seed).random_base2(int(np.log2(N)))-.5
    X=(center+abs(a)*uv[:,0]+abs(b)*uv[:,1])%1-.5;inside=abs(X)<g.width/2
    values=np.repeat((np.array(g.rho)*light(flat(V),L,sigma,hard,ambient))[None,:],len(X),axis=0)
    if np.any(inside):
        d,w,cnt,first,ex,ok=trace(g,V,X[inside]);values[inside]=w*light(d,L,sigma,hard,ambient)[:,None]*ok[:,None]
    return values.mean(0)

def validate():
    rng=np.random.default_rng(81801);nc=0;miss=0;err=0.;cov=0.;mx=0;recip=0.;capbad=0.
    for g in catalog():
        for i in range(42):
            V=unit(np.array([rng.uniform(-1,1),rng.uniform(.08,1),rng.uniform(-1,1)]))
            Q,bad,cover,n=partition(g,V)
            capbad=max(capbad,bad);cov=max(cov,abs(cover-g.width));mx=max(mx,len(Q))
            X=rng.uniform(-g.width/2,g.width/2,1024)
            d,w,cnt,first,ex,ok=trace(g,V,X)
            seen=np.zeros(len(X),bool)
            for row in Q:
                inside=(X>=row['lo'])&(X<row['hi']);seen|=inside
                if not np.any(inside):continue
                err=max(err,float(np.max(abs(d[inside]-row['d']))))
                err=max(err,float(np.max(abs(w[inside]-row['rho']))))
                miss+=np.count_nonzero(~ok[inside]|(cnt[inside]!=len(row['seq']))|(first[inside]!=row['first']))
                # Reverse actual escape path at same exit point.
                rv,rw,rc,rf,re,ro=trace(g,row['d'],ex[inside])
                if np.any(ro):
                    recip=max(recip,float(np.max(abs(rv[ro]-V))),float(np.max(abs(re[ro]-X[inside][ro]))))
            miss+=np.count_nonzero(~seen);nc+=len(X)
    print('partition',nc,'cases',miss,'mismatch max ray/attenuation',err,'max uncovered/coverage error',capbad,cov,'max intervals',mx,'reverse error',recip,flush=True)

if __name__=='__main__':validate()

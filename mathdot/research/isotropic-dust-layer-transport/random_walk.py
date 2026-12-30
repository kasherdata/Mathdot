"""Independent random-walk verification, no adding solver used by path simulation."""
import numpy as np
from model import nodes,layered,symmetric_table,substrate,PI

def walk(tau,omega,alpha,kd,ks,mi,N,seed,g=0.):
    rg=np.random.default_rng(seed)
    z=np.zeros(N);d=np.zeros((N,3));d[:,0]=-np.sqrt(1-mi*mi);d[:,2]=mi
    weight=np.ones(N);scattered=np.zeros(N,bool)
    out=[];angles=[];sflag=[];wout=[]
    steps=0
    while len(z) and steps<2000:
        steps+=1
        travel=rg.exponential(size=len(z))
        nz=z+d[:,2]*travel
        top=nz<0;bottom=nz>=tau;hit=~(top|bottom)
        if np.any(top):
            out.extend(-d[top,2]);angles.extend(np.arctan2(d[top,1],d[top,0])%(2*PI))
            sflag.extend(scattered[top]);wout.extend(weight[top])
        if np.any(hit):
            count=hit.sum();u=rg.uniform(-1,1,count);p=rg.uniform(0,2*PI,count)
            if g==0:
                d[hit]=np.stack([np.sqrt(1-u*u)*np.cos(p),np.sqrt(1-u*u)*np.sin(p),u],1)
            else:
                u=(1+g*g-((1-g*g)/(1+g*u))**2)/(2*g)
                u=np.clip(u,-1,1);axis=d[hit]
                helper=np.zeros_like(axis);helper[:,2]=1;helper[abs(axis[:,2])>.95]=[1,0,0]
                ex=np.cross(helper,axis);ex/=np.linalg.norm(ex,axis=1)[:,None]
                ey=np.cross(axis,ex);s=np.sqrt(1-u*u)
                d[hit]=u[:,None]*axis+(s*np.cos(p))[:,None]*ex+(s*np.sin(p))[:,None]*ey
            z[hit]=nz[hit];weight[hit]*=omega;scattered[hit]=True
        if np.any(bottom):
            ids=np.flatnonzero(bottom);wi=-d[ids];mi0=-wi[:,2]
            # substrate's local upward normal is -z. Draw physical Lambert or GGX with mixture weights.
            diffuse=rg.random(len(ids))<kd/max(kd+ks,1e-30)
            u=rg.random(len(ids));p=rg.uniform(0,2*PI,len(ids))
            mc=np.sqrt(u);mc[~diffuse]=np.sqrt((1-u[~diffuse])/(1+(alpha*alpha-1)*u[~diffuse]))
            H=np.stack([np.sqrt(1-mc*mc)*np.cos(p),np.sqrt(1-mc*mc)*np.sin(p),-mc],1)
            wh=np.sum(wi*H,axis=1)
            wo=np.where(diffuse[:,None],H,2*wh[:,None]*H-wi)
            mo=-wo[:,2]
            def G(m):return 2*m/(m+np.sqrt(alpha*alpha+(1-alpha*alpha)*m*m))
            ratio=G(mi0)*G(np.maximum(mo,0))*np.maximum(wh,0)/np.maximum(mi0*mc,1e-30)
            ratio[diffuse]=1
            ratio[mo<=0]=0
            d[ids]=wo;z[ids]=tau;weight[ids]*=(kd+ks)*ratio
        # Russian roulette preserves expectation.
        low=weight<1e-3
        survives=~low | (rg.random(len(z))<weight/1e-3)
        weight[low]=1e-3
        keep=~top & survives
        z=z[keep];d=d[keep];weight=weight[keep];scattered=scattered[keep]
    print('  paths steps/unresolved/remaining-weight',steps,len(z),weight.sum()/N,flush=True)
    return map(np.asarray,(out,angles,sflag,wout))

def reference(tau,omega,a,kd,ks,mi,nb,pb):
    mu,w=nodes(96);K,K1,M=layered(mu,w,tau,omega,a,kd,ks,m=320,nphi=768)
    x,xw=nodes(16)
    y,yw=nodes(32)
    q=(np.arange(nb)[:,None]+x[None,:])/nb
    # very first quadrature node falls below table domain? clip only below the first gauss node.
    pts=np.stack([np.clip(q,mu[0],mu[-1]),np.full_like(q,mi)],-1)
    C=symmetric_table(mu,K,pts)
    c=(C*q*xw).sum(1)*2*PI/nb
    p=(np.arange(pb)[:,None]+y[None,:])*2*PI/pb
    B=substrate(mi,q[:,:,None,None],p[None,None,:,:],a,kd,ks)*np.exp(-tau*(1/mi+1/q[:,:,None,None]))
    b=np.sum(B*q[:,:,None,None]*xw[None,:,None,None]*yw[None,None,None,:],axis=(1,3))*2*PI/(nb*pb)
    return b,np.repeat(c[:,None]/pb,pb,axis=1)

def verify(N=300000):
    for i,(tau,o,a,kd,ks,mi) in enumerate([
        (.06,.7,.35,.55,.07,.8),(.2,.85,.2,0,.85,.8),(.6,.85,.4,0,.85,.25),
        (1.6,.95,.45,.45,.2,.55),(.18,.36,.5,.55,.07,.15)]):
        nb,pb=8,8
        mo,p,sc,W=walk(tau,o,a,kd,ks,mi,N,113+i)
        est=[];sumsq=[]
        for f in [False,True]:
            H=np.histogram2d(mo[sc==f],p[sc==f],bins=(nb,pb),range=((0,1),(0,2*PI)),weights=W[sc==f])[0]/N
            W2=np.histogram2d(mo[sc==f],p[sc==f],bins=(nb,pb),range=((0,1),(0,2*PI)),weights=W[sc==f]**2)[0]
            est.append(H);sumsq.append(np.sqrt(np.maximum(W2/N-H*H,0)/N))
        b,c=reference(tau,o,a,kd,ks,mi,nb,pb)
        for name,H,E,ref in [('ballistic',est[0],sumsq[0],b),('scattered',est[1],sumsq[1],c)]:
            print('case',tau,o,a,kd,ks,mi,name,'total/raster analytic, MC, relative L2, max sigma',
                  ref.sum(),H.sum(),np.linalg.norm(H-ref)/max(np.linalg.norm(ref),1e-30),np.max(abs(H-ref)/np.maximum(E,1e-9)),flush=True)
        print('  azimuth scatter residual rect bins',np.max(abs(est[1].sum(0)-est[1].sum()/pb)),flush=True)
if __name__=='__main__':verify()

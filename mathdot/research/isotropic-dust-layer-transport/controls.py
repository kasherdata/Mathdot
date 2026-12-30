"""Patch mixtures/oblique and directional phase refusal, physically authored synthetic RGB sphere."""
import numpy as np
from model import nodes,layered,symmetric_table,substrate,rel,PI
from random_walk import walk,reference
from PIL import Image
import io,base64

def kernel(mu,w,tau,omega,a,kd,ks,m=192):
    if tau==0:return np.zeros((len(mu),len(mu)))
    return layered(mu,w,tau,omega,a,kd,ks,m=m)[0]

def eval_class(mu,K,uv,phi,tau,a,kd,ks):
    b=substrate(uv[:,1],uv[:,0],phi,a,kd,ks)*np.exp(-tau*np.sum(1/uv,axis=1))
    c=symmetric_table(mu,K,uv,False)
    return b,c

def controls():
    mu,w=nodes(64);rng=np.random.default_rng(2810)
    uv=rng.uniform(.04,.99,(4096,2));ph=rng.uniform(0,2*PI,len(uv))
    weight=np.array([.2,.35,.3,.15]);taus=np.array([0.,.06,.35,1.1])
    omega=np.array([.72,.82,.92]);kd=np.array([.04,.05,.06]);ks=np.array([.75,.49,.25])
    for correlated in [False,True]:
        a=np.array([.22,.22,.22,.22]) if not correlated else np.array([.13,.23,.4,.6])
        exact=[];means=[];blend=[];joint=[];factor=[]
        for ch in range(3):
            BC=[eval_class(mu,kernel(mu,w,t,omega[ch],r,kd[ch],ks[ch]),uv,ph,t,r,kd[ch],ks[ch]) for t,r in zip(taus,a)]
            br=np.stack([bc[0] for bc in BC]);cr=np.stack([bc[1] for bc in BC])
            target=weight@(br+cr)
            # Collapse all to mean thickness, or physically average dust correction but incorrectly decorrelate base roughness.
            mt=weight@taus;ma=weight@a
            k=kernel(mu,w,mt,omega[ch],ma,kd[ch],ks[ch])
            bb,cc=eval_class(mu,k,uv,ph,mt,ma,kd[ch],ks[ch])
            means.append(bb+cc);exact.append(target)
            base=substrate(uv[:,1],uv[:,0],ph,ma,kd[ch],ks[ch])
            lap=weight@np.exp(-taus[:,None]*np.sum(1/uv,axis=1)[None,:])
            # Correct aggregate correction lookup: exact positive area mixture, then log-bilinear packed 16x16.
            X=.035+.96*(1-np.cos(np.linspace(0,PI,16)))/2
            grid=np.stack(np.meshgrid(X,X,indexing='ij'),-1)
            kt=sum(p*kernel(mu,w,t,omega[ch],r,kd[ch],ks[ch]) for p,t,r in zip(weight,taus,a))
            table=symmetric_table(mu,kt,grid).astype(np.float16).astype(float)
            cor=symmetric_table(X,table,uv)
            joint.append(weight@br+cor)
            factor.append(base*lap+cor)
            blend.append((1-weight[1:].sum())*base+weight[1:].sum()*omega[ch]/PI)
        target=np.stack(exact)
        print('patches correlated=',correlated,'mean-tau/mapped/joint/factor rel',
              *[rel(np.stack(x),target) for x in [means,blend,joint,factor]],flush=True)
    # Valid interior convergence separate from extreme Gauss-node behavior.
    for tau,o,a,kd0,ks0 in [(.04,.7,.15,0,.85),(.6,.9,.45,0,.85),(3.2,.97,.3,.1,.65)]:
        A=[]
        for n,m,nph in [(48,160,384),(64,320,768),(96,640,1024)]:
            u,v=nodes(n);C,_,F=layered(u,v,tau,o,a,kd0,ks0,m=m,nphi=nph)
            A.append(symmetric_table(u,C,uv))
        print('interior convergence',tau,rel(A[0],A[-1]),rel(A[1],A[-1]),
              np.max(abs(A[1]-A[-1])/A[-1]),flush=True)
    # Directional HG scattering: for each phi bin report scattered azimuthal deviations.
    for g in [-.6,0,.6]:
        N=300000
        mo,p,sc,W=walk(.3,.8,.3,0,.6,.35,N,4105,g=g)
        H=np.histogram2d(mo[sc],p[sc],bins=(8,12),range=((0,1),(0,2*PI)),weights=W[sc])[0]/N
        avg=np.mean(H,axis=1,keepdims=True)
        print('phase',g,'azimuth-constant relative residual',rel(np.broadcast_to(avg,H.shape),H),'scattered energy',H.sum(),flush=True)

def visual():
    N=112;u=(np.arange(N)+.5)/N*2-1;xx,yy=np.meshgrid(u,-u);z=np.sqrt(np.maximum(0,1-xx*xx-yy*yy))
    normal=np.stack([xx,yy,z],-1);mask=(xx*xx+yy*yy<.985**2)
    light=np.array([.75,.25,.61]);light/=np.linalg.norm(light)
    view=np.array([0.,0.,1.])
    mi=normal@light;mo=z
    mask &= (mi>.04)&(mo>.04)
    # Exact azimuth cosine using projected directions
    cp=(light@view-mi*mo)/np.maximum(np.sqrt(np.maximum(0,1-mi*mi))*np.sqrt(np.maximum(0,1-mo*mo)),1e-9)
    ph=np.arccos(np.clip(cp,-1,1))[mask]
    uv=np.stack([np.clip(mo[mask],.04,.99),np.clip(mi[mask],.04,.99)],1)
    # Curved display uses locally planar slabs (not curvature transport).
    tau=.35;omega=[.82,.72,.56];kd=[.02,.02,.02];ks=[.84,.55,.29];alpha=.21
    mu,w=nodes(64);mix=.5+.45*np.sin(9*xx[mask]+5*yy[mask])*np.cos(14*yy[mask])
    panels=[np.zeros((N,N,3))+.018 for _ in range(4)]
    for j in range(3):
        K,K1,_=layered(mu,w,tau,omega[j],alpha,kd[j],ks[j],m=320,nphi=512)
        bare=substrate(uv[:,1],uv[:,0],ph,alpha,kd[j],ks[j]);B=bare*np.exp(-tau*np.sum(1/uv,axis=1))
        true=B+symmetric_table(mu,K,uv)
        first=B+symmetric_table(mu,K1,uv)
        x=.035+.96*(1-np.cos(np.linspace(0,PI,8)))/2
        grid=np.stack(np.meshgrid(x,x,indexing='ij'),-1)
        c=symmetric_table(x,symmetric_table(mu,K,grid).astype(np.float16).astype(float),uv)
        # same explicit patch coverage for all variants; conventional blend dust color + bare.
        for p,Kt in zip(panels,[bare,omega[j]/PI,true,B+c]):
            p[:,:,j][mask]=((1-mix)*bare+mix*Kt)*mi[mask]
    strips=np.concatenate(panels,axis=1)
    # display tone curve, not used in metrics
    arr=np.uint8(np.clip((strips/(.8+strips))**(1/2.2)*255,0,255))
    img=Image.fromarray(arr);buf=io.BytesIO();img.save(buf,format='PNG')
    b64=base64.b64encode(buf.getvalue()).decode()
    labels=['bare metal','diffuse blend','full slab adding','8x8 positive correction']
    print('SVG_BEGIN')
    print('<svg xmlns="http://www.w3.org/2000/svg" width="896" height="256" viewBox="0 0 896 256"><rect width="896" height="256" fill="#202020"/><image href="data:image/png;base64,'+b64+'" x="0" y="22" width="896" height="224"/>'+''.join('<text x="'+str(i*224+112)+'" y="17" fill="white" text-anchor="middle" font-size="13">'+l+'</text>' for i,l in enumerate(labels))+'</svg>')
    print('SVG_END')
if __name__=='__main__':
    controls();visual()

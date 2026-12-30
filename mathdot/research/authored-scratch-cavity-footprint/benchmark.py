"""Moving projected footprints, strong full-groove and normal-map controls."""
from model import *
from PIL import Image
import io,base64
def norm(a,b):return np.linalg.norm(a-b)/max(np.linalg.norm(b),np.sqrt(b.size)*.001)
def rms(a,b):return np.sqrt(np.mean((a-b)**2))
def get_angles(scene,i,N=48):
    t=2*PI*i/N
    # local coordinate cross, normal, groove-axial. Smooth motion, no artificial random flicker.
    cross=.38+.24*np.sin(t*.85+.4);axial=.24*np.cos(t+.3)
    V=unit(np.array([cross,1.,axial]))
    if scene=='retro':
        L=unit(np.array([V[0]+.11*np.sin(t*1.5),V[1],-V[2]+.045*np.cos(t)]))
        sig=.035;ambient=0.
    elif scene=='spec':
        F=flat(V);L=unit(F+np.array([.14*np.sin(t*1.4),0,.09*np.cos(t*1.1)]))
        sig=.065;ambient=0.
    else:
        L=unit(np.array([.5*np.sin(t),1.,.5*np.cos(.8*t)]))
        sig=.35;ambient=.72
    return V,L,sig,ambient
def ggx_samples(V,n,at,ab,uv):
    # Strong normalized anisotropic specular microfacet approximation under same light.
    T=np.array([0.,0.,1.]);B=unit(np.cross(T,n))
    v=V
    r=np.sqrt(uv[:,0]/np.maximum(1e-20,1-uv[:,0]));phi=2*PI*uv[:,1]
    H=unit(n[None,:]+(at*r*np.cos(phi))[:,None]*T+(ab*r*np.sin(phi))[:,None]*B)
    vh=H@v;nh=H@n;L=2*vh[:,None]*H-v
    nv=max(1e-12,v@n);nl=L@n;vt=v@T;vb=v@B;lt=L@T;lb=L@B
    x=np.sqrt(1+((at*vt)**2+(ab*vb)**2)/(nv*nv));y=np.sqrt(1+((at*lt)**2+(ab*lb)**2)/np.maximum(nl*nl,1e-20));G=2/(x+y)
    W=np.where((vh>0)&(nl>0),G*vh/np.maximum(1e-20,nv*nh),0.)
    return L,W
def ggx_oracle(g,V,L,sigma,ambient,moment,uv):
    # Exact view-dependent first-hit normal mip moments, more generous than ordinary static normal mips.
    n=unit(moment[9:12]);meanSlope=n[0]/max(n[1],1e-8)
    std=np.sqrt(max(0.,moment[12]-meanSlope*meanSlope))
    cand=[]
    for at in [.025,.08,.2]:
        for s in [.45,1.,2.]:
            ab=np.clip(np.sqrt(.025**2+(s*std)**2),.025,1.)
            LL,w=ggx_samples(V,n,at,ab,uv)
            # Optimistic energy compensation: normalize angular scattering to constant reflectance.
            cand.append(np.array(g.rho)*np.sum(w*light(LL,L,sigma,False,ambient))/max(w.sum(),1e-30))
    return np.array(cand)
def coverage_only(bounds,vals,g,moment):
    # Strong exact whole-groove multi-bounce angular response times exact footprint coverage.
    f=np.diff(bounds)@vals[:,:3]
    base=vals[0,:3];avg=(f-(1-g.width)*base)/g.width
    return base*(1-moment[13])+avg*moment[13]
def run(kinds=None):
    chosen=[g for g in catalog() if kinds is None or g.name in kinds]
    uv=qmc.Sobol(2,scramble=True,seed=410).random_base2(11)
    maxerr=0.;dense=[];records={}
    widths=[.025,.12,.5,2.,8.,25.]
    for g in chosen:
        for scene in ['retro','spec','ambient']:
            dat={}
            for width in widths:
                rows=[]
                for i in range(48):
                    V,L,sig,ambient=get_angles(scene,i)
                    center=(.44+i*.017+.1*np.sin(i*.16))%1
                    # Projection width from an oriented pixel parallelogram, both nonzero generally.
                    angle=.2+.95*np.sin(i*.067+.15)
                    a=width*abs(np.cos(angle));b=width*.68*abs(np.sin(angle))
                    bounds,vals,Q=intervals(g,V,L,sig,False,ambient)
                    ref=filter_cdf(bounds,vals,center,a,b);pred=filter_prefix(bounds,vals,center,a,b)
                    maxerr=max(maxerr,np.max(abs(ref-pred)))
                    whole=coverage_only(bounds,vals,g,ref)
                    sampled=[brute(g,V,L,center,a,b,sig,N,False,seed=100+i,ambient=ambient) for N in [16,64,256]]
                    # Strong deterministic Gauss-weighted angular GGX fit choices. Tune global choice using even-frame references only.
                    ggx=ggx_oracle(g,V,L,sig,ambient,ref,uv)
                    rows.append([ref[:3],pred[:3],whole,ref[3:6],ref[6:9],*sampled,ggx])
                    if i%16==0 and width in [.025,.5,8.]:
                        exact_ray=brute(g,V,L,center,a,b,sig,2**15,False,seed=987+i,ambient=ambient)
                        dense.append(np.max(abs(exact_ray-ref[:3])))
                R=np.array([r[0] for r in rows]);G=np.array([r[-1] for r in rows])
                # Fitted per-scene angular roughness family (view-dependent moments), train even frames, test odd.
                train=np.arange(48)%2==0;test=~train
                pick=np.argmin(np.sum((G[train]-R[train,None,:])**2,axis=(0,2)))
                P=np.array([r[1:-1] for r in rows]);P=np.concatenate([P,G[:,pick,None,:]],axis=1)
                keys=['prefix','wholegroove','singleescape','normalsequence','sobol16','sobol64','sobol256','nativefit']
                for j,k in enumerate(keys):
                    # Full sequence error for nonfitted; heldout odd sequence for all on apples metric.
                    e=norm(P[test,j],R[test]);delta=np.diff(P[:,j],axis=0);dr=np.diff(R,axis=0);de=norm(delta,dr)
                    records[(g.name,scene,width,k)]=(e,de,rms(P[test,j],R[test]))
                print(g.name,scene,width,'heldout L2 (denominator floor .001 RMS)',
                      ' '.join('%s=%.6g'%(k,records[(g.name,scene,width,k)][0]) for k in keys),
                      'temporal', ' '.join('%s=%.6g'%(k,records[(g.name,scene,width,k)][1]) for k in keys),
                      'absolute RMS', ' '.join('%s=%.6g'%(k,records[(g.name,scene,width,k)][2]) for k in keys),'fitted choice',pick,'max',R.max(),flush=True)
                dat[width]=(R,P)
    print('max prefix vs exact CDF',maxerr,'independent 32768 subpixel controls',len(dense),'max/mean',max(dense),np.mean(dense),flush=True)
    # Summary across materials, avoid averaging relative metrics as absolute errors: report medians only.
    for scene in ['retro','spec','ambient']:
        for width in widths:
            print('MEDIAN',scene,width,
                  ' '.join(k+'=%.5g/%.5g/%.5g'%tuple(np.median([records[(g.name,scene,width,k)] for g in chosen],axis=0))
                           for k in ['prefix','wholegroove','singleescape','normalsequence','sobol16','sobol64','sobol256','nativefit']),flush=True)
if __name__=='__main__':
    import sys
    run(sys.argv[1:] or None)

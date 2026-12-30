"""Forward caustic/singular integration: chord radius cancels sphere coarea Jacobian."""
import numpy as np
from scipy.optimize import nnls
from model import *
def chord_dirs(D,nr=24,np_=48,nq=3):
    x,w=leggauss(nq)
    r=(np.arange(nr)[:,None]+(x+1)[None,:]/2)*2/nr
    p=(np.arange(np_)[:,None]+(x+1)[None,:]/2)*2*PI/np_
    R=np.broadcast_to(r[:,None,:,None],(nr,np_,nq,nq));P=np.broadcast_to(p[None,:,None,:],R.shape)
    U=unit(np.array([0.,0.,1.])-D*D[2]);W=np.cross(D,U)
    V=(1-R*R/2)[...,None]*D+R[...,None]*np.sqrt(np.maximum(0,1-R*R/4))[...,None]*(np.cos(P)[...,None]*U+np.sin(P)[...,None]*W)
    return V.reshape(-1,3),R,np.outer(w,w)/4*4*PI/(nr*np_)
def chord_raster(x,R,W):
    shape=R.shape
    # dOmega = r dr dphi, cancellation exact against 1/r factor. No sample at r=0.
    return np.sum(x.reshape(*shape,*x.shape[1:])*(W[None,None,:,:]*R).reshape(shape+(1,)*(x.ndim-1)),axis=(2,3))

def card_basis(D,V,R,W):
    # Oracle fit to same outgoing integrated bins. Native anisotropic card shape + Lambert/backlight.
    L=-D;N=unit(np.column_stack([V[:,:2],np.zeros(len(V))]));T=np.array([0.,0.,1.]);B=np.cross(N,T)
    nv=np.maximum(1e-8,np.sum(V*N,axis=1));nl=N@L;H=unit(V+L)
    nh=np.maximum(0,np.sum(H*N,axis=1));vh=np.clip(np.sum(V*H,axis=1),0,1)
    F=.05+.95*(1-vh)**5
    tv=V@T;tl=L@T;bv=np.sum(V*B,axis=1);bl=B@L;ht=H@T;hb=np.sum(H*B,axis=1)
    feat=[np.maximum(nl,0)/PI,(1-np.maximum(nl,0))/PI]
    for at,ab in [(.03,.15),(.05,.3),(.08,.18),(.12,.5),(.25,.6),(.35,.85),(.2,.2),(.5,.5)]:
        ggx=1/(PI*at*ab*np.maximum(((ht/at)**2+(hb/ab)**2+nh*nh)**2,1e-20))
        vis=.5/np.maximum(nl*np.sqrt((at*tv)**2+(ab*bv)**2+nv*nv)+nv*np.sqrt((at*tl)**2+(ab*bl)**2+nl*nl),1e-20)
        feat.append(np.where(nl>0,ggx*vis*F*nl,0.))
    return chord_raster(np.stack(feat,1),R,W).reshape(-1,len(feat))

def oracle_native(D,V,R,W,target,safe):
    M=card_basis(D,V,R,W);Y=target.sum(2).reshape(len(M),-1);valid=safe.ravel()
    out=np.empty_like(Y)
    for k in range(Y.shape[1]):out[:,k]=M@nnls(M[valid],Y[valid,k])[0]
    return out.reshape(target.shape[:2]+target.shape[3:])

def broad_lights(V,D):
    # By reciprocity, for fixed viewer -D, output direction of reciprocal experiment is light's outward direction.
    # Three authored smooth radiance lobes (backlight, side and broad white sky), not actual area visibility.
    directions=np.array([D,[-D[2],0,D[0]],[0,1.,0.]])
    return np.stack([.08+.92*np.exp(9*(V@u-1)) for u in directions],1)

def run():
    tab=build();nr,np_=24,48
    for k,tilt in [(30,0),(120,35),(300,65),(10,50)]:
        D=np.array([np.cos(np.deg2rad(tilt)),0,np.sin(np.deg2rad(tilt))])
        V,R,W=chord_dirs(D,nr,np_,3)
        val,bad=coarea(D,V,k,tab,128,'uniform');ref=chord_raster(val,R,W)
        V2,R2,W2=chord_dirs(D,nr,np_,5)
        val2,_=coarea(D,V2,k,tab,128,'uniform');ref2=chord_raster(val2,R2,W2)
        refmc=mc(D,k,.1,2**20,903+k+tilt,nz=nr,np_=np_,chord=True)
        # q>0.2 bin guard; no arbitrary point clamp or center approximation in forward bins.
        safe=np.broadcast_to((np.arange(nr)[:,None]*2/nr>=.20),(nr,np_))
        print('chord',k,tilt,'quadrature3to5 all/safe',rel(ref,ref2),rel(ref[safe],ref2[safe]),
            'ref5/MC all/safe',rel(ref2.sum(2),refmc.sum(2)),rel(ref2[safe].sum(1),refmc[safe].sum(1)),
            'max relative projected mass',np.max(abs(ref2.sum((0,1,2))-refmc.sum((0,1,2)))/refmc.sum((0,1,2))),flush=True)
        # same quadrature as reference for purely orientation integration comparison; 5x5 chord angular bin ref.
        for n in [1,3,5,9]:
            y,_=coarea(D,V2,k,tab,n,'gh');rr=chord_raster(y,R2,W2)
            print('  taps',n,'all/safe',rel(rr,ref2),rel(rr[safe],ref2[safe]),'masserror',
                  np.max(abs(rr.sum((0,1,2))-ref2.sum((0,1,2)))/ref2.sum((0,1,2))),flush=True)
            if n==5:
                lt=broad_lights(V2,D)
                broad=np.stack([chord_raster(val2*lt[:,j,None,None,None],R2,W2).sum((0,1,2)) for j in range(3)])
                candidate=np.stack([chord_raster(y*lt[:,j,None,None,None],R2,W2).sum((0,1,2)) for j in range(3)])
                print('  broad reciprocal 3 smooth lights relative RMS',rel(candidate,broad),flush=True)
        # Optimistic card fit on safe bins. Compare shape, not exact native radiometric convention.
        native=oracle_native(D,V2,R2,W2,ref2,safe)
        print('  native card 10 basis oracle safe total RGB error',rel(native[safe],ref2[safe].sum(1)),flush=True)
        print('  light palette projected escape',ref2.sum((0,1,2))[0],'MC',refmc.sum((0,1,2))[0],flush=True)
if __name__=='__main__':run()

"""Authored tangent mixture and narrow optical bandwidth controls, numerical angular visual."""
import numpy as np
from scipy.optimize import brentq
from model import *
from compact import pack,fast
from chord import chord_dirs,chord_raster
from PIL import Image
import io,base64
def rot(a):
    a=np.deg2rad(a);return np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
def vmf_mean(k):return 1/np.tanh(k)-1/k
def run():
    T=build();rng=np.random.default_rng(2105);n=3072
    z=rng.uniform(-1,1,n);p=rng.uniform(-PI,PI,n);V=np.column_stack([np.sqrt(1-z*z)*np.cos(p),np.sqrt(1-z*z)*np.sin(p),z])
    D=np.array([.8,0,.6]);V=V[np.linalg.norm(D-V,axis=1)>.2]
    for delta in [5,15,30]:
        A=rot(delta);B=rot(-delta);Y1,_=coarea(A.T@D,V@A,120,T,128,'uniform');Y2,_=coarea(B.T@D,V@B,120,T,128,'uniform')
        k=brentq(lambda x:vmf_mean(x)-vmf_mean(120)*np.cos(np.deg2rad(delta)),.001,120.)
        Y,_=coarea(D,V,k,T,128,'uniform')
        mix=.5*(Y1+Y2)
        correlated=.5*(Y1[:,:,0,:]+Y2[:,:,3,:])
        deco=.25*(Y1[:,:,0,:]+Y1[:,:,3,:]+Y2[:,:,0,:]+Y2[:,:,3,:])
        print('tilt bimodal +/-',delta,'moment matched kappa',k,'single vMF error',rel(Y,mix),
              'same geometry, but incorrectly decorrelated light/dark pigment',rel(deco,correlated),flush=True)
    tight=build(sigma=.015,N=16384,nmu=97,nphi=2048)
    for k,tilt in [(30,0),(120,35),(300,65)]:
        D=np.array([np.cos(np.deg2rad(tilt)),0,np.sin(np.deg2rad(tilt))])
        safe=V[np.linalg.norm(V-D,axis=1)>.2]
        r,_=coarea(D,safe,k,tight,192,'uniform');r=r.sum(1)
        five,*_=fast(D,safe,k,tight,None,5,'gh')
        for size in [(17,65),(33,129),(65,257)]:
            P=pack(tight,*size,'angle');x,*_=fast(D,safe,k,tight,P,5,'gh')
            print('narrow azimuth',k,tilt,size,'exact local five / packed five',rel(five,r),rel(x,r),flush=True)
    D=np.array([np.cos(.61),0,np.sin(.61)]);V,R,W=chord_dirs(D,32,64,3)
    a,_=coarea(D,V,120,T,128,'uniform');ref=chord_raster(a,R,W)
    s=sep_oracle(ref);y,_=coarea(D,V,120,T,5,'gh');cand=chord_raster(y,R,W)
    panels=[]
    for palette in [1,2,4]:
        A=[Z.sum(2)[:,:,palette,:] for Z in [s,ref,cand]]
        maxv=max(np.max(x) for x in A)
        panels.append(np.concatenate([np.clip(x/maxv,0,1)**.42 for x in A],axis=1))
    im=Image.fromarray(np.uint8(np.concatenate(panels,axis=0)*255))
    buf=io.BytesIO();im.save(buf,format='PNG');payload=base64.b64encode(buf.getvalue()).decode()
    print('SVG_BEGIN')
    print('<svg xmlns="http://www.w3.org/2000/svg" width="900" height="470"><rect width="900" height="470" fill="#20242b"/><image href="data:image/png;base64,'+payload+'" x="48" y="28" width="840" height="420"/>'+''.join('<text x="'+str(48+i*280+140)+'" y="18" text-anchor="middle" font-size="13" fill="white">'+l+'</text>' for i,l in enumerate(['oracle separable','joint coarea reference','five conditional taps']))+''.join('<text x="10" y="'+str(95+i*140)+'" fill="white" font-size="9">'+x+'</text>' for i,x in enumerate(['warm','brown','dyed']))+'</svg>')
    print('SVG_END')
if __name__=='__main__':run()

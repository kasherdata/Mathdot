# cobbles: 2 m tile, 2048 px; and heights from every normal map
import bpy,numpy as np
from scipy.ndimage import gaussian_filter as G
from scipy.spatial import cKDTree
from scipy.fft import fft2,ifft2
N=2048; r=np.random.default_rng(5); n=15
def noise(b,seed):
    q=np.random.default_rng(seed).normal(size=(N,N)).astype('f'); q=G(q,b,mode='wrap'); return q/q.std()
iy,ix=np.mgrid[:n,:n]; pts=np.stack([(ix+.5*(iy%2)+.5+r.uniform(-.24,.24,(n,n)))/n,(iy+.5+r.uniform(-.2,.2,(n,n)))/n],-1).reshape(-1,2)%1
n0=len(pts); allp=np.concatenate([pts+[i,j] for i in(-1,0,1) for j in(-1,0,1)]); 
y,x=np.mgrid[:N,:N]; p=np.stack([(x+.5)/N+.004*noise(40,1),(y+.5)/N+.004*noise(40,2)],-1).reshape(-1,2)
d,k=cKDTree(allp).query(p,2,workers=4); a,b=allp[k[:,0]],allp[k[:,1]]; e=(((b-a)*((a+b)/2-p)).sum(-1)/np.linalg.norm(b-a,axis=-1)).reshape(N,N)*2000 # mm to border
c=(k[:,0]%n0).reshape(N,N); off=(p-a).reshape(N,N,2)*2
s=np.clip((e-4)/38,0,1); dome=np.sqrt(np.clip(1-(1-s)**2,0,1)); top=r.uniform(-4,0,n0)[c]+(off*r.normal(0,.035,(n0,2))[c]).sum(-1)*1000
h=np.where(e>4,-24+dome*(24+top)*1.0,-24)+(.5*noise(3,3)+.9*noise(12,4)+.2*noise(1,5))*np.clip(e/10,.4,1)
h=G(h,.8,mode='wrap'); h=h-h.max(); D=30.; H=np.clip(1+h/D,0,1).astype('f')
px=2000/N; dx=(np.roll(H,-1,1)-np.roll(H,1,1))*D/2/px; dy=(np.roll(H,-1,0)-np.roll(H,1,0))*D/2/px; nm=np.stack([-dx,-dy,np.ones_like(dx)],-1); nm/=np.linalg.norm(nm,axis=-1,keepdims=True)
tone=r.uniform(.75,1.2,n0)[c][...,None]*(np.array([.30,.275,.245])+r.normal(0,.016,(n0,3))[c])*(1+.07*noise(2,7)+.06*noise(18,8))[...,None]; j=np.clip((e-3)/9,0,1)[...,None]; al=np.clip(tone*j+np.array([.13,.105,.08])*(1-j),.02,.9)
def sv(n,a,ext,cs='Non-Color'):
    q=np.ones((*a.shape[:2],4),'f'); q[...,:3]=a if a.ndim==3 else a[...,None]; i=bpy.data.images.new(n,a.shape[1],a.shape[0],float_buffer=ext=='exr'); i.colorspace_settings.name='Non-Color'; i.pixels.foreach_set(q.ravel()); i.filepath_raw=f'/tmp/w/tx/{n}.{ext}'; i.file_format='OPEN_EXR' if ext=='exr' else 'PNG'; i.save()
import os; os.makedirs('/tmp/w/tx',exist_ok=True)
sv('cob_h',H,'exr'); sv('cob_n',nm*.5+.5,'png'); sv('cob_c',np.where(al<.0031,al*12.92,1.055*al**(1/2.4)-.055),'png')

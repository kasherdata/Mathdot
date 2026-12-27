from sky import *
from PIL import Image
psi=np.load('/tmp/m19/sky.npz')['psi'];f=np.array([.55,.62,-1]);f/=np.linalg.norm(f);x=np.cross(f,[0,1,0]);x/=np.linalg.norm(x);y=np.cross(x,f);t=np.tan(np.radians(35))
u,v=np.meshgrid(((np.arange(480)+.5)/480*2-1)*t*480/270,-((np.arange(270)+.5)/270*2-1)*t);d=u[...,None]*x+v[...,None]*y+f;d/=np.linalg.norm(d,axis=2)[...,None];m=d[...,1]>.01;rows=[]
for s in(-5.5,-1.5,2.5,9.5,45):
    T=np.zeros((270,480,3));T[m]=full(*parts(np.arcsin(d[...,1][m]),np.arctan2(d[...,0][m],-d[...,2][m]),np.radians(s),psi));L=lambda k:np.fromfile('/tmp/m19/o/sky_%s_%s.f'%(s,k),np.float32).reshape(270,480,3).astype(float)
    e=T[m].mean();p=lambda a:(1-np.exp(-np.maximum(a,0)/e*.8))**(1/2.2);db=lambda a:-10*np.log10(np.mean((p(a)[m]-p(T)[m])**2));P=L('physical');P=P*min((np.mean((p(P*k)[m]-p(T)[m])**2),k) for k in e/max(P[m].mean(),1e-9)*np.exp(np.linspace(-1.5,1.5,41)))[1]
    print('sun',s,'table %.1f dB'%db(L('table')),'PhysicalSky, best brightness %.1f dB'%db(P));rows.append(np.vstack([p(q)*m[...,None] for q in(T,P,L('table'))]))
Image.fromarray((np.hstack([r[::2,::2] for r in rows])*255).astype('u1')).save('/tmp/m19/k.png')

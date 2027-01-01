from refl import *
from multiprocessing import Pool
RR=[.2,.35,.5,.65,.8];p=((np.arange(128)+.5)/128*2-1)/.98;X_,Y_=np.meshgrid(p,-p);r2=X_**2+Y_**2;m=r2<.97;N=np.stack([X_[m],Y_[m],np.sqrt(1-r2[m])],1);v=N[:,2]
T=np.stack([(v),],1);X=np.cross(np.cross(N,[0,0,1.]),N);X=np.where(np.linalg.norm(X,axis=1)[:,None]>1e-6,X,[1,0,0]);X/=np.linalg.norm(X,axis=1)[:,None];Y=np.cross(N,X)  # view = cos*N + sin*X
def tru(a):
    e,k=a;I=np.roll(np.fromfile('g/%s.env'%e,'f4').reshape(128,256,3),128,1);r=RR[k];n=768;H=half(r,n);V0=np.stack([np.sqrt(1-v*v),0*v,v],1);o=0;w=0
    for h in H:
        d=V0@h;L=2*d[:,None]*h-V0;q=np.where((L[:,2]>0)&(d>0),V(np.maximum(L[:,2],1e-6),v,r)*L[:,2]*np.maximum(d,0)/h[2],0);o=o+q[:,None]*look(I,L[:,:1]*X+L[:,1:2]*Y+L[:,2:]*N);w=w+q
    return o/w[:,None]
G=lambda s,k:np.fromfile('o/ref_%s.f'%s,np.float32).reshape(128,640,3)[:,k*128:k*128+128][m]
if __name__=='__main__':
    E=['quarry','venice','pedest'];J=[(e,k) for e in E for k in range(5)]
    with Pool(4) as q:TT=dict(zip(J,q.map(tru,J,1)))
    db=lambda a,b:-10*np.log10(np.mean((tm(a)-tm(b))**2));pic=np.zeros((3*128,640,3))
    for e in E:print(e,'roughness',RR,'today',[round(float(db(G(e+'_old',k)/G('white_old',k),TT[e,k])),1) for k in range(5)],'new',[round(float(db(G(e+'_new',k)/G('white_new',k),TT[e,k])),1) for k in range(5)])
    for k in range(5):
        for j,a in enumerate((TT['quarry',k],G('quarry_old',k)/G('white_old',k),G('quarry_new',k)/G('white_new',k))):q=np.zeros((128,128,3));q[m]=tm(a*1.2);pic[j*128:j*128+128,k*128:k*128+128]=q
    from PIL import Image;Image.fromarray((pic*255).astype('u1')).save('r.png')

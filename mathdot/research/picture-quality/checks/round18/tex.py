# same texture reads, better texels: choose the texels so that the graphics card's own bilinear read comes closest to the master image
import numpy as np,glob,sys
from PIL import Image
import etcpak,texture2ddecoder as td
dec=lambda x:np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4);enc=lambda x:np.where(x<=.0031308,12.92*x,1.055*np.maximum(x,1e-9)**(1/2.4)-.055)
def load(p,N=512):
    a=np.asarray(Image.open(p).convert('RGB')).astype(float)/255;k=min(a.shape[0],a.shape[1]);n=min(N if k<1024 else 1024,k//256*256);return dec(a[:n,:n])
def up(n,f,sh=0.):  # bilinear read of n texels at n*f points, wrapping
    x=(np.arange(n*f)+.5)/f-.5-sh;i=np.floor(x).astype(int);w=x-i;U=np.zeros((n*f,n));r=np.arange(n*f);U[r,i%n]+=1-w;U[r,(i+1)%n]+=w;return U
def box(n,f):return np.kron(np.eye(n),np.ones((1,f))/f)
def lanc(n,f,a=3):
    d=((np.arange(n)+.5)*f)[:,None]-(np.arange(n*f)+.5);d=(d+n*f/2)%(n*f)-n*f/2;x=d/f;w=np.sinc(x)*np.sinc(x/a)*(abs(x)<a);return w/w.sum(1)[:,None]
ap=lambda A,x:np.einsum('ij,jkc->ikc',A,x,optimize=True);sep=lambda A,x:ap(A,ap(A,x).swapaxes(0,1)).swapaxes(0,1)
def fit(U,G,T0,it=60):  # least squares with texels held inside 0..1
    A=U.T@U;L=np.linalg.eigvalsh(A)[-1]**2;B=sep(U.T,G);x=np.clip(T0,0,1);y=x;t=1
    for _ in range(it):z=np.clip(y-(sep(A,y)-B)/L,0,1);t2=(1+(1+4*t*t)**.5)/2;y=z+(t-1)/t2*(z-x);x,t=z,t2
    return x
q8=lambda T:dec(np.round(enc(np.clip(T,0,1))*255)/255)
def bc7(T):
    a=(np.round(enc(np.clip(T,0,1))*255)).astype(np.uint8);h,w=a.shape[:2];r=np.dstack([a,np.full((h,w),255,np.uint8)]);c=etcpak.compress_bc7(r.tobytes(),w,h,None) if hasattr(etcpak,'compress_bc7') else None
    o=np.frombuffer(td.decode_bc7(c,w,h),np.uint8).reshape(h,w,4)[:,:,[2,1,0]];return dec(o/255)
psnr=lambda a,b:-10*np.log10(((enc(np.clip(a,0,1))-enc(np.clip(b,0,1)))**2).mean())
if __name__=='__main__':
    R=[]
    for p in sorted(glob.glob('/tmp/m18/tex/*')):
        try:G=load(p)
        except Exception as e:print(p,e);continue
        row=[]
        for f in(2,4):
            n=G.shape[0]//f;U=up(n,f);b=sep(box(n,f),G);l=np.clip(sep(lanc(n,f),G),0,1);o=fit(U,G,l);Us=up(n,f,.21);s=np.clip(sep(np.linalg.pinv(Us),G),0,1);r=lambda T,V=U:psnr(sep(V,T),G)
            # bicubic spline with its own best texels: four reads
            x=(np.arange(n*f)+.5)/f-.5;i=np.floor(x).astype(int);w=x-i;C=np.zeros((n*f,n))
            for k,v in enumerate([(1-w)**3/6,(4-6*w**2+3*w**3)/6,(1+3*w+3*w*w-3*w**3)/6,w**3/6]):C[np.arange(n*f),(i-1+k)%n]+=v
            c=fit(C,G,l,150)
            row+=[r(q8(b)),r(q8(l)),r(q8(o)),r(q8(s),Us),r(q8(c),C),r(bc7(b)),r(bc7(l)),r(bc7(o))]
        R.append(row);print(p.split('/')[-1][:22].ljust(22),G.shape[0],np.round(row,2))
    print('average',np.round(np.mean(R,0),2));print('columns, for 2x then 4x zoom: box, lanczos, fitted, shifted, cubic 4 reads (fitted) | BC7: box, lanczos, fitted')

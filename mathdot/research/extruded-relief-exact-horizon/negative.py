import numpy as np
rng=np.random.default_rng(219)
N=64;xk=np.arange(N)/N;h=.08*np.cos(2*np.pi*xk)+.02*np.sin(6*np.pi*xk)
def sample(x):
 k=np.floor(N*x).astype(int);t=N*x-k;return h[k%N]*(1-t)+h[(k+1)%N]*t
def horizon(x):
 i=np.floor(x*N).astype(int);z=sample(x)
 j=i[:,None]+np.arange(1,N+1)[None,:];d=j/N-x[:,None];p=np.maximum(0,np.max(np.divide(h[j%N]-z[:,None],d,out=np.full_like(d,-np.inf),where=d>0),1))
 j=i[:,None]-np.arange(N)[None,:];d=x[:,None]-j/N;m=np.maximum(0,np.max(np.divide(h[j%N]-z[:,None],d,out=np.full_like(d,-np.inf),where=d>0),1));return p,m
n=6000;x=rng.uniform(.001,.999,n);y=rng.uniform(0,1,n);az=rng.uniform(0,2*np.pi,n);el=rng.uniform(.015,.8,n);lx=np.cos(az)*np.cos(el);ly=np.sin(az)*np.cos(el);lz=np.sin(el)
p,m=horizon(x);pred=lz>=p*np.maximum(lx,0)+m*np.maximum(-lx,0)
for amp in [0,.005,.02,.05,.10]:
 z0=sample(x)+amp*np.sin(2*np.pi*y)
 # Lipschitz and max height determine finite ray range; dense sample comparison is not certified
 dist=(h.max()+amp-z0)/lz
 frac=np.linspace(1e-7,1,2048)
 errors=miss=leak=0
 for k in range(0,n,100):
  ii=slice(k,k+100);d=dist[ii,None]*frac
  z=sample(x[ii,None]+lx[ii,None]*d)+amp*np.sin(2*np.pi*(y[ii,None]+ly[ii,None]*d))
  ray=z0[ii,None]+lz[ii,None]*d
  vis=~np.any(z>ray+1e-10,axis=1)
  miss+=np.count_nonzero(~pred[ii]&vis);leak+=np.count_nonzero(pred[ii]&~vis)
 print('orthogonal perturbation amp',amp,'false shadow',miss,'false light',leak)
# explicit phase minification: at varying footprint widths, integrating true shadowed Lambert vs evaluating mean slope and mean horizon
Lx=np.cos(.2);Lz=np.sin(.2);rows=[]
for width in [1/128,1/32,1/8,1/2,1]:
 center=np.linspace(0,1,257,endpoint=False);x=(center[:,None]+width*np.linspace(-.5,.5,512)[None,:]).ravel()
 hp,hm=horizon(x);i=np.floor(N*x).astype(int);s=(h[(i+1)%N]-h[i%N])*N
 diff=np.maximum(0,(Lz-s*Lx)/np.sqrt(1+s*s));vis=Lz>=hp*Lx
 ref=(diff*vis).reshape(257,512).mean(1)
 sm=s.reshape(257,512).mean(1);pm=hp.reshape(257,512).mean(1);d=np.maximum(0,(Lz-sm*Lx)/np.sqrt(1+sm*sm))
 approx=d*(Lz>=pm*Lx)
 print('width',width,'mean horizon/slope MAE',np.mean(abs(approx-ref)),'max',np.max(abs(approx-ref)),'true avg',ref.mean(),'approx avg',approx.mean())

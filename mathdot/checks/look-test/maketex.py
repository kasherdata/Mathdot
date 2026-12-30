# Own procedural textures: plaster, stone tiles, fabric. No outside source.
import sys
import numpy as np
from PIL import Image
OUT=sys.argv[1]; rng=np.random.default_rng(7); N=1024
def fbm(n,octs,p=.55,s0=4):
    out=np.zeros((n,n));a=1
    for o in range(octs):
        f=s0*2**o
        if f>n: break
        g=rng.random((f,f)); 
        y=np.arange(n)*f/n; i=y.astype(int); t=y-i; t=t*t*(3-2*t); j=(i+1)%f
        A=g[i][:,i]*(1-t)+g[i][:,j]*t; B=g[j][:,i]*(1-t)+g[j][:,j]*t
        out+=a*(A*(1-t[:,None])+B*t[:,None]); a*=p
    return (out-out.min())/(out.max()-out.min())
def nrm(h,k):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*k; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*k
    n=np.dstack([-dx,dy,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True); return n*.5+.5
def save(a,f): Image.fromarray((np.clip(a,0,1)*255+.5).astype('uint8')).save(OUT+'/'+f)
h=fbm(N,8); f=fbm(N,9,.8,16)
save(np.dstack([.80+.10*(h-.5)+.05*(f-.5),.74+.11*(h-.5)+.05*(f-.5),.64+.12*(h-.5)+.05*(f-.5)]),'plaster_c.png')
save(nrm(h*.5+f*.25,14),'plaster_n.png')
# tiles 4x4 with grout and per-tile tint
T=4; u=np.arange(N)/N*T; x,y=np.meshgrid(u,u); fx,fy=x%1,y%1
e=np.minimum(np.minimum(fx,1-fx),np.minimum(fy,1-fy)); g=np.clip((e-.008)/.018,0,1)
tint=rng.random((T,T))[y.astype(int),x.astype(int)]
b=.42+.16*(tint-.5)+.14*(h-.5)+.08*(f-.5)
save(np.dstack([b*1.06,b,b*.92])*(.45+.55*g)[...,None],'tile_c.png'); save(nrm(g*1.2+f*.18,6),'tile_n.png')
r=.55-.25*(1-f)*g; save(np.where(g<.9,.9,r),'tile_r.png')
w=(np.sin(np.arange(N)*2*np.pi*128/N)[:,None]*np.sin(np.arange(N)*2*np.pi*128/N)[None,:])*.5+.5
save(nrm(w,1.2),'cloth_n.png')

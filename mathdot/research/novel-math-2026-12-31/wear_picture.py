import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter as gf,map_coordinates as mc,zoom
z=np.load('wear.npz');n=384;L=48.;S=4;N=n*S
up=lambda a,o=1:np.clip(zoom(a,S,order=o),0,None)
bld=np.kron(z['bld'],np.ones((S,S)));wear=up(z['wear']);sh=up(z['sh'])
r=np.random.default_rng(0)
def fbm(s0,o,seed):
    r=np.random.default_rng(seed);a=np.zeros((N,N));w=1
    for k in range(o):
        g=gf(r.standard_normal((N,N)),s0/2**k,mode='wrap');a+=w*g/g.std();w*=.6
    return a/a.std()
big=fbm(60,3,1);med=fbm(12,4,2);fine=fbm(2.5,3,3);blade=gf(r.standard_normal((N,N)),(1.8,.5));blade/=blade.std()
ss=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
def ground(w):
    d=ss((w-.32+.09*med+.05*fine)/.16)      # bare earth
    y=ss((w-.12+.08*med)/.25)*(1-d)          # trampled grass
    grass=np.stack([.105+.018*big+.02*blade+.012*med,.165+.02*big+.035*blade+.015*med,.05+.008*blade],-1)
    dry=np.stack([.24+.03*blade+.02*med,.215+.03*blade+.02*med,.10+.015*blade],-1)
    dirt=np.stack([.30+.03*med+.025*fine,.225+.025*med+.02*fine,.15+.018*med+.015*fine],-1)*(1.0+.25*ss((w-.6)/.4))[...,None]
    c=grass*(1-y-d)[...,None]+dry*y[...,None]+dirt*d[...,None]
    hh=.05*(1-d)*(1+.35*blade)-.05*ss(w)+.006*fine+.008*med
    return np.clip(c,.01,1),hh
def shade(w,name):
    c,hh=ground(w);px=L/N;gy,gx=np.gradient(gf(hh,.7),px);nr=np.stack([-gx,-gy,np.ones_like(gx)],-1);nr/=np.linalg.norm(nr,axis=-1,keepdims=True)
    sun=np.array([.62,-.45,.64]);sun/=np.linalg.norm(sun)
    # sun shadow on ground
    t=np.arange(1,90)*.12;yy,xx=np.mgrid[0:N,0:N];sd=np.zeros((N,N),bool)
    for q in t:
        X=np.clip((xx+sun[0]*q/px).astype(int),0,N-1);Y=np.clip((yy+sun[1]*q/px).astype(int),0,N-1);sd|=bld[Y,X]>sun[2]*q
    sd=gf(1-sd.astype(float),1.5)
    ao=1-.45*gf((bld>0).astype(float),10)
    lit=np.clip((nr*sun).sum(-1),0,1)*sd
    col=c*(lit[...,None]*np.array([3.3,2.9,2.3])+(ao*(.55+.45*nr[...,2]))[...,None]*np.array([.55,.66,.85]))
    W,Hh=880,470;o=np.array([24,50.5,27.5]);f=np.array([0,-.76,-.74]);f/=np.linalg.norm(f);rt=np.array([1.,0,0]);u=np.cross(rt,f);u=u if u[2]>0 else -u
    a=((np.arange(W)+.5)/W*2-1)*.40;b=(1-(np.arange(Hh)+.5)/Hh*2)*.40*Hh/W
    d=f+a[None,:,None]*rt+b[:,None,None]*u;t=(5.2-o[2])/d[...,2];out=np.zeros((Hh,W,3));act=np.ones((Hh,W),bool)
    for k in range(240):
        p=o+d*t[...,None];X=(p[...,0]/px).astype(int);Y=(p[...,1]/px).astype(int);ins=(X>=0)&(Y>=0)&(X<N)&(Y<N);X=np.clip(X,0,N-1);Y=np.clip(Y,0,N-1);H=np.where(ins,bld[Y,X],0)
        g=act&(p[...,2]<=0)
        if g.any():
            cc=np.stack([mc(col[...,i],[p[...,1][g]/px-.5,p[...,0][g]/px-.5],order=1,mode='nearest') for i in range(3)],-1);out[g]=cc;act&=~g
        hb=act&(H>0)&(p[...,2]<=H)
        if hb.any():
            top=(H-p[...,2])[hb]<.12;v=np.where(top[:,None],np.array([.42,.17,.10])*(.8*3.0+.6),np.array([.50,.44,.35])*np.array([.75,.85,1.])*.9);v=v*(1+.05*med[Y[hb],X[hb]])[:,None];out[hb]=v;act&=~hb
        t=np.where(act,t+.11*1.0/np.linalg.norm(d,axis=-1),t)
        if not act.any():break
    out=np.clip(out*.95,0,None);out=out*(2.51*out+.03)/(out*(2.43*out+.59)+.14);im=Image.fromarray(np.uint8(255*np.clip(out,0,1)**(1/2.2)))
    im.save(name)
bare=lambda w:(w-.32+.09*med+.05*fine)/.16
fr=bld==0;target=ss(bare(wear))[fr].mean()
import sys
def match(w):  # same amount of bare earth in all three
    lo,hi=-1.,1.
    for _ in range(18):
        m=(lo+hi)/2
        if ss(bare(w+m))[fr].mean()<target: lo=m
        else: hi=m
    return w+m
k=sys.argv[1];w={'noise':lambda:match(.3+.2*big+.05*med),'short':lambda:match(sh),'soft':lambda:wear}[k]();print(k,'bare earth',round(float(ss(bare(w))[fr].mean()),3));shade(w,'g_%s.png'%k)

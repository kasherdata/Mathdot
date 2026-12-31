"""Does reusing last frame's shading still pay when a temporal upscaler follows?
Continuous test picture = albedo detail * light + highlight. Low-res frames are point sampled at a jittered
place (as FSR wants), an ideal accumulator (exact motion, optional color clamp) builds the full picture.
Compared at the same number of shaded pixels per frame:
  full     every low-res pixel shaded
  lower    fewer pixels rendered (the upscaler's next lower quality step), all of them shaded
  reuse    a changing share of 4x4 blocks keeps last frame's colors, moved along with the surface
  light    like reuse, but only the light is kept; the texture is read fresh
Error is against the exact picture (4x4 samples per output pixel) after 32 frames, mean of the last 8."""
import numpy as np, sys, json
from scipy.ndimage import map_coordinates
W,H=240,136
rng=np.random.default_rng(1)
def smooth(n,lo,hi,seed):
    r=np.random.default_rng(seed); a=r.random(n); f=r.uniform(lo,hi,n); th=r.uniform(0,2*np.pi,n)
    return a/np.sqrt((a*a).sum()),f*np.cos(th),f*np.sin(th),r.uniform(0,2*np.pi,n)
FINE=smooth(24,.12,.42,2)      # cycles per output pixel: real texture detail
BUMP=smooth(16,.05,.42,5)      # light changes over a normal map, scenes 'bump' and 'all'
def alb(x,y):
    a,fx,fy,p=FINE; s=0
    for i in range(len(a)): s=s+a[i]*np.cos(2*np.pi*(fx[i]*x+fy[i]*y)+p[i])
    return np.clip(.5+.16*s,.02,1)
def light(x,y,t,scene):
    # x,y on the surface
    L=np.full(np.shape(x),.9)
    if scene in('bump','all'):
        a,fx,fy,p=BUMP; L=L*(1+.3*sum(a[i]*np.cos(2*np.pi*(fx[i]*x+fy[i]*y)+p[i]) for i in range(16)))
    if scene in('shadow','all'):                    # shadow of a person walking 3 output pixels per frame
        c=40+3*t; d=np.hypot((x-c)/14,(y-70)/30); L=L*(.3+.7*np.clip((d-1)*5+.5,0,1))
    if scene in('torch','all'):                     # flicker, about 8 Hz at 60 fps
        L=L*(1+.18*np.sin(2*np.pi*t/7.3)*np.exp(-((x-170)**2+(y-60)**2)/60**2))
    return L
def spec(sx,sy,scene):                              # highlight stays with the view, not with the surface
    if scene not in('shine','all'): return 0
    return 1.2*np.exp(-((sx-120)**2/18**2+(sy-50)**2/10**2))
def halton(i,b):
    f=1;r=0
    while i: f/=b; r+=f*(i%b); i//=b
    return r
def vel(scene): return (0.,0.) if scene=='still' else (1.37,.41)
def truth(t,scene):
    vx,vy=vel(scene); s=0
    o=(np.arange(4)+.5)/4
    X,Y=np.meshgrid(np.arange(W),np.arange(H))
    for a in o:
        for b in o:
            sx,sy=X+a,Y+b; s=s+alb(sx+vx*t,sy+vy*t)*light(sx+vx*t,sy+vy*t,t,scene)+spec(sx,sy,scene)
    return s/16
def run(scene,scale,mode,keep,clamp,T=32):
    w,h=int(round(W*scale)),int(round(H*scale)); vx,vy=vel(scene)
    X,Y=np.meshgrid(np.arange(W)+.5,np.arange(H)+.5)
    ix,iy=np.meshgrid(np.arange(w),np.arange(h)); hist=None;N=None;prev=None;errs=[];sh=0
    for t in range(T):
        jx,jy=halton(t%32+1,2)-.5,halton(t%32+1,3)-.5
        sx,sy=(ix+.5+jx)/scale,(iy+.5+jy)/scale        # screen place of each sample
        A=alb(sx+vx*t,sy+vy*t); L=light(sx+vx*t,sy+vy*t,t,scene); S=spec(sx,sy,scene); C=A*L+S
        fresh=np.ones((h,w),bool)
        if keep>0 and prev is not None:
            px,py=sx+vx,sy+vy                           # where this surface point was
            pc=[py*scale-.5-prev['j'][1],px*scale-.5-prev['j'][0]]
            inside=(pc[0]>1)&(pc[0]<h-2)&(pc[1]>1)&(pc[1]<w-2)
            bx,by=ix//4,iy//4; n=int(round(1/(1-keep)))
            turn=((bx*1+by*(2 if n>2 else 1)+t)%n)==0    # each block fresh every n-th frame
            fresh=turn|~inside
            if mode=='reuse': C=np.where(fresh,C,map_coordinates(prev['C'],pc,order=1,mode='nearest'))
            else:
                Lk=map_coordinates(prev['L'],pc,order=1,mode='nearest'); L=np.where(fresh,L+S/A,Lk); C=A*L
        elif mode=='light': L=L+S/A
        prev=dict(C=C,L=L,j=(jx,jy)); sh+=fresh.sum() if t else 0
        # upscale: gather the nearest low-res samples with a narrow kernel around each output pixel
        gx,gy=X*scale-.5-jx,Y*scale-.5-jy; bx,by=np.round(gx).astype(int),np.round(gy).astype(int)
        num=0;den=1e-9;lo=np.full((H,W),9.);hi=np.full((H,W),-9.);wide=0;wd=0
        for dy in(-1,0,1):
            for dx in(-1,0,1):
                qx,qy=np.clip(bx+dx,0,w-1),np.clip(by+dy,0,h-1); c=C[qy,qx]
                d2=((qx+.5+jx)/scale-X)**2+((qy+.5+jy)/scale-Y)**2
                k=np.exp(-d2/(2*.42**2)); num=num+k*c; den=den+k
                k2=np.exp(-d2/(2*(.5/scale)**2)); wide=wide+k2*c; wd=wd+k2
                lo=np.minimum(lo,c);hi=np.maximum(hi,c)
        if hist is None: hist=wide/wd; N=np.zeros((H,W))+.3
        else:
            pp=[Y-.5+vy,X-.5+vx]; hs=map_coordinates(hist,pp,order=3,mode='nearest'); N=map_coordinates(N,pp,order=1,mode='nearest')
            if clamp: hs=np.clip(hs,lo,hi)
            N=np.minimum(N,10); hist=(hs*N+num)/(N+den); N=N+den
        if t>=T-8:
            e=hist-truth(t,scene); errs.append((e[8:-12,8:-12]**2).mean())
    return float(np.sqrt(np.mean(errs))),sh/((T-1)*w*h)*scale**2
if __name__=='__main__':
    sc=sys.argv[1]; s0=float(sys.argv[2]) if len(sys.argv)>2 else 2/3
    for clamp in(1,):
        for name,a in dict(full=(s0,'reuse',0),lower_half=(s0*.5**.5,'reuse',0),reuse_half=(s0,'reuse',.5),light_half=(s0,'light',.5),
                           lower_third=(s0*3**-.5,'reuse',0),reuse_third=(s0,'reuse',2/3),light_third=(s0,'light',2/3)).items():
            e,c=run(sc,*a,clamp); print(sc,'clamp' if clamp else 'free ',f'{name:12s} shaded/output pixel {c:.3f}  error {e:.4f}',flush=True)

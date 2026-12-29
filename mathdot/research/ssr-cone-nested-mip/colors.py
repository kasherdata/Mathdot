"""Source-shaped synthetic mip color proxy (not a rendered SSR capture).
   Even-sized authored textures, separable blur, ideal bilinear/trilinear.
"""
from witness import *
K=np.array([.07130343198685299,.1315141208431224,.18987923288883812,.21460642856237303,.18987923288883812,.1315141208431224,.07130343198685299])
LUM=np.array([.2126,.7152,.0722])
def blur_axis(c,m,axis):
    length=c.shape[axis]; idx=np.arange(length);acc=np.zeros_like(c);mass=np.zeros_like(c[...,:1])
    for d,w in zip(range(-3,4),K):
        a=np.take(c,np.clip(idx+d,0,length-1),axis=axis)
        ww=w*(min(1,m*.2)+(1-min(1,m*.2))*a[...,3:4])
        acc+=a*ww;mass+=ww
    return np.divide(acc,mass,out=np.zeros_like(acc),where=mass>0)
def pyramid(kind,W=512,H=512):
    y,x=np.mgrid[0:H,0:W];u=x/W;v=y/H
    if kind=='hdr_spots':
        a=(np.exp(-((u-.23)**2+(v-.32)**2)/.00003)*100+np.exp(-((u-.72)**2+(v-.62)**2)/.0001)*200+1)
        image=np.stack([a,.7*a,.2*a+1],axis=-1);valid=np.ones_like(a)
    elif kind=='high_frequency':
        a=.1+20*((np.cos(128*np.pi*u)*np.cos(112*np.pi*v))>.7)
        image=np.stack([a,.15+.4*a,.1+.8*a],axis=-1);valid=np.ones_like(a)
    elif kind=='validity_holes':
        a=1+20*(np.cos(16*np.pi*u)**2)+5*np.sin(24*np.pi*v)**2
        image=np.stack([.4*a+1,a,.2*a],axis=-1);valid=((np.sin(20*np.pi*u)+np.sin(12*np.pi*v))>-.4).astype(float)
    else:
        a=.2+4*u+2*v;image=np.stack([a,2*a,3-a*.25],axis=-1);valid=np.ones_like(a)
    rgb=image*valid[...,None];rgb/=1+(rgb@LUM)[...,None]
    c=np.concatenate((rgb,valid[...,None]),axis=-1).astype(np.float16).astype(float);p=[c]
    for m in range(1,int(math.log2(W))+1):
        # even-size previous level sample at destination center is four equal bilinear contributors.
        c=(c[::2,::2]+c[1::2,::2]+c[::2,1::2]+c[1::2,1::2])*.25
        c=blur_axis(blur_axis(c,m,1),m,0).astype(np.float16).astype(float);p.append(c)
    return p
def bilinear(img,uv):
    h,w=img.shape[:2];p=uv*np.array([w,h])-.5;i=np.floor(p).astype(int);f=p-i
    r=np.zeros((len(uv),4))
    for dy in [0,1]:
        for dx in [0,1]:
            coord=np.clip(i+[dx,dy],[0,0],[w-1,h-1])
            wf=(f[:,0] if dx else 1-f[:,0])*(f[:,1] if dy else 1-f[:,1])
            r+=img[coord[:,1],coord[:,0]]*wf[:,None]
    return r
def sample(p,uv,lv,r):
    lv=np.clip(lv,0,len(p)-1);ii=np.floor(lv).astype(int);frac=lv-ii
    a=np.zeros((len(lv),4));b=a.copy()
    for j in range(len(p)):
        k=ii==j
        if np.any(k):
            a[k]=bilinear(p[j],uv[k]);b[k]=bilinear(p[min(j+1,len(p)-1)],uv[k])
    rgb=a+(b-a)*frac[:,None]
    rgb[:,:3]/=np.maximum(1-rgb[:,:3]@LUM,1e-12)[:,None] # avoid division oracle zero; not tested if saturated exactly
    t=np.clip(1-(r-.6)/.1,0,1);fade=t*t*(3-2*t)
    return rgb*fade[:,None]
if __name__=='__main__':
    rr=np.random.default_rng(115171)
    N=160;T=64
    # Smooth trajectories across screen with fixed per-track roughness (including cutoff)
    ix=rr.uniform(.1,.9,(N,1,2));motion=rr.uniform(-.08,.08,(N,1,2));phase=np.linspace(0,1,T)[None,:,None]
    uv=np.clip(ix+motion*np.sin(phase*2*np.pi),0,1).reshape(-1,2)
    r=np.repeat(rough(rr.integers(1,89,N)),T)
    base=rr.uniform(.02,1.2,(N,1));speed=rr.uniform(.03,.2,(N,1));h=np.clip(base+speed*np.sin(phase[:,:,0]*2*np.pi),0,1.6).astype(F).ravel()
    W,H=960,540;m=mipmax(W,H);exact=exact_level(r,h,W,m)
    xx=route(r,h,W,m,simple)
    tight=metadata(W,m,True);k=max(1,math.floor(14/(float(tight)+.001)));scale=F(14/k)
    methods={'source_fixed14':14,'mipcount':m,'tight':tight,'nested':scale}
    levels={name:quantize(xx,S)[0] for name,S in methods.items()}
    print('tracks',N,'frames',T,'nested k',k)
    output={}
    for kind in ['hdr_spots','high_frequency','validity_holes','smooth']:
        p=pyramid(kind);ref=sample(p,uv,exact,r)
        z={name:sample(p,uv,l,r)-ref for name,l in levels.items()}
        stat={}
        old=np.linalg.norm(z['source_fixed14'],axis=1)
        for name,e in z.items():
            per=np.linalg.norm(e,axis=1);dt=np.diff(e.reshape(N,T,4),axis=1)
            stat[name]={'rms':float(np.sqrt(np.mean(e*e))),'temporal_residual_rms':float(np.sqrt(np.mean(dt*dt))),'max':float(np.max(np.abs(e))),'worse_color_samples_vs_fixed':int(np.sum(per>old+1e-8))}
        output[kind]=stat;print(kind,stat)
    Path('colors-results.json').write_text(json.dumps(output,indent=2))
    # Exact grid inclusion preserves coordinate error, not arbitrary texture interpolation value.
    # At an integer mip boundary, neighbors have different slopes.
    # Old grid chooses a closer-to-integer midpoint on one side; nested may choose closer coordinate other side.
    print('stale scale example r8 code 100, correct mip',100/255*float(scale),'legacy decoder',100/255*14)

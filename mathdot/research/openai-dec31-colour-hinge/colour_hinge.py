"""Original synthetic CPU study: color-preserving dynamic bright-pass prefilter.
No engine timing or actual game assets. All thresholds and footprints explicit.
"""
import json
import numpy as np
from PIL import Image, ImageDraw
from pathlib import Path
rng=np.random.default_rng(50291)
N=384
Y,X=np.mgrid[:N,:N]
# Mix smooth surface, stochastic sparse warm glints, saturated cold sparks.
base=(.08+.07*(1+np.cos(X*.19+Y*.13))*.5)
rgb=np.stack([base*1.2,base*.95,base*.65],axis=-1)
for i in range(3800):
    x,y=rng.integers(0,N,2)
    colour=np.array([1,.37,.08]) if i%3 else np.array([.10,.45,1])
    amp=float(rng.uniform(.5,24))
    rgb[y,x]+=colour*amp
    if i%7==0:rgb[(y+1)%N,x]+=colour*amp*.45
# Additional warm stripes: narrow high contrast intended synthetic authored accent.
stripe=(np.mod(X+3*Y,43)==0)
rgb+=stripe[...,None]*np.array([3.8,2.3,.25])
L=rgb@np.array([.2126,.7152,.0722])
W=np.divide(rgb,L[...,None],out=np.zeros_like(rgb),where=L[...,None]>0)
# Render 32x32 positive box footprints with periodic shifts, matching source support.
S=12;P=N//S
t4=np.array([.45,1.6,3.9,8.0])
t8=np.linspace(t4[0],t4[-1],8)
def half_bound(x):
    # Conservative round-to-nearest absolute error based only on stored value.
    u=2**-11
    return np.abs(x)*u/(1-u)+2**-24
def table(v,w,knots):
    h=np.stack([(w*np.maximum(v-k,0)[...,None]).mean(axis=2) for k in knots],axis=2)
    s=np.stack([(w*(v>k)[...,None]).mean(axis=2) for k in knots],axis=2)
    return h,s
def shape(a):return a.reshape(P,S,P,S,*a.shape[2:]).transpose(0,2,1,3,*range(4,a.ndim+2)).reshape(P,P,S*S,*a.shape[2:])
def avg(v,w,t):return (w*np.maximum(v-t,0)[...,None]).mean(axis=2)
def chord(h,t,knots):
    i=int(np.clip(np.searchsorted(knots,t,side="right")-1,0,len(knots)-2))
    a,b=knots[i:i+2];u=(t-a)/(b-a)
    return (1-u)*h[:,:,i]+u*h[:,:,i+1],i,u
def metrics(e):return float(np.sqrt(np.mean(e**2)))
def render(im):
    # Same exposure/compression for all, added to base to judge perceptual effect.
    return (np.clip(1-np.exp(-np.maximum(im,0)*2.0),0,1)**(1/2.2)*255+.5).astype(np.uint8)

errors={k:[] for k in ['mean_then_threshold','nearest4','ordinary8_linear','certified4_mid','certified8_mid','fixed_threshold_control','certified4_admitted','certified8_admitted']}
frames=[]
max_miss=0.;npass=0;nall=0;max_admit=0.;miss8=0.;npass8=0;max_admit8=0.;deltas={k:[] for k in ['mean_then_threshold','nearest4','ordinary8_linear','certified4_mid','certified8_mid']}
previous=None
for frame in range(36):
    offx=(frame*5)%N; offy=(frame*3)%N
    source=np.roll(rgb,(offy,offx),(0,1)); v=shape(np.roll(L,(offy,offx),(0,1))); w=shape(np.roll(W,(offy,offx),(0,1)))
    color=shape(source).mean(axis=2)
    t=float(.45+7.55*(.5+.5*np.sin(frame*.57)))
    exact=avg(v,w,t)
    h4,s4=table(v,w,t4); h8,_=table(v,w,t8)
    H=h4.astype(np.float16).astype(np.float64);Slo=s4.astype(np.float16).astype(np.float64)
    E=half_bound(H);ES=half_bound(Slo)
    hi,i,u=chord(H,t,t4);a,b=t4[i:i+2]
    pad=(1-u)*E[:,:,i]+u*E[:,:,i+1]+1e-10
    hi=hi+pad
    lo1=H[:,:,i]-E[:,:,i]-(Slo[:,:,i]+ES[:,:,i])*(t-a)
    lo2=H[:,:,i+1]-E[:,:,i+1]-(Slo[:,:,i+1]-ES[:,:,i+1])*(t-b)
    lo=np.maximum(0,np.maximum(lo1,lo2))-1e-10
    mid=(hi+lo)*.5
    # direct conventional if no certificate: no claim this fallback has zero cost.
    admit=np.max(hi-lo,axis=-1)<=.05
    npass+=int(admit.sum()); nall+=admit.size
    max_miss=max(max_miss,float(np.max(np.maximum(lo-exact,exact-hi))))
    if np.any(admit):
        ee=(mid-exact)[admit];max_admit=max(max_admit,float(np.max(np.abs(ee))));errors['certified4_admitted'].append(ee.ravel())
    c_l=color@np.array([.2126,.7152,.0722])
    mean=color*np.maximum(1-t/np.maximum(c_l,1e-20),0)[...,None]
    nearest=H[:,:,int(np.argmin(np.abs(t4-t)))]
    H8=h8.astype(np.float16).astype(np.float64)
    E8=half_bound(H8)
    lin,j,u8=chord(H8,t,t8)
    a8,b8=t8[j:j+2]
    lo8a=H8[:,:,j]-E8[:,:,j];lo8b=H8[:,:,j+1]-E8[:,:,j+1]
    if j>0:
        left=np.clip((lo8a-(H8[:,:,j-1]+E8[:,:,j-1]))/(a8-t8[j-1]),-1/np.array([.2126,.7152,.0722]),0)
    else:left=-1/np.array([.2126,.7152,.0722])
    if j+2<len(t8):
        right=np.clip(((H8[:,:,j+2]+E8[:,:,j+2])-lo8b)/(t8[j+2]-b8),-1/np.array([.2126,.7152,.0722]),0)
    else:right=0
    low8=np.maximum(0,np.maximum(lo8a+left*(t-a8),lo8b+right*(t-b8)))-1e-10
    high8=lin+(1-u8)*E8[:,:,j]+u8*E8[:,:,j+1]+1e-10
    mid8=(low8+high8)*.5
    admit8=np.max(high8-low8,axis=-1)<=.05
    npass8+=int(admit8.sum())
    miss8=max(miss8,float(np.max(np.maximum(low8-exact,exact-high8))))
    if np.any(admit8):
        ee=(mid8-exact)[admit8];max_admit8=max(max_admit8,float(np.max(np.abs(ee))));errors['certified8_admitted'].append(ee.ravel())
    fixed=avg(v,w,t4[1]);fixed_tab=H[:,:,1]
    candidates={'mean_then_threshold':mean,'nearest4':nearest,'ordinary8_linear':lin,'certified4_mid':mid,'certified8_mid':mid8}
    for k,z in candidates.items():errors[k].append((z-exact).ravel())
    errors['fixed_threshold_control'].append((fixed_tab-fixed).ravel())
    if previous is not None:
        for k,z in candidates.items():deltas[k].append(((z-previous[1][k])-(exact-previous[0])).ravel())
    previous=(exact,candidates)
    if frame in (3,10,18,27):
        # Literal pixel nearest enlarged ONLY for inspection, not native image.
        frames.append((frame,t,color,exact,mean,lin,mid8,np.where(admit8[...,None],mid8,exact)))
results={'scope':'synthetic RGB HDR positive box footprints; not Godot renderer, GPU, screen projection or bloom equivalence',
 'thresholds4':t4.tolist(),'thresholds8':t8.tolist(),'inputs':{'frames':36,'pixels_each':P*P,'taps':S*S,'max_L':float(L.max())},
 'rms':{k:metrics(np.concatenate(z)) if z else None for k,z in errors.items()},
 'frame_delta_rms':{k:metrics(np.concatenate(z)) for k,z in deltas.items()},
 'admitted':npass,'total':nall,'max_admitted_error':max_admit,'max_bound_violation':max(0.,max_miss),'certified8_admitted':npass8,'certified8_max_error':max_admit8,'certified8_max_bound_violation':max(0.,miss8)}
print(json.dumps(results,indent=2))
Path('results.json').write_text(json.dumps(results,indent=2))
m=Image.new('RGB',(5*144,4*155),(20,20,20))
d=ImageDraw.Draw(m)
for row,(f,t,base,exact,mean,lin,mid,hyb) in enumerate(frames):
    for col,(name,val) in enumerate([('exact',exact),('mean',mean),('8 knot',lin),('cert 8',mid),('guard+fallback',hyb)]):
        d.text((col*144+3,row*155+1),f'{name} t={t:.2f}',fill='white')
        im=Image.fromarray(render(base*.30+val*.70)).resize((128,128),Image.Resampling.NEAREST)
        m.paste(im,(col*144+8,row*155+19))
m.save('comparison.png')

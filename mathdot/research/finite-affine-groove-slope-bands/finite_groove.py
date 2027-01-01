"""Exact finite parallelogram slope-band mass for one affine-phase sinusoid.
NDF slope measure only. CPU calculated, not GPU or full lighting.
"""
import json, math, numpy as np
from pathlib import Path
from scipy.integrate import quad
T=2*math.pi

def density_cdf(z,a,b):
    a,b=sorted((abs(a),abs(b)))
    if z<=0:return 0.
    if z>=a+b:return 1.
    if a==0:return z/b if b else 1.
    if z<a:return z*z/(2*a*b)
    if z<b:return (z-.5*a)/b
    return 1.-(a+b-z)**2/(2*a*b)

def intervals(lo,hi):
    # cos phase in [lo,hi], assume lo<hi and clipped to [-1,1].
    if lo>=1 or hi<=-1 or lo>=hi:return []
    l=math.acos(min(1.,max(-1.,hi)));r=math.acos(min(1.,max(-1.,lo)))
    return [(l,r),(T-r,T-l)]

def box_mass(start,u,v,lo,hi):
    h=intervals(lo,hi)
    if not h:return 0.,0
    if u<0:start+=u;u=-u
    if v<0:start+=v;v=-v
    start=start%T;w=u+v
    if w==0:return float(lo<=math.cos(start)<=hi),0
    # Exact integral of trapezoidal phase density over each accepted interval.
    total=0.;tested=0
    for k in range(math.floor(start/T)-1,math.floor((start+w)/T)+1):
        for a,b in h:
            left,right=a+k*T-start,b+k*T-start
            if right<=0 or left>=w:continue
            total+=density_cdf(right,u,v)-density_cdf(left,u,v);tested+=1
    return total,tested

def cdf_periodic(x,t):
    a=math.acos(min(1.,max(-1.,t))); m=T-2*a
    q=math.floor(x/T);r=x-q*T
    return q*m+min(m,max(0,r-a))

def single_mass(start,w,lo,hi):
    if w==0:return float(lo<=math.cos(start)<=hi)
    return (cdf_periodic(start+w,hi)-cdf_periodic(start,hi)-cdf_periodic(start+w,lo)+cdf_periodic(start,lo))/w

def reference(start,u,v,lo,hi):
    # Independent integrate the exact inner 1-D CDF difference over outer
    # uniform phase. Split at every phase where inner endpoints cross band edges.
    if u<0:start+=u;u=-u
    if v<0:start+=v;v=-v
    if u<v:u,v=v,u
    if v==0:return single_mass(start,u,lo,hi)
    cuts=[0.,v]
    for threshold in (max(-1.,lo),min(1.,hi)):
        if not -1<=threshold<=1:continue
        a=math.acos(threshold)
        for k in range(math.floor((start-u)/T)-1,math.ceil((start+u+v)/T)+1):
            for shift in (a,-a):
                for p in (shift+k*T-start,shift+k*T-start-u):
                    if 0<p<v:cuts.append(p)
    cuts=sorted(set(cuts))
    return sum(quad(lambda x:single_mass(start+x,u,lo,hi),l,r,epsabs=1e-12,epsrel=1e-11,limit=30)[0] for l,r in zip(cuts[:-1],cuts[1:]))/v

def full_mass(lo,hi):return sum(b-a for a,b in intervals(lo,hi))/T

def sampled(start,u,v,lo,hi,n):
    t=(np.arange(n)+.5)/n
    val=np.cos(start+u*t[:,None]+v*t[None,:])
    return np.mean((val>=lo)&(val<=hi))

rng=np.random.default_rng(7281);N=2400; records=[]
for i in range(N):
    start=rng.uniform(-3*T,3*T);u=10**rng.uniform(-3,1.4);v=10**rng.uniform(-3,1.4)
    if i%2:u=-u
    if i%3==0:v=-v
    if i%23==0:v=0.
    center=rng.uniform(-1.1,1.1);width=rng.choice([.007,.035,.075,.15]);lo,hi=center-width,center+width
    exact,k=box_mass(start,u,v,lo,hi);ref=reference(start,u,v,lo,hi)
    records.append((ref,exact,full_mass(lo,hi),sampled(start,u,v,lo,hi,8),sampled(start,u,v,lo,hi,16),sampled(start,u,v,lo,hi,32),k,abs(u)+abs(v)))
a=np.array(records);res={'cases':N,'exact':{},'ordinary_full_cycle':{},'midpoint_8x8':{},'midpoint_16x16':{},'midpoint_32x32':{},'width_bins':{},'mean_intervals':float(a[:,6].mean()),'max_intervals':int(a[:,6].max())}
for j,key in enumerate(['exact','ordinary_full_cycle','midpoint_8x8','midpoint_16x16','midpoint_32x32'],1):
    err=np.abs(a[:,j]-a[:,0]);res[key]={'rms':float(np.sqrt(np.mean(err**2))),'max':float(np.max(err)),'over_point01':int(np.sum(err>.01))}
for key,mask in {'subperiod':a[:,7]<T,'multiperoid':a[:,7]>=T}.items():
    res['width_bins'][key]={'n':int(mask.sum()),'full_rms':float(np.sqrt(np.mean((a[mask,2]-a[mask,0])**2))),'midpoint16_rms':float(np.sqrt(np.mean((a[mask,4]-a[mask,0])**2)))}
print(json.dumps(res,indent=2));Path(__file__).with_name('results.json').write_text(json.dumps(res,indent=2))

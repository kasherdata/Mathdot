"""Authored spherical-cap HG average only, no nonlinear sky claim."""
import numpy as np,math,json
from scipy.integrate import quad
from numpy.polynomial.legendre import leggauss
from pathlib import Path
PI=math.pi
rng=np.random.default_rng(11782)
def w(t):return 2*np.sin(np.asarray(t)*.5)**2
def dw(lo,hi):return 2*math.sin((hi+lo)*.5)*math.sin((hi-lo)*.5)
def s(a,theta):return np.sqrt((1-a)**2+2*a*w(theta))
def interval(a,lo,hi):
    if hi<=lo:return 0.
    s0=float(s(a,lo));s1=float(s(a,hi))
    return (1-a)*(1+a)*dw(lo,hi)/(s0*s1*(s0+s1))
def aligned_mean(a,alpha):
    d=1-a;S=float(s(a,alpha))
    return (1+a)/(2*PI*S*(S+d))
def ring_fraction(theta,delta,alpha):
    if delta==0:return np.asarray(theta<=alpha,dtype=float)
    if delta==PI:return np.asarray(theta>=PI-alpha,dtype=float)
    theta=np.asarray(theta);diff=theta-delta
    z=np.sin((alpha+diff)*.5)*np.sin((alpha-diff)*.5)/(np.sin(theta)*math.sin(delta))
    return 2*np.arcsin(np.sqrt(np.clip(z,0,1)))/PI
def pieces(delta,alpha):
    full0=max(0,alpha-delta);full1=min(PI,2*PI-delta-alpha)
    lo=abs(delta-alpha);hi=min(delta+alpha,2*PI-delta-alpha)
    return full0,full1,lo,hi
def invmass(a,lo,hi,x):
    w0=float(w(lo));bar1=float(w(PI-hi));delta=dw(lo,hi)
    if a==0:
        ww=w0+x*delta;bw=bar1+(1-x)*delta
    else:
        s0=float(s(a,lo));s1=float(s(a,hi));ds=2*a*delta/(s0+s1);den=1-x*ds/s1
        S=s0/den;diff0=s0*x*ds/s1/den;diff1=(1-x)*ds/den
        ww=w0+diff0*(S+s0)/(2*a);bw=bar1+diff1*(s1+S)/(2*a)
    return np.where(ww<=1,2*np.arcsin(np.sqrt(np.clip(ww*.5,0,1))),PI-2*np.arcsin(np.sqrt(np.clip(bw*.5,0,1))))
nodes={n:leggauss(n) for n in [8,16,32,64,128]}
def cap_mass(a,delta,alpha,n=16,transformed=True):
    if delta==0:return aligned_mean(a,alpha)*2*PI*float(w(alpha))
    if delta==PI:return interval(a,PI-alpha,PI)
    f0,f1,lo,hi=pieces(delta,alpha)
    partial=interval(a,lo,hi);full=interval(a,0,f0)+interval(a,f1,PI)
    if partial==0:return full
    t,ws=nodes[n];t=(t+1)*.5;ws=ws*.5
    x=np.sin(PI*t*.5)**2; dx=PI*.5*np.sin(PI*t)
    if transformed:
        theta=invmass(a,lo,hi,x)
        return full+partial*float(np.dot(ws,ring_fraction(theta,delta,alpha)*dx))
    theta=lo+(hi-lo)*x
    integrand=(1-a)*(1+a)*np.sin(theta)/(2*s(a,theta)**3)
    return full+(hi-lo)*float(np.dot(ws,ring_fraction(theta,delta,alpha)*integrand*dx))
def ref_mass(a,delta,alpha):
    if delta==0:
        lo,hi=0,alpha;full=0.
    elif delta==PI:
        lo,hi=PI-alpha,PI;full=0.
    else:
        f0,f1,lo,hi=pieces(delta,alpha);full=interval(a,0,f0)+interval(a,f1,PI)
    if hi<=lo:return full
    split=[lo,hi]
    if a>0:
        width=(1-a)/math.sqrt(a)
        split.extend(x for x in [width*10.**k for k in range(-7,13)] if lo<x<hi)
    split.sort()
    summ=full
    for l,h in zip(split[:-1],split[1:]):
        def integrand(t):
            theta=l+(h-l)*math.sin(PI*t*.5)**2
            frac=1. if delta==0 or delta==PI else float(ring_fraction(theta,delta,alpha))
            den=(1-a)**2+4*a*math.sin(theta*.5)**2
            density=(1-a)*(1+a)*math.sin(theta)/(2*den**1.5)
            return frac*density*(h-l)*(PI*.5*math.sin(PI*t))
        summ+=quad(integrand,0,1,epsabs=1e-30,epsrel=2e-10,limit=200)[0]
    return summ
def cap_center_direct(a,delta,alpha,n=32):
    t,ws=nodes[n];x=(t+1)*.5;ws=ws*.5
    local_w=x*float(w(alpha))
    radius=2*np.arcsin(np.sqrt(local_w*.5))
    phi=PI*(t+1);wp=ws
    lobe=np.array([math.sin(delta),0,math.cos(delta)])
    q=np.stack([np.sin(radius)[:,None]*np.cos(phi)[None,:],np.sin(radius)[:,None]*np.sin(phi)[None,:],np.cos(radius)[:,None]*np.ones_like(phi)],axis=-1)
    chord=np.sum((q-lobe)**2,axis=-1)
    phase=(1-a)*(1+a)/(4*PI*((1-a)**2+a*chord)**1.5)
    return float(np.sum(phase*ws[:,None]*wp[None,:]))*2*PI*float(w(alpha))
def main():
    results={};maxalign=0;cross=0;maxcross=0
    for group,a0 in [('ordinary',.8),('high',.99),('extreme',.9999),('very_extreme',.999999),('last_float',float(np.nextafter(np.float32(1),np.float32(0))))]:
        N=220;ref=[];vals={k:[] for k in ['point','theta16','theta32','cdf8','cdf16','cdf32','cdf64','cdf128']};families=[]
        for i in range(N):
            a=a0;alpha=float(np.exp(rng.uniform(np.log(1e-4),np.log(.3))))
            mode=i%6
            if mode==0:delta=0.
            elif mode==1:delta=alpha*float(rng.uniform(.01,.99))
            elif mode==2:delta=alpha*float(rng.uniform(.999,1.001))
            elif mode==3:delta=min(PI,alpha*float(rng.uniform(1.001,4)))
            elif mode==4:delta=float(rng.uniform(.1,PI-.1))
            else:delta=PI-alpha*float(rng.uniform(.01,2))
            rr=ref_mass(a,delta,alpha);assert rr>0 and rr<=1+1e-8
            if mode==0:maxalign=max(maxalign,abs(rr-cap_mass(a,delta,alpha))/rr)
            if group=='ordinary' and i%3==0:
                independent=cap_center_direct(a,delta,alpha,64)
                maxcross=max(maxcross,abs(independent-rr)/rr);cross+=1
            ref.append(rr);families.append(mode)
            vals['point'].append((1-a)*(1+a)/(4*PI*((1-a)**2+2*a*float(w(delta)))**1.5)*2*PI*float(w(alpha)))
            for n in [16,32]:vals[f'theta{n}'].append(cap_mass(a,delta,alpha,n,False))
            for n in [8,16,32,64,128]:vals[f'cdf{n}'].append(cap_mass(a,delta,alpha,n,True))
        ref=np.array(ref);res={}
        for k,v in vals.items():
            err=np.abs(np.asarray(v)-ref)/ref
            res[k]={'rel_rms':float(np.sqrt(np.mean(err*err))),'max':float(np.max(err)),'over_1e-3':int(np.sum(err>1e-3)),'over_1e-5':int(np.sum(err>1e-5))}
        results[group]=res;print(group,res)
    print('aligned analytic independent adaptive max_relative',maxalign,'ordinary independent 2D64 cases',cross,'max_relative',maxcross)
    results['aligned_max_relative']=maxalign;results['direct2D64_max_relative']=maxcross
    Path('cap-results.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':main()

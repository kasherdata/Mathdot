#!/usr/bin/env python3
"""Optimize periodic 16-point jitter via cyclic EMA frequency response; no scene labels in training."""
import numpy as np
from scipy.stats import qmc
import json
N=16
def radical(i,b):
    v=0.;f=1.
    while i:
        f/=b;v+=f*(i%b);i//=b
    return v
def halton(start=0):return np.array([[radical(i,2),radical(i,3)] for i in range(start,start+N)])-.5
def sets():
    result={'halton0':halton(),'halton1':halton(1)}
    p=halton();result['halton_shifted']=p-p.mean(0)
    result['sobol0']=qmc.Sobol(2,scramble=False).random_base2(4)-.5
    result['sobol_scr']=qmc.Sobol(2,scramble=True,seed=15).random_base2(4)-.5
    g=1.324717957244746
    result['r2']=((.5+np.arange(N)[:,None]*np.array([1/g,1/g**2]))%1)-.5
    # periodic 4x4 grid ordered by bit reversal with a checker mixed temporal pairing
    result['grid4']=np.array([[(int(format(i,'04b')[::-1],2)%4+.5)/4,(int(format(i,'04b')[::-1],2)//4+.5)/4] for i in range(N)])-.5
    # Latin centered rank transform of actual Halton points (exact per-axis bins).
    result['rank_halton']=(np.argsort(np.argsort(p,axis=0),axis=0)+.5)/N-.5
    # Owen scrambled Sobol rank transform and antithetic midpoints.
    q=result['sobol_scr'];result['rank_sobol']=(np.argsort(np.argsort(q,axis=0),axis=0)+.5)/N-.5
    # best candidate scored only by training frequencies
    return result
def objective_setup(seed=11,holdout=False):
    rng=np.random.default_rng(seed);angles=rng.uniform(0,2*np.pi,96 if not holdout else 512)
    radii=np.repeat([.18,.38,.65,.95,1.3,1.9,2.7,3.5],len(angles)//8)
    K=np.stack([np.cos(angles)*radii,np.sin(angles)*radii],-1)
    target=np.sinc(K[:,0])*np.sinc(K[:,1])
    # Frequency modes, relative per-frame history motion phase and effective accumulation alpha.
    # Train includes only small residual drift; not a guarantee under real object motion.
    filters=[]
    for a,fa in [(1/16,.5),(.25,.35),(.5,.15)]:
        for v,fv in [(0,.7),(.025,.15),(-.025,.15)]:
            omega=2*np.pi*(np.arange(N)/N+v)
            H=a/(1-(1-a)*np.exp(-1j*omega))
            filters.append((H,fa*fv))
    w=np.ones(len(K))/len(K)
    return K,target,filters,w
def loss(p,setup):
    K,T,filters,w=setup
    z=np.fft.fft(np.exp(2j*np.pi*(p@K.T)),axis=0)/N
    err=0.
    for H,q in filters:
        F=z*H[:,None];F[0]-=T
        err+=q*np.sum(abs(F)**2*w)
    # Include equally weighted rolling four/eight prefixes after resets.
    Z=np.exp(2j*np.pi*(p@K.T))
    for n,q in [(4,.12),(8,.12)]:
        v=sum(np.roll(Z,j,axis=0) for j in range(n))/n
        err+=q*np.mean(abs(v-T)**2)
    return float(err)
def optimize():
    setup=objective_setup();rng=np.random.default_rng(191)
    base=sets()
    best=(1e9,None)
    for k in range(4):
        p=base['rank_halton' if k%2==0 else 'rank_sobol'].copy()
        if k>=2:rng.shuffle(p)
        v=loss(p,setup)
        for i in range(4000):
            q=p.copy();a,b=rng.choice(N,2,replace=False)
            if rng.random()<.45:q[[a,b]]=q[[b,a]]
            else:
                c=rng.integers(2);q[a,c],q[b,c]=q[b,c],q[a,c]
            nv=loss(q,setup);temp=.001*(.003**(i/3999))
            if nv<v or rng.random()<np.exp(np.clip((v-nv)/temp,-100,0)):p=q;v=nv
            if v<best[0]:best=(v,p.copy())
    return best
def star_grid(p):
    # Approximate anchored L-infinity rectangle discrepancy on dense grid, exact point boundary both sides.
    q=p+.5;t=np.unique(np.r_[0,1,q.flatten(),np.clip(q.flatten()-1e-9,0,1)])
    X,Y=np.meshgrid(t,t)
    emp=np.mean((q[:,0,None,None]<=X)&(q[:,1,None,None]<=Y),axis=0)
    return float(np.max(abs(emp-X*Y)))
def record():
    p=sets();p['optimized']=optimize()[1]
    tr=objective_setup();te=objective_setup(921,True)
    return {name:{'points':v.tolist(),'train':loss(v,tr),'holdout':loss(v,te),'mean':v.mean(0).tolist(),'discrepancy':star_grid(v),'max_jump':float(np.max(np.linalg.norm(np.roll(v,1,axis=0)-v,axis=1)))} for name,v in p.items()}
if __name__=='__main__':print(json.dumps(record(),indent=2))

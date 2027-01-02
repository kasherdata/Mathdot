"""Synthetic directional-matrix counterexample, not renderer or GPU timing."""
import json, math
import numpy as np
def random():
    u=0x6f831ac2
    while True:
        u=(1664525*u+1013904223)&0xffffffff
        yield u/2**32
r=iter(random()); J,M=48,96
mu=-1+2*(np.arange(M)+.5)/M
Q=np.linalg.qr(np.stack((np.ones(M),mu,mu**2),axis=1))[0]
def low(A,r):
    U,s,V=np.linalg.svd(A,full_matrices=False)
    return (U[:,:r]*s[:r])@V[:r,:]
def display(A): 
    a=np.maximum(0,A)
    return 255*(a/(1+a))**(1/2.2)
groups=[]
for g in range(3):
    ls={}
    for k in range(8):
        c1=-.65+.3*next(r);c2=.35+.3*next(r);phi=2*math.pi*next(r)
        phase=2*math.pi*next(r);speed=.5+.5*next(r);w1=.24+.15*next(r);w2=.17+.2*next(r)
        A=[]
        for j in range(J):
            t=(j+.5)/J
            amp1=.3+1.4*(.5+.5*math.sin(2*math.pi*t+phi))
            amp2=.2+1.1*(.5+.5*math.cos(4*math.pi*t+phase))
            center=-.85+1.7*(.5+.5*math.sin(2*math.pi*speed*t+phi))
            narrow=.025+.03*next(r);a0=.08+.1*next(r);br=.6+1.5*next(r)
            I=np.full(M,a0)
            if g!=1:I+=amp1*np.exp(-.5*((mu-c1)/w1)**2)+amp2*np.exp(-.5*((mu-c2)/w2)**2)
            if g!=0:I+=br*np.exp(-.5*((mu-center)/narrow)**2)
            A.append(I)
        A=np.stack(A);P=(A@Q)@Q.T;R=A-P
        for rank in (1,2):
            for name,B in [("direct"+str(rank+1),low(A,rank+1)),("hybrid"+str(rank),P+low(R,rank))]:
                v=ls.setdefault(name,dict(linear=[],display=[],negatives=0,moment_max=0))
                v["linear"].append(np.mean((A-B)**2));v["display"].append(np.mean((display(A)-display(B))**2))
                v["negatives"]+=int((B<0).sum())
                v["moment_max"]=max(v["moment_max"],float(np.max(np.abs((B-A)@Q))/np.sqrt(M)))
    for v in ls.values():
        v["linear_rms"]=float(np.sqrt(np.mean(v.pop("linear"))));v["display_rms"]=float(np.sqrt(np.mean(v.pop("display"))))
    groups.append(dict(group=g,methods=ls))
print(json.dumps(dict(scope="calculated linear matrices and display mapping only",input_entries=24*J*M,groups=groups),indent=2))

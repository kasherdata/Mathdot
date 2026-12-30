"""Light on the iris: the closed form in the shader against rays shot through the cornea. Needs numpy."""
import numpy as np
n=1.336; rho=.49; k=.65; depth=.077
zl=np.sqrt(1-rho**2); c=zl-np.sqrt(k*k-rho**2); zi=zl-depth
def refr(d,N,eta):
    ci=-(d*N).sum(-1,keepdims=True); s=1-eta*eta*(1-ci*ci); return eta*d+(eta*ci-np.sqrt(np.maximum(s,0)))*N
def T(ci,ct):
    a=((ci-n*ct)/(ci+n*ct))**2; b=((ct-n*ci)/(ct+n*ci))**2; return 1-.5*(a+b)
C=np.array([0,0,c])
def closed(q,L,its=4):
    s=None; d=np.broadcast_to(-L,q.shape)
    for i in range(its+1):
        o=q-C; b=(o*-d).sum(-1,keepdims=True); t=-b+np.sqrt(np.maximum(b*b-(o*o).sum(-1,keepdims=True)+k*k,0)); s=q-d*t; N=(s-C)/k
        if i<its: d=refr(np.broadcast_to(-L,q.shape),N,1/n)
    ci=(N*L).sum(-1); ct=np.sqrt(1-(1-np.clip(ci,0,1)**2)/n**2); l=t[...,0]
    p=(n*ct-ci)/k; sg=1-l*p/n; tg=1-l*p/(n*ct*ct)
    E=T(ci,ct)*ci/ct/np.abs(sg*tg)*np.maximum(-d[...,2],0); inside=(np.hypot(s[...,0],s[...,1])<rho)&(ci>0)&(s[...,2]>zl)
    return E*inside
for ang in (0, 30, 60, 75):
    a=np.radians(ang); L=np.array([np.sin(a),0,np.cos(a)])
    # rays
    R=np.random.default_rng(1); N0=6_000_000; u=R.uniform(-1,1,(N0,2))*.75; ex=np.array([np.cos(a),0,-np.sin(a)]); ey=np.array([0,1,0])
    mid=np.array([0,0,c+.3]); o=mid+u[:,:1]*ex+u[:,1:]*ey+L*3
    d=np.broadcast_to(-L,o.shape); oc=o-C; b=(oc*d).sum(-1); D=b*b-(oc*oc).sum(-1)+k*k; ok=D>0; t=-b-np.sqrt(np.maximum(D,0)); s=o+d*t[:,None]; ok&=(np.hypot(s[:,0],s[:,1])<rho)&(s[:,2]>zl)
    # shadowed by the eyeball itself
    s=s[ok]; N=(s-C)/k; dd=refr(np.broadcast_to(-L,s.shape),N,1/n); ci=(N*L).sum(-1); ct=-(N*dd).sum(-1); w=T(ci,ct)
    tt=(zi-s[:,2])/dd[:,2]; q=s+dd*tt[:,None]; 
    B=24; H,xe,ye=np.histogram2d(q[:,0],q[:,1],bins=B,range=[[-rho,rho]]*2,weights=w); H=H/((2*rho/B)**2)/(N0/1.5**2)
    xc=(xe[1:]+xe[:-1])/2; X,Y=np.meshgrid(xc,xc,indexing='ij'); Q=np.stack([X,Y,np.full_like(X,zi)],-1); m=np.hypot(X,Y)<rho*.95
    E=closed(Q,L); print(ang,'mean rays %.3f closed %.3f, mean abs diff %.3f, max rays %.2f closed %.2f; no cornea %.3f'%(H[m].mean(),E[m].mean(),abs(H-E)[m].mean(),H[m].max(),E[m].max(),np.cos(a)))
    print('  along x:',H[::3,B//2].round(2),E[::3,B//2].round(2))

import numpy as np
rng=np.random.default_rng(1)
# reference: integrate over azimuth-free quadrature on the smaller-parametrised cap 2 (specular) with fine grid
def ref(c1,c2,cb,n=2000,m=2000):
    z=c2+(1-c2)*(np.arange(n)+.5)/n; r=np.sqrt(1-z*z); sb=np.sqrt(1-cb*cb)
    # visible fraction of circle at height z around spec axis: cos angle to v axis = z cb + r sb cos phi >= c1
    q=(c1-z*cb)/np.maximum(r*sb,1e-30); f=np.arccos(np.clip(q,-1,1))/np.pi
    return f.mean()
def exact(c1,c2,cb,t=np.float32):
    c1,c2,cb=map(t,(c1,c2,cb)); s1=np.sqrt(max(t(1)-c1*c1,t(0)));s2=np.sqrt(max(t(1)-c2*c2,t(0)));cc=c1*c2;ss=s1*s2
    if cb>=cc+ss:a=t(1)-max(c1,c2)
    elif cb>cc-ss:
        s=np.sqrt(t(1)-cb*cb); k=np.arccos(np.clip(np.array([cb-cc,c2-cb*c1,c1-cb*c2],t)/np.array([ss,s*s1,s*s2],t),t(-1),t(1)))
        a=max(t(1)-t((k[0]+c1*k[1]+c2*k[2])/t(np.pi)),t(0))
    else:a=t(0)
    return a/(t(1)-c2)
def old(c1,c2,cb):
    r1,r2,d=np.arccos([c1,c2,cb])
    if d<=abs(r1-r2):a=1-max(c1,c2)
    elif d>=r1+r2:a=0
    else:
        x=1-np.clip((d-abs(r1-r2))/(r1+r2-abs(r1-r2)),0,1);a=x*x*(3-2*x)*(1-max(c1,c2))
    return a/(1-c2)
E1=[];E0=[];W=(0,)
for _ in range(20000):
    ao=rng.random();rough=max(rng.random(),.01);c1=np.sqrt(1-ao);c2=10**(-rough**2);cb=rng.uniform(-.2,1)
    r=ref(c1,c2,cb,4000);e=abs(exact(c1,c2,cb)-r);o=old(c1,c2,cb)-r;E1.append(e);E0.append(o)
    if abs(o)>W[0]:W=(abs(o),ao,rough,cb,r,old(c1,c2,cb))
E0=np.array(E0);print('exact max',max(E1),'mean',np.mean(E1));print('old max',abs(E0).max(),'mean',abs(E0).mean(),'bias',E0.mean(),W)

import numpy as np,json
from scipy.spatial.transform import Rotation
from pathlib import Path
rng=np.random.default_rng(0x19acbd76)
def unit():
    x=rng.normal(size=3);return x/np.linalg.norm(x)
def rot(axis,a):return Rotation.from_rotvec(np.asarray(axis)*np.deg2rad(a)).as_matrix()
def codes(w):
    q=np.floor(w*65535).astype(int);n=65535-q.sum()
    for i in np.argsort(-(w*65535-q))[:n]:q[i]+=1
    return q
rows=[]
for f in range(8):
    for i in range(96):
        n=4 if i%2==0 else 8
        base=rot(unit(),rng.uniform(-180,180));t0=rng.normal(scale=.1,size=3);target=None
        if f in [0,1,6]:
            # Paired perturbations with near equal integer weights, known symmetric reference.
            R=[];T=[];w=np.ones(n)/n;q=codes(w)
            for k in range(n//2):
                axis=unit();angle=rng.uniform(2,22) if f!=1 else rng.uniform(20,65)
                d=rng.normal(scale=.01,size=3) if f==6 else np.zeros(3)
                R.extend([base@rot(axis,angle),base@rot(axis,-angle)])
                T.extend([t0+d,t0-d])
            target={'r':base.tolist(),'t':t0.tolist()}
        elif f==2:
            q=codes(rng.dirichlet(np.ones(n)*2));R=[rot([0,0,1],(360*k/n)+rng.uniform(-7,7)) for k in range(n)];T=[rng.normal(scale=.07,size=3) for _ in range(n)]
        elif f==3:
            w=rng.dirichlet(np.ones(n)*2);w[-1]=.025;w[:-1]*=.975/w[:-1].sum();q=codes(w)
            R=[base@rot(unit(),rng.uniform(-18,18)) for _ in range(n-1)]+[base@rot(unit(),rng.uniform(155,180))]
            T=[t0+rng.normal(scale=.008,size=3) for _ in range(n)]
            # Dominant orientation is a proxy only, not intrinsic mean.
        elif f==4:
            q=codes(rng.dirichlet(np.ones(n)));R=[rot(unit(),rng.uniform(-180,180)) for _ in range(n)];T=[rng.normal(scale=.12,size=3) for _ in range(n)]
        elif f==5:
            q=codes(rng.dirichlet(np.ones(n)*2));R=[base@rot([0,1,0],rng.uniform(-70,70)) for _ in range(n)];T=[t0.copy() for _ in range(n)]
        else:
            q=codes(np.ones(n)/n);R=[base@rot(unit(),rng.uniform(165,180)) for _ in range(n)];T=[t0+rng.normal(scale=.025,size=3) for _ in range(n)]
        p=unit()*rng.uniform(.08,.5)
        rows.append({'family':f,'q':q.tolist(),'rot':[r.tolist() for r in R],'trans':[t.tolist() for t in T],'p':p.tolist(),'target':target})
Path('fixture.json').write_text(json.dumps({'rows':rows},separators=(',',':')))

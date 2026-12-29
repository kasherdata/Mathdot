import numpy as np,json
from scipy.spatial.transform import Rotation
from pathlib import Path
rng=np.random.default_rng(0x84ca123f)
def unit():
    x=rng.normal(size=3);return x/np.linalg.norm(x)
def codes(w):
    q=np.floor(w*65535).astype(int)
    for i in np.argsort(-(w*65535-q))[:65535-q.sum()]:q[i]+=1
    return q
rows=[]
for family in range(6):
    for j in range(60):
        k=4 if j%2==0 else 8;n=8 if k==4 else 10
        p=rng.normal(scale=.18,size=3);pivot=p+rng.normal(scale=.15,size=(n+1,3));axes=np.array([unit() for i in range(n+1)])
        truth=np.zeros(n+1)
        m=min(k,n-1) if family!=3 else min(k+2,n)
        ids=rng.choice(n,size=m,replace=False)
        if family in [1,4]:
            ids[0]=0 if family==1 else n
            # prevent duplicate 0 in planted correlated support.
            if family==1:
                ids=np.r_[0,rng.choice(np.arange(2,n),size=m-1,replace=False)]
        w=rng.dirichlet(np.full(len(ids),1.6));truth[ids]=w
        q=codes(truth);assert q.sum()==65535
        # Geometry-only prior uses inverse distance to supplied reference pivots, top-k, not ground truth.
        d=np.linalg.norm(pivot[:n]-p,axis=1);prior=np.zeros(n+1);keep=np.argsort(d)[:k];prior[keep]=1/(.04+d[keep])**2;prior/=prior.sum()
        mats=[];trans=[]
        for h in range(12):
            # Diverse rigid transforms around fixed synthetic pivots.
            a=rng.uniform(-110,110,n+1)
            R=np.array([Rotation.from_rotvec(ax*np.deg2rad(t)).as_matrix() for ax,t in zip(axes,a)])
            T=pivot-np.einsum('bij,bj->bi',R,pivot)+rng.normal(scale=.015,size=(n+1,3))
            if family==1 and h<6:R[1]=R[0];T[1]=T[0] # identical training trajectories, break at validation/test.
            mats.append(R.tolist());trans.append(T.tolist())
        # Explicit nonrigid holdout reversal for family5; targets change weights outside fit assumption.
        shifted=q.copy()
        if family==5:
            shifted=np.zeros(n+1,dtype=int);shifted[codes(np.ones(n)/n).argmax()]=65535
        noise=(rng.normal(scale=.002,size=(12,3)) if family==2 else np.zeros((12,3)))
        rows.append({'family':family,'k':k,'n':n,'p':p.tolist(),'rot':mats,'trans':trans,'truth_q':q.tolist(),'shift_q':shifted.tolist(),'prior_q':codes(prior).tolist(),'noise':noise.tolist()})
Path('fixture.json').write_text(json.dumps({'rows':rows},separators=(',',':')))

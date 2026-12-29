# Offline clip diagnosis only, not runtime history-dependent correction.
from pathlib import Path
exec(Path('analyze.py').read_text().split('stats={}')[0])
for kind in ['three_symmetric','two_anchor_crossing']:
    if kind=='three_symmetric':
        w=np.ones(3)/3;t=np.array([[.02,0,0],[0,.04,0],[0,0,.05]])
    else:
        w=np.array([.6,.4]);t=np.array([[.02,0,0],[0,.04,0]])
    p=np.array([.2,0,0]);signs=np.array([[1.,*s] for s in itertools.product([-1.,1.],repeat=len(w)-1)])
    frames=[];norms=[]
    for delta in np.linspace(-5,5,201):
        ang=[0,120+delta,240-delta] if kind=='three_symmetric' else [0,180+delta]
        R=Rotation.from_euler('z',np.array(ang).reshape(-1,1),degrees=True).as_matrix()
        q=np.array([extract(x)[0] for x in R]);d=np.array([dual(a,b) for a,b in zip(q,t)])
        fs=[transform(q,d,np.eye(3),w,s,p) for s in signs];frames.append(fs);norms.append([f[3]**2 for f in fs])
    norms=np.array(norms);best=norms.max(1);loss=1-norms/best[:,None]
    for budget in [0,.005,.02,.05,.1,.2]:
        # Exact finite minimax transition path over all sign states satisfying per-frame norm objective bound.
        allow=loss<=budget+1e-12
        cost=np.where(allow[0],0.,np.inf);hist=[]
        for i in range(1,len(frames)):
            a=np.array([x[2] for x in frames[i-1]]);b=np.array([x[2] for x in frames[i]])
            d=np.linalg.norm(a[:,None]-b[None,:],axis=-1)
            m=np.maximum(cost[:,None],d);m[:,~allow[i]]=np.inf
            pred=np.argmin(m,axis=0);cost=m[pred,np.arange(len(signs))];hist.append(pred)
        j=int(np.argmin(cost));path=[j]
        for pred in reversed(hist):j=int(pred[j]);path.append(j)
        path=path[::-1];assert np.all(allow[np.arange(len(path)),path])
        jump=np.zeros(3)
        for k in range(1,len(path)):
            a=frames[k-1][path[k-1]];b=frames[k][path[k]]
            jump=np.maximum(jump,[dist(a[0],b[0]),np.linalg.norm(a[1]-b[1]),np.linalg.norm(a[2]-b[2])])
        assert abs(jump[2]-float(cost[path[-1]]))<1e-12
        print(kind,'norm loss budget',budget,'actual max loss',loss[np.arange(len(path)),path].max(),'minimax jump angle/translation/point',jump.tolist())

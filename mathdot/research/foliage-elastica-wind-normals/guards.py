from study import *

def guard_cells(tab,width):
    nA,nU=tab.shape[:2];h=1/(nU-1)
    z=tab.copy();z[:,:,1]+=np.linspace(0,1,nU)[None,:]
    C=z[:,:,:2];T=z[:,:,2:]
    D=(C[:,1:]-C[:,:-1])/h
    # derivative quadratic Bezier coefficient: T0, 3D-T0-T1, T1
    Q=np.stack([T[:,:-1],3*D-T[:,:-1]-T[:,1:],T[:,1:]],axis=2)
    P=2*np.diff(Q,axis=2)/h
    axis=np.mean(Q[:-1]+Q[1:],axis=2);axis/=np.maximum(1e-15,np.linalg.norm(axis,axis=-1,keepdims=True))
    q=np.stack((Q[:-1],Q[1:]),axis=-2)
    p=np.stack((P[:-1],P[1:]),axis=-2)
    lb=np.min(np.sum(q*axis[:,:,None,None,:],axis=-1),axis=(2,3))
    ub=np.max(np.linalg.norm(p,axis=-1),axis=(2,3))
    margin=lb-width*ub/np.maximum(lb,1e-15)
    return float(lb.min()),float(ub.max()),int(np.sum((lb>0)&(margin>0))),int(lb.size),float(np.min(margin))
def guards():
    rows=[]
    for n in [17,33,65]:
      a=table(n,n);u=np.linspace(0,1,n);d=a.copy();d[:,:,1]-=u[None,:];d[:,:,2:]=np.stack([np.sin(a[:,:,2]),np.cos(a[:,:,2])],axis=-1)
      for fmt in ['half','float']:
        t=d.astype(np.float16 if fmt=='half' else np.float32).astype(float)
        for w in [.02,.04,.06,.12,.2]:
          rows.append([n,fmt,w,guard_cells(t,w)])
    print(json.dumps(rows))
guards()

from study import *

def temporal():
    u=np.linspace(0,1,65);n=33;tab=table(n,n).astype(np.float16).astype(float)
    rows=[];prev=None
    for i in range(121):
      t=i/120; a=1.49*np.sin(2*np.pi*t)
      r,_=ref(float(a),u)
      q=query(tab,float(a),u)
      if prev is not None:
        dr=r[:,:2]-prev[0][:,:2];dq=q[:,:2]-prev[1][:,:2]
        ta=r[:,2]-prev[0][:,2];qa=q[:,2]-prev[1][:,2]
        rows.append([t,float(a),float(np.sqrt(np.mean(np.sum((dq-dr)**2,axis=1)))),float(np.max(np.linalg.norm(dq-dr,axis=1))),float(np.sqrt(np.mean((qa-ta)**2))*180/np.pi),float(np.max(abs(qa-ta))*180/np.pi)])
      prev=(r,q)
    # independent direct calm FP32 model, compare the exact same polynomial float64
    u=rng.random(50000).astype(np.float32);a=rng.uniform(-.25,.25,len(u)).astype(np.float32)
    f=u*(3+u*(-3+u))
    J1=u*u*(1.5+u*(-1+.25*u)); J2=u*u*u*(3+u*(-4.5+u*(3+u*(-1+u/7))))
    p=np.stack([a*J1,u-.5*a*a*J2],-1)
    D=np.stack([a*f,1-.5*a*a*f*f],-1);n=D/np.linalg.norm(D,axis=-1,keepdims=True)
    v=u.astype(float);b=a.astype(float);f64=v*(3+v*(-3+v));p64=np.stack([b*v*v*(1.5+v*(-1+.25*v)),v-.5*b*b*v*v*v*(3+v*(-4.5+v*(3+v*(-1+v/7))))],-1)
    D64=np.stack([b*f64,1-.5*b*b*f64*f64],-1);D64/=np.linalg.norm(D64,axis=-1,keepdims=True)
    angle=np.arctan2(abs(n[:,0]*D64[:,1]-n[:,1]*D64[:,0]),np.sum(n*D64,axis=1))*180/np.pi
    print(json.dumps(dict(rows=rows,float32=[float(np.max(np.linalg.norm(p-p64,axis=1))),float(angle.max())])))
temporal()

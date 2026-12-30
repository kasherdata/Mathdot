from study import *

def multi_field(x,y,K,W,tau,amp):
    h=[];g=[];z=[];gz=[]
    for j in range(K):
      phase=1.17*j;fx=(4+j*3)*2*np.pi;fy=(3+j*4)*2*np.pi
      h.append(amp*(.4*np.sin(fx*x+phase)*np.cos(fy*y)+.35*np.cos(fy*x-fx*y+phase))+amp*(j-(K-1)/2)*.37)
      g.append(np.stack((amp*(.4*fx*np.cos(fx*x+phase)*np.cos(fy*y)-.35*fy*np.sin(fy*x-fx*y+phase)),amp*(-.4*fy*np.sin(fx*x+phase)*np.sin(fy*y)+.35*fx*np.sin(fy*x-fx*y+phase))),-1))
      theta=2*np.pi*j/K
      z.append((np.cos(theta)*x+np.sin(theta)*y+.03*np.sin(2*np.pi*y+j))/W)
      gz.append(np.stack((np.full_like(x,np.cos(theta)/W), (np.sin(theta)+.03*2*np.pi*np.cos(2*np.pi*y+j))/W),-1))
    return np.stack(h,-1),np.stack(g,-2),np.stack(z,-1),np.stack(gz,-2)
def multi():
  rows=[]
  x,y=rng.uniform(-.2,.2,(2,4096));eps=1e-7
  for K in [3,4,8]:
    for W in [.005,.025,.1]:
      for tau in [.001,.005,.02]:
        h,g,z,gz=multi_field(x,y,K,W,tau,.012)
        w=np.exp(z-logsumexp(z,axis=-1,keepdims=True));p=np.exp(z+h/tau-logsumexp(z+h/tau,axis=-1,keepdims=True))
        base=np.sum(p[...,None]*g,axis=-2)
        correction=tau*np.sum((p-w)[...,None]*gz,axis=-2)
        full=base+correction
        def value(x,y):
          h,g,z,gz=multi_field(x,y,K,W,tau,.012)
          return tau*(logsumexp(z+h/tau,axis=-1)-logsumexp(z,axis=-1))
        fd=np.stack(((value(x+eps,y)-value(x-eps,y))/(2*eps),(value(x,y+eps)-value(x,y-eps))/(2*eps)),-1)
        D=np.max(np.linalg.norm(gz[:,:,None,:]-gz[:,None,:,:],axis=-1),axis=(1,2))
        tv=np.sum(abs(p-w),axis=-1)/2;bound=np.tanh(np.ptp(h,axis=-1)/(4*tau))
        corrbound=tau*bound*D
        ab=2*np.arctan(corrbound/2)*180/np.pi
        act=angle(normal(base),normal(full));ref=normal(fd)
        guard=ab<1
        rows.append([K,W,tau,float(np.max(tv-bound)),float(np.max(np.linalg.norm(correction,axis=-1)-corrbound)),float(np.max(act-ab)),int(guard.sum()),float(np.max(act[guard])) if guard.any() else 0,float(act.mean()),float(act.max()),float(angle(normal(full),ref).max())])
  # extreme randomized TV bound, compare theoretical extremizer case
  rows2=[]
  for K in [2,3,8,32]:
    z=rng.uniform(-40,40,(50000,K))
    h=rng.uniform(-1,1,(50000,K))*rng.lognormal(0,2,(50000,1))
    w=np.exp(z-logsumexp(z,axis=-1,keepdims=True));p=np.exp(z+h-logsumexp(z+h,axis=-1,keepdims=True))
    tv=np.sum(abs(p-w),axis=-1)/2;bound=np.tanh(np.ptp(h,axis=-1)/4)
    rows2.append([K,len(z),float((tv-bound).max()),float(np.max(tv))])
  print(json.dumps(dict(rows=rows,random=rows2)))
multi()

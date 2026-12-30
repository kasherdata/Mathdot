from study import *

def norm(v):
    return v/np.maximum(1e-40,np.linalg.norm(v,axis=-1,keepdims=True))
def crosses():
    count=30000; rows=[]
    for a in [.2,.5,.9,1.2,1.5]:
      u=rng.uniform(.001,.999,count//5); x=rng.uniform(-.06,.06,len(u));y=rng.uniform(-.04,.04,len(u))
      # independent reference BVP function via one dense solve and independent IVP (for finite difference)
      refv,L=ref(a,u);iv=shoot(a,L);base=iv.sol(0)[2:]
      def geom(u,x,y):
        v=iv.sol(u); th=v[0]
        return np.stack((v[2]-base[0]+x*np.cos(th),v[3]-base[1]-x*np.sin(th),y),-1)
      th=refv[:,2];kp=refv[:,3];scale=1-x*kp
      valid=scale>0
      S=np.stack((np.cos(th),-np.sin(th),np.zeros_like(th)),-1)
      T=np.stack((np.sin(th),np.cos(th),np.zeros_like(th)),-1)
      B=np.tile([0.,0.,1.],(len(th),1))
      n=norm(rng.normal(size=(len(u),3)));z=norm(rng.normal(size=n.shape))
      e1=norm(np.cross(n,z));e2=np.cross(n,e1)
      eps=1e-5
      def direction(e):
        # rest coordinate order (x cross-section, u axial, y lateral)
        return (geom(u+eps*e[:,1],x+eps*e[:,0],y+eps*e[:,2])-geom(u-eps*e[:,1],x-eps*e[:,0],y-eps*e[:,2]))/(2*eps)
      exact=norm(np.cross(direction(e1),direction(e2)))
      rot=norm(n[:,0,None]*S+n[:,1,None]*T+n[:,2,None]*B)
      transformed=norm(n[:,0,None]*S+n[:,1,None]*T/scale[:,None]+n[:,2,None]*B)
      ang=lambda p,q: np.arctan2(np.linalg.norm(np.cross(p,q),axis=1),np.sum(p*q,axis=1))*180/np.pi
      errs=[ang(n,exact),ang(rot,exact),ang(transformed,exact)]
      bound=np.arcsin(np.minimum(1,abs(x*kp)/(2-x*kp)))*180/np.pi
      guard=abs(x*kp)<2*np.sin(np.pi/180)/(1+np.sin(np.pi/180))
      light=norm(rng.normal(size=n.shape));ref_light=np.maximum(0,np.sum(exact*light,axis=1)); 
      d=[np.maximum(0,np.sum(z*light,axis=1))-ref_light for z in [n,rot,transformed]]
      rows.append([a,len(u),int(valid.sum()),[float(e.mean()) for e in errs],[float(e.max()) for e in errs],float(np.max(errs[1]-bound)),int(guard.sum()),float(np.max(errs[1][guard])),[float(np.sqrt(np.mean(e*e))) for e in d],float(np.min(scale)),float(np.max(kp))])
    # Fold controls, too wide beam or high offsets
    neg=[]
    for a,rad in [(1.5,.15),(1.5,.3),(1.5,.5),(1.2,.5)]:
      v,L=ref(a,np.linspace(0,1,1025));k=v[:,3]
      neg.append([a,rad,float(np.min(1-rad*k)),int(np.sum(1-rad*k<=0))])
    print(json.dumps(dict(rows=rows,neg=neg)))
crosses()

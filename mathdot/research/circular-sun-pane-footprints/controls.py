# Independent vertical-slice quadrature of circular cap + actual fixed-receiver motion.
import numpy as np,json,time,math
from witness import *
def basis(sx,sy):
    s=np.array([sx,sy,1.]);s/=np.linalg.norm(s);u=np.cross(s,[0,1,0]);u/=np.linalg.norm(u);v=np.cross(s,u)
    return s,u,v
def lines_for(p,n,sx,sy,alpha,block):
    s,u,v=basis(sx,sy);r=np.tan(np.deg2rad(alpha));L=[]
    def addline(l):
        if np.linalg.norm(l[:2])>1e-14 and abs(l[2])<np.linalg.norm(l[:2])+1e-12:L.append(l)
    def bound(z,axis,e):
        k=p[axis]-e;d=z-p[2]
        addline(np.array([r*(k*u[2]+d*u[axis]),r*(k*v[2]+d*v[axis]),k*s[2]+d*s[axis]]))
    for z,X,Y,T in glass.PANES:
        if z>p[2]+1e-10:
            for x in X:bound(z,0,x)
            for y in Y:bound(z,1,y)
    if block and p[2]<2.65:
        for x in [-.6,.9]:bound(2.65,0,x)
        for y in [.2,3.4]:bound(2.65,1,y)
    addline(np.array([r*n@u,r*n@v,n@s]))
    return L,s,u,v,r
def quadref(p,n,sx,sy,alpha,block,k):
    L,s,u,v,r=lines_for(p,n,sx,sy,alpha,block);X=[-1.,1.]
    for l in L:
        ab=l[:2];q=np.dot(ab,ab);o=-l[2]*ab/q
        if np.dot(o,o)<=1+1e-12:
            h=np.sqrt(max(0,1-np.dot(o,o)));d=np.array([-ab[1],ab[0]])/np.sqrt(q)
            X.extend([float(np.clip((o+h*d)[0],-1,1)),float(np.clip((o-h*d)[0],-1,1))])
    for i,a in enumerate(L):
        for b in L[i+1:]:
            A=np.stack([a[:2],b[:2]])
            if abs(np.linalg.det(A))>1e-14:
                z=np.linalg.solve(A,-np.array([a[2],b[2]]))
                if np.dot(z,z)<1+1e-12:X.append(float(np.clip(z[0],-1,1)))
    X=np.sort(X);X=X[np.r_[True,np.diff(X)>1e-13]]
    th=np.arcsin(X);gn,gw=np.polynomial.legendre.leggauss(k);out=np.zeros(3)
    scale=r*r/(4*np.pi*np.sin(np.deg2rad(alpha)/2)**2)
    for a,b in zip(th[:-1],th[1:]):
        mid=(a+b)/2;half=(b-a)/2
        for angle,wx in zip(mid+half*gn,half*gw):
            x=np.sin(angle);c=np.cos(angle);Y=[-c,c]
            for la,lb,lc in L:
                if abs(lb)>1e-14:
                    y=-(la*x+lc)/lb
                    if -c<y<c:Y.append(y)
            Y=np.unique(Y);dy=(Y[1:]-Y[:-1])/2;ym=(Y[1:]+Y[:-1])/2
            y=(ym[:,None]+dy[:,None]*gn).ravel();wy=(dy[:,None]*gw).ravel()
            U=s+r*(x*u+y[:,None]*v);h=np.linalg.norm(U,axis=1);D=U/h[:,None]
            T=np.ones((len(D),3))
            for pane in glass.PANES:
                dz=pane[0]-p[2]
                if dz>1e-10:T*=glass.lookup(pane,p[0]+dz*D[:,0]/D[:,2],p[1]+dz*D[:,1]/D[:,2])
            if block and p[2]<2.65:
                dz=2.65-p[2];xx=p[0]+dz*D[:,0]/D[:,2];yy=p[1]+dz*D[:,1]/D[:,2]
                T[(xx>-.6)&(xx<.9)&(yy>.2)&(yy<3.4)]=0
            val=T**(1/D[:,2,None])*np.maximum(0,D@n)[:,None]
            out+=(val*(scale*wx*c*wy/h**3)[:,None]).sum(axis=0)
    return out
rng=np.random.default_rng(2997);results={}
for name,frame,alpha,block in [("sun",0,.25,False),("wide",1,3.,False),("blocker",1,.25,True)]:
    sx,sy=.08+frame*.15,.94-frame*.08
    P,N,K=view(frame,block);mask=(K>=0)&(K!=1)&(P[:,2]<3.99999);P=P[mask];N=N[mask]
    v,st,B=run(P,N,sx,sy,alpha,0,block=block)
    edge=np.where((st[:,0]>1)&(st[:,3]==0))[0];flat=np.where((st[:,0]==1)&(st[:,3]==0))[0]
    ids=np.r_[rng.choice(edge,min(64,len(edge)),replace=False),rng.choice(flat,min(64,len(flat)),replace=False)]
    r16=np.array([quadref(P[i],N[i],sx,sy,alpha,block,16) for i in ids])
    r24=np.array([quadref(P[i],N[i],sx,sy,alpha,block,24) for i in ids])
    results[name]={"queries":len(ids),"quad16_vs24":metric(r16,r24),"centroid_vs_independent24":metric(v[ids],r24),"bounds_violations_with_tol1e-9":int(np.count_nonzero(abs(v[ids]-r24)>B[ids]+1e-9)),"max_bound":float(B[ids].max())}
    # CPU cost comparisons include complete analytic partition and C++ precomputed source sample vectors.
    ts={k:[] for k in ["analytic","one","strat4","strat16","strat64"]}
    for rep in range(4):
        for key,num in ([("analytic",0),("one",1),("strat4",4),("strat16",16),("strat64",64)][::(1 if rep%2==0 else -1)]):
            t=time.perf_counter();run(P,N,sx,sy,alpha,num,block=block);ts[key].append(time.perf_counter()-t)
    results[name]["cpu_ms"]={k:float(1000*np.median(v[1:])) for k,v in ts.items()}
    if name=="sun":
        ids=rng.choice(edge,min(128,len(edge)),replace=False);PP,NN=P[ids],N[ids]
        rr=[];res={n:[] for n in ["analytic","matched","strat4","strat16","strat64"]}
        for j in range(12):
            x=sx+.012*np.sin(j*.43);y=sy+.008*np.cos(j*.31)
            ref,_,_=run(PP,NN,x,y,alpha,16384,.217);a,st,_=run(PP,NN,x,y,alpha,0);rr.append(ref);res["analytic"].append(a)
            for n,k in [("matched",-1),("strat4",4),("strat16",16),("strat64",64)]:
                q,_,_=run(PP,NN,x,y,alpha,k,.217,match=st[:,0]);res[n].append(q)
        R=np.asarray(rr)
        results["motion"]={"ray_frames":len(ids)*12,"methods":{n:{"linear":metric(np.asarray(q),R),"temporal":metric(np.diff(np.asarray(q),axis=0),np.diff(R,axis=0))} for n,q in res.items()}}
print(json.dumps(results,indent=2))

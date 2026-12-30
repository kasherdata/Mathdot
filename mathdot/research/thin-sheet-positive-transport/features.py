from study import *

def feature_test():
    m=rng.uniform(.015,1,2048); v=rng.uniform(.015,1,2048); g=np.geomspace(.0005,1,2048); gv=g[rng.permutation(len(g))]
    data=[]
    for t in [.075,.2,.5,1,2,4,8]:
      for w in [.15,.4,.65,.85,.97,1]:
        r=Layer(t,w,512); ref=r.angular(m,v);rg=r.angular(g,gv);c=[]
        for n in [8,16,32]:
          s=Layer(t,w,n)
          e,U=np.linalg.eigh(s.K); B=(U*(1-w*e)**-.5)@U.T
          # theoretical nonnegative via binomial series; guard floating tiny negative
          minB=B.min()
          B=np.maximum(B,0)
          for k in [33,65]:
            u=np.linspace(0,1,k);mu=u*u;mu[0]=1e-80
            b=B@s.p(mu)
            b=b.astype(np.float16).astype(float)
            # exact piecewise-linear integral against 2*u^3, mu dmu
            h=1/(k-1);aa=u[:-1];bb=u[1:]; I0=(bb**4-aa**4)/2
            I1=((2/5)*(bb**5-aa**5)-aa*I0)/h
            integ=b[:,:-1]@I0+np.diff(b,axis=1)@I1
            S=w/2*(b.T@(integ+integ[::-1]))
            # gamma^2; conservative bound incl omitted ballistic
            cap=min(1.,np.min((1-np.exp(-t/(u[1:]**2)))/np.maximum(1e-40,np.maximum(S[:-1],S[1:]))))
            def approx(l,v):
                a=np.array([np.interp(np.sqrt(l),u,row) for row in b])
                z=np.array([np.interp(np.sqrt(v),u,row) for row in b])
                return cap*w/4*l*np.sum(a*z,axis=0),cap*w/4*l*np.sum(a*z[::-1],axis=0)
            a=approx(m,v);ag=approx(g,gv)
            c.append([n,k,cap,minB,metrics(a[0],ref[0]),metrics(a[1],ref[1]),metrics(ag[0],rg[0]),metrics(ag[1],rg[1]),float(np.max(S)),float(np.max(cap*np.interp(np.sqrt(g),u,S)+np.exp(-t/g)))])
        data.append([t,w,c])
    print(json.dumps(dict(rows=data)))
feature_test()

from study import *

def matrix_lut():
  m=rng.uniform(.015,1,2048);v=rng.uniform(.015,1,2048);g=np.geomspace(.0005,1,2048);gv=g[rng.permutation(len(g))]
  rec=[]
  for t in [.075,.2,.5,1,2,4,8]:
    for w in [.15,.4,.65,.85,.97,1]:
      r=Layer(t,w,512); ref=r.angular(m,v);rg=r.angular(g,gv);rows=[]
      for k in [33,65,129]:
        u=np.linspace(0,1,k); mu=u*u;mu[0]=.00025
        p=r.p(mu);q=cho_solve(r.factor,p)
        F=w/4*p.T@q;T=w/4*p[::-1].T@q
        # symmetric packed tables underneath bilinear interpolation.
        F=((F+F.T)/2).astype(np.float16).astype(float)
        T=((T+T.T)/2).astype(np.float16).astype(float)
        # prevent FP16 saturation of strong grazing reflection by explicit refusal
        if not (np.all(np.isfinite(F)) and np.all(np.isfinite(T))):
          rows.append([k,"refused"]);continue
        h=1/(k-1);aa=u[:-1];bb=u[1:];I0=(bb**4-aa**4)/2
        I1=((2/5)*(bb**5-aa**5)-aa*I0)/h
        Z=F+T
        S=2*(Z[:,:-1]@I0+np.diff(Z,axis=1)@I1)
        uu=np.linspace(0,1,32*(k-1)+1); SS=np.interp(uu,u,S)
        cap=min(1.,np.min((-np.expm1(-t/(uu[1:]**2)))/np.maximum(1e-40,np.maximum(SS[:-1],SS[1:]))))
        def lin(A,l,v):
          xl=np.sqrt(l)*(k-1);xv=np.sqrt(v)*(k-1)
          il=np.minimum(k-2,xl.astype(int));iv=np.minimum(k-2,xv.astype(int))
          al=xl-il;av=xv-iv
          return (1-al)*((1-av)*A[il,iv]+av*A[il,iv+1])+al*((1-av)*A[il+1,iv]+av*A[il+1,iv+1])
        a=[cap*m*lin(F,m,v),cap*m*lin(T,m,v)];ag=[cap*g*lin(F,g,gv),cap*g*lin(T,g,gv)]
        rows.append([k,cap,metrics(a[0],ref[0]),metrics(a[1],ref[1]),metrics(ag[0],rg[0]),metrics(ag[1],rg[1]),float(np.max(S)),float(np.max(cap*np.interp(np.sqrt(g),u,S)+np.exp(-t/g)))])
      rec.append([t,w,rows])
  print(json.dumps(dict(rows=rec)))
matrix_lut()

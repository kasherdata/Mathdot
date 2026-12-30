from study import *

def single(t,w,l,v):
    R=w/4*l/(l+v)*(-np.expm1(-t*(1/l+1/v)))
    a=t/l;b=t/v;d=abs(a-b)
    ratio=np.ones_like(d);np.divide(-np.expm1(-d),d,out=ratio,where=d>1e-12)
    T=w/4*b*np.exp(-np.minimum(a,b))*ratio
    return R,T
def hybrid():
    m=rng.uniform(.015,1,2048);v=rng.uniform(.015,1,2048);g=np.geomspace(.0005,1,2048);gv=g[rng.permutation(len(g))]
    out=[]
    for t in [.075,.2,.5,1,2,4,8]:
      for w in [.15,.4,.65,.85,.97,1]:
        r=Layer(t,w,512); ref=r.angular(m,v);rg=r.angular(g,gv); sr=single(t,w,m,v);sg=single(t,w,g,gv);data=[]
        # fixed exact single (diffuse angular), coarse multiple only
        for k in [4,8,16,32]:
            s=Layer(t,w,k)
            def fn(l,v):
              p=s.p(l);q=cho_solve(s.factor,p)-p;po=s.p(v)
              z=single(t,w,l,v)
              return z[0]+w/4*l*np.sum(q*po,axis=0),z[1]+w/4*l*np.sum(q*po[::-1],axis=0)
            a=fn(m,v);ag=fn(g,gv)
            data.append([k,metrics(a[0],ref[0]),metrics(a[1],ref[1]),metrics(ag[0],rg[0]),metrics(ag[1],rg[1])])
        out.append([t,w,data,metrics(sr[0],ref[0]),metrics(sr[1],ref[1])])
    print(json.dumps(dict(rows=out)))
hybrid()

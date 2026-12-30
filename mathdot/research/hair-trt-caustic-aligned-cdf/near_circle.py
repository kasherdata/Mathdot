from probe import *
def near_circle():
    rows=[]
    for mu in [0.,.5,.70,.73,.85]:
      for ratio in [.95,.98,1.02,1.05]:
        g=ray_geo(mu,1.55,ratio=ratio)
        for j in [0,1]:
            a,_=ray_hist(g,TAUS[j]);b=exact(mu,1.55,TAUS[j])
            for sig in [.006,.02,.08,.25]:
                ref=blur(a,sig);v=blur(b,sig)
                rows.append(dict(mu=mu,ratio=ratio,tau=j,sigma=sig,TRT=metric(v[:,:3],ref[:,:3]),R=metric(v[:,3:],ref[:,3:]),tir=g['tir']))
    return rows
if __name__=='__main__':print(json.dumps(near_circle(),separators=(',',':')))

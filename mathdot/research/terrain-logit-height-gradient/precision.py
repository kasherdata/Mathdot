from study import *

def precision():
    import mpmath as mp
    mp.mp.dps=80
    z=rng.uniform(-60,60,6000); d=np.sign(rng.normal(size=len(z)))*10**rng.uniform(-10,2,len(z));T=10**rng.uniform(-6,6,len(z));dh=T*d
    # use exactly represented float32 inputs as reference, not hidden higher precision
    za=z.astype(np.float32);da=dh.astype(np.float32);ta=T.astype(np.float32)
    _,p,q,c=stable_weights(np.zeros_like(da),da,za,ta)
    pp=[];cc=[]
    for z0,dh0,t0 in zip(za,da,ta):
       zz=mp.mpf(float(z0));d0=mp.mpf(float(dh0))/mp.mpf(float(t0));tt=mp.mpf(float(t0))
       sig=lambda x:1/(1+mp.exp(-x))
       pp.append(float(sig(zz+d0)));cc.append(float(tt*(sig(zz+d0)-sig(zz))))
    pp=np.array(pp);cc=np.array(cc);na=ta*(expit(za+da/ta).astype(np.float32)-expit(za).astype(np.float32))
    # absolute coefficient error normalized by max possible exact bound; relative only where physically significant
    bound=ta.astype(float)*np.tanh(abs(da.astype(float)/ta.astype(float))/4)
    den=np.maximum(1e-30,bound)
    e=abs(c-cc);f=abs(na-cc);m=abs(cc)>1e-12
    print(json.dumps(dict(count=len(za),p_max=float(np.max(abs(p-pp))),pair_sum=float(np.max(abs(p+q-1))),coef_stable_norm_max=float(np.max(e/den)),coef_naive_norm_max=float(np.max(f/den)),coef_stable_relative_significant=float(np.max(e[m]/abs(cc[m]))),coef_naive_relative_significant=float(np.max(f[m]/abs(cc[m]))),stable_nonfinite=int(np.sum(~np.isfinite(c))),naive_zero_lost=int(np.sum((na==0)&m)),stable_zero_lost=int(np.sum((c==0)&m)),stable_max_abs=float(e.max()),naive_max_abs=float(f.max()))))
precision()

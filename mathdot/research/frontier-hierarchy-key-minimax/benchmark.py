"""Independent synthetic planar skeletal key selection; no user assets."""
import numpy as np
import itertools, json, time
from functools import lru_cache

P=[-1,0,1,2,3,2,5,6,7,2,9,10,11,0,13,14,0,16,17]
R=np.array([[0,0],[0,.18],[0,.24],[0,.18],[0,.14],[-.18,.10],[-.27,0],[-.26,0],[-.12,0],[.18,.1],[.27,0],[.26,0],[.12,0],[-.11,0],[0,-.42],[0,-.40],[.11,0],[0,-.42],[0,-.40]])
J=len(P); TIP=[4,8,12,15,18]; T=np.linspace(0,2,61); V=np.linspace(0,2,481)
def motion(f,seed,t):
    r=np.random.default_rng(seed); a=np.zeros((len(t),J)); root=np.zeros((len(t),2)); root[:,1]=.9
    phase=r.uniform(-np.pi,np.pi,J); rates=r.uniform(.75,1.6,J)
    if f=='walk':
        root[:,0]=.6*t; root[:,1]+=.018*np.sin(2*np.pi*2.4*t+phase[0])
        scale=np.array([.06,.07,.10,.06,.08,.35,.48,.20,.11,.35,.48,.20,.11,.25,.39,.12,.25,.39,.12])
        a=scale*np.sin(2*np.pi*t[:,None]*rates+phase)
    elif f=='gesture':
        centers=r.uniform(.4,1.6,J); widths=r.uniform(.12,.55,J); scale=r.uniform(.04,.35,J)
        a=scale*np.exp(-((t[:,None]-centers)/widths)**2)*np.sin(2*np.pi*t[:,None]*(rates+1.5)+phase)
        a[:,5:9]*=2.3; a[:,9:13]*=.4
        root[:,1]+=.035*np.exp(-((t-.9)/.4)**2)
    elif f=='bursts':
        for j in range(J):
            c=r.uniform(.14,1.86); w=r.uniform(.035,.16); s=r.uniform(-.6,.6)
            a[:,j]=s*np.exp(-((t-c)/w)**2)
        root[:,0]=.08*np.sin(2*np.pi*2.5*t)*np.exp(-((t-1)/.35)**2)
    elif f=='subframe': a[:,6]=.25*np.sin(2*np.pi*30*t)
    return a,root

def fk(a,root):
    theta=np.empty_like(a); pos=np.empty((*a.shape,2)); probes=np.empty((*a.shape,3,2))
    for j,p in enumerate(P):
        if p<0: theta[:,j]=a[:,j]; pos[:,j]=root
        else:
            theta[:,j]=a[:,j]+theta[:,p]
            c,s=np.cos(theta[:,p]),np.sin(theta[:,p]); x,y=R[j]
            pos[:,j]=pos[:,p]+np.stack((c*x-s*y,s*x+c*y),1)
        c,s=np.cos(theta[:,j]),np.sin(theta[:,j])
        probes[:,j,0]=pos[:,j]; probes[:,j,1]=pos[:,j]+.08*np.stack((c,s),1); probes[:,j,2]=pos[:,j]+.08*np.stack((-s,c),1)
    return pos,probes

def interp(a,r,t,keys,target):
    k=np.array(keys); a=a[k].astype(np.float32).astype(float); r=r[k].astype(np.float32).astype(float); times=t[k]
    hi=np.clip(np.searchsorted(times,target,'right'),1,len(k)-1); lo=hi-1
    v=(target-times[lo])/(times[hi]-times[lo])
    return a[lo]+v[:,None]*(a[hi]-a[lo]), r[lo]+v[:,None]*(r[hi]-r[lo])

def solve(cost,n,k,candidates):
    c=np.asarray(candidates); m=len(c); dp=np.full((k,m),np.inf); parent=np.full((k,m),-1); dp[0,0]=0
    for b in range(1,k):
        for j in range(b,m):
            v=np.array([max(dp[b-1,i],cost(int(c[i]),int(c[j]))[0]) for i in range(b-1,j)])
            p=int(np.argmin(v))+b-1; dp[b,j]=v[p-b+1]; parent[b,j]=p
    j=m-1; path=[int(c[j])]
    for b in range(k-1,0,-1): j=int(parent[b,j]); path.append(int(c[j]))
    return path[::-1],float(dp[-1,-1])

def trial(f,seed,budget):
    a,r=motion(f,seed,T); ar,rr=motion(f,seed,V); _,m=fk(a,r); rp,rm=fk(ar,rr)
    def make_cost(mode):
        @lru_cache(None)
        def cost(i,j):
            t=T[i:j+1]; aa,ro=interp(a,r,T,[i,j],t)
            if mode=='local': e=np.maximum(np.max(np.abs(aa-a[i:j+1]),1),2*np.linalg.norm(ro-r[i:j+1],axis=1))
            else: e=np.linalg.norm(fk(aa,ro)[1]-m[i:j+1],axis=-1).max((1,2))
            if j==i+1:return float(e.max()),i
            return float(e.max()),i+1+int(np.argmax(e[1:-1]))
        return cost
    def greedy(c,k):
        keys=[0,len(T)-1]
        while len(keys)<k:
            _,p=max(c(i,j) for i,j in zip(keys,keys[1:]) if j>i+1)
            keys=sorted(keys+[p])
        return keys
    methods={}; start=time.perf_counter(); uniform=np.rint(np.linspace(0,len(T)-1,budget)).astype(int).tolist(); methods['uniform']=(uniform,0,0)
    for mode in ['local','hierarchy']:
        c=make_cost(mode); start=time.perf_counter(); keys=greedy(c,budget); methods[mode+'_greedy']=(keys,1000*(time.perf_counter()-start),c.cache_info().misses)
    c=make_cost('hierarchy'); start=time.perf_counter(); candidates=greedy(c,min(2*budget,len(T))); opt,val=solve(c,len(T),budget,candidates); methods['restricted_dp']=(opt,1000*(time.perf_counter()-start),c.cache_info().misses)
    cfull=make_cost('hierarchy'); start=time.perf_counter(); optfull,valfull=solve(cfull,len(T),budget,list(range(len(T)))); methods['full_dp']=(optfull,1000*(time.perf_counter()-start),cfull.cache_info().misses)
    assert valfull<=val+1e-12
    # Separate exhaustive combination check at 9 candidate frames, 4 keys.
    cand=list(range(0,9)); path,small=solve(cfull,len(T),4,cand)
    brute=min(max(cfull(i,j)[0] for i,j in zip([0,*p],[*p,8])) for p in itertools.combinations(range(1,8),2))
    assert abs(small-brute)<1e-12
    out=[]
    for name,(keys,ms,calls) in methods.items():
        aa,ro=interp(a,r,T,keys,V); pp,mm=fk(aa,ro); d=np.linalg.norm(mm-rm,axis=-1)
        e=np.linalg.norm(pp[:,TIP]-rp[:,TIP],axis=-1)
        out.append(dict(method=name,keys=keys,dense_max_mm=float(d.max()*1000),dense_rms_mm=float(np.sqrt(np.mean(d*d))*1000),tip_p95_mm=float(np.quantile(e,.95)*1000),sample_max_mm=max(cfull(i,j)[0] for i,j in zip(keys,keys[1:]))*1000,encode_ms=ms,cost_evals=calls))
    assert out[-1]['sample_max_mm']<=min(o['sample_max_mm'] for o in out)+1e-8
    return out
if __name__=='__main__':
    rows=[]
    for f in ['walk','gesture','bursts']:
        for seed in [1227,919,8211]:
            for k in [8,12]:
                for row in trial(f,seed,k): rows.append(dict(family=f,seed=seed,budget=k,**row))
    a,r=motion('subframe',0,T); ar,rr=motion('subframe',0,V); _,ref=fk(ar,rr); _,out=fk(*interp(a,r,T,list(range(len(T))),V))
    negative=float(1000*np.max(np.linalg.norm(out-ref,axis=-1)))
    assert negative>20
    summary={}
    for k in [8,12]:
        summary[k]={}
        for method in ['uniform','local_greedy','hierarchy_greedy','restricted_dp','full_dp']:
            q=[r for r in rows if r['budget']==k and r['method']==method]; summary[k][method]={p:float(np.median([r[p] for r in q])) for p in ['sample_max_mm','dense_max_mm','tip_p95_mm','encode_ms','cost_evals']}
    report=dict(source_frames=len(T),dense_frames=len(V),joints=J,subframe_negative_max_mm=negative,summary=summary,rows=rows)
    print(json.dumps(report,indent=2))

"""Public-safe synthetic skeletal animation key reduction, no game assets."""
import json, time, heapq, platform, statistics as stats
from pathlib import Path
import numpy as np
import scipy
from scipy.spatial.transform import Rotation, Slerp

PARENTS=np.array([-1,0,1,2,3,2,5,6,7,2,9,10,11,0,13,14,0,16,17])
REST=np.array([[0,0,0],[0,0,.16],[0,0,.23],[0,0,.18],[0,0,.13],
[-.17,0,.12],[-.27,0,0],[-.26,0,0],[-.13,0,0],[.17,0,.12],[.27,0,0],[.26,0,0],[.13,0,0],
[-.1,0,-.05],[0,0,-.41],[0,.11,-.40],[.1,0,-.05],[0,0,-.41],[0,.11,-.40]])
N=len(PARENTS)
# Virtual skin probes: rigid per-joint axis markers, not actual blended mesh vertices.
MARK=np.array([[0,0,0],[.075,0,0],[0,.075,0],[0,0,.075]])
TIPS=np.array([4,8,12,15,18])
SRC=60;EVAL=240;DUR=2.
SEEDS=[20261228,31,97,233];FAMILIES=['steady','greeting','bursts'];BUDGETS=[8,12,20]
T=np.arange(round(DUR*SRC)+1)/SRC
V=np.arange(round(DUR*EVAL)+1)/EVAL

def motion(family,seed,t):
    rng=np.random.default_rng(seed);p=rng.uniform(-.5,.5);phase=rng.uniform(-np.pi,np.pi)
    rv=np.zeros((len(t),N,3));root=np.zeros((len(t),3));root[:,2]=.9
    w=2*np.pi*(1.25+.12*p)*t+phase
    if family=='steady':
        root[:,1]=.7*t;root[:,2]+=.018*np.sin(2*w)
        rv[:,0,2]=.08*np.sin(w);rv[:,1,0]=.04*np.sin(w);rv[:,2,2]=.10*np.sin(w+1)
        for s,ia,ie,ih,il,ik,ifoot in [(1,6,7,8,13,14,15),(-1,10,11,12,16,17,18)]:
            rv[:,ia,1]=s*.35*np.sin(w);rv[:,ie,1]=s*(.20+.10*np.cos(w))
            rv[:,il,0]=s*.45*np.sin(w);rv[:,ik,0]=.17+.13*np.maximum(0,s*np.sin(w));rv[:,ifoot,0]=.10*np.sin(w+s)
        rv[:,4,2]=.08*np.cos(w)
    elif family=='greeting':
        c=.72+.2*p;envelope=np.exp(-((t-c)/.33)**4);root[:,2]-=.015*envelope
        rv[:,2,2]=.14*envelope
        rv[:,5,1]=-.44*envelope;rv[:,6,1]=-.95*envelope;rv[:,7,2]=.4*envelope
        rv[:,8,0]=.7*envelope*np.sin(2*np.pi*(5.5+.4*p)*t+phase)
        rv[:,8,2]=.22*envelope*np.cos(2*np.pi*3.4*t)
        rv[:,4,1]=.12*envelope;rv[:,4,2]=-.1*envelope
    elif family=='bursts':
        for j,(bone,width,amp) in enumerate([(0,.10,.22),(2,.095,.24),(6,.06,.48),(10,.08,.5),(14,.10,.26),(17,.07,.23),(8,.055,.75),(12,.07,.65),(4,.09,.17)]):
            ctr=.18+j*.178+rng.uniform(-.055,.055); a=np.exp(-((t-ctr)/width)**2);axis=rng.normal(size=3);axis/=np.linalg.norm(axis)
            rv[:,bone,:]+=a[:,None]*amp*axis[None,:]
        root[:,2]-=.05*np.exp(-((t-1.05)/.18)**2)
        root[:,0]=.045*np.sin(2*np.pi*2.5*t)*np.exp(-((t-1.05)/.4)**2)
    elif family=='subframe':
        rv[:,6,1]=.28*np.sin(2*np.pi*SRC*t)
    elif family=='rest':
        pass
    else:raise ValueError(family)
    q=Rotation.from_rotvec(rv.reshape(-1,3)).as_quat().reshape(len(t),N,4)
    return q,root

def fk(q,root):
    local=Rotation.from_quat(q.reshape(-1,4)).as_matrix().reshape(len(q),N,3,3)
    G=np.empty_like(local);pos=np.empty((len(q),N,3))
    for i,p in enumerate(PARENTS):
        if p<0:G[:,i]=local[:,i];pos[:,i]=root
        else:
            G[:,i]=G[:,p]@local[:,i];pos[:,i]=pos[:,p]+np.einsum('tij,j->ti',G[:,p],REST[i])
    probes=pos[:,:,None,:]+np.einsum('tnij,pj->tnpi',G,MARK)
    return pos,probes

def slerp(a,b,u):
    dot=np.sum(a*b,axis=-1,keepdims=True);b=np.where(dot<0,-b,b);dot=np.clip(np.abs(dot),0,1)
    theta=np.arccos(dot);sn=np.sin(theta);small=sn<1e-7;safe=np.where(small,1,sn)
    u=np.asarray(u)[...,None,None]
    qa=np.sin((1-u)*theta)/safe*a+np.sin(u*theta)/safe*b
    qa=np.where(small,(1-u)*a+u*b,qa)
    return qa/np.linalg.norm(qa,axis=-1,keepdims=True)
def angle(a,b): return 2*np.arccos(np.clip(np.abs(np.sum(a*b,axis=-1)),0,1))

# Separate SciPy exact comparison of vectorized interpolation including sign reversals.
rg=np.random.default_rng(812);a=Rotation.random(64,random_state=rg).as_quat();b=Rotation.random(64,random_state=rg).as_quat();b[::2]*=-1
u=np.linspace(0,1,17);got=slerp(a[None,:,:],b[None,:,:],u)
for j in range(64):
    oracle=Slerp([0,1],Rotation.from_quat(np.stack([a[j],b[j]])))(u).as_quat()
    assert np.max(angle(got[:,j],oracle))<8e-8
q0,r0=motion('rest',0,np.array([0.]));p0,m=fk(q0,r0)
for i,p in enumerate(PARENTS):
    target=r0[0] if p<0 else p0[0,p]+REST[i];assert np.max(abs(p0[0,i]-target))<1e-12

def in_segment(q,r,i,j):
    u=np.arange(j-i+1)/(j-i)
    v=slerp(q[i:i+1],q[j:j+1],u);root=r[i]+u[:,None]*(r[j]-r[i]);return v,root

def interval(q,r,pr,i,j,method):
    v,root=in_segment(q,r,i,j)
    if method=='object':
        _,m=fk(v,root);e=np.linalg.norm(m-pr[i:j+1],axis=-1).max(axis=(1,2))
    elif method=='angle':
        # Conventional local max angle; root translation in equivalent angle using 0.5m lever.
        e=np.maximum(angle(v,q[i:j+1]).max(axis=1),2*np.linalg.norm(root-r[i:j+1],axis=1))
    else:raise ValueError(method)
    e[0]=e[-1]=-1.;idx=int(np.argmax(e));return float(max(0,e[idx])),i+idx

def greedy(q,r,pr,budgets,method):
    tt=time.perf_counter();n=len(q);keys={0,n-1};h=[];states={}
    def push(i,j):
        if j>i+1:
            e,k=interval(q,r,pr,i,j,method);heapq.heappush(h,(-e,i,k,j))
    push(0,n-1)
    for count in range(3,max(budgets)+1):
        _,i,k,j=heapq.heappop(h);assert i<k<j;keys.add(k);push(i,k);push(k,j)
        if count in budgets:states[count]=(sorted(keys),(time.perf_counter()-tt)*1000)
    return states
def decode(q,root,keys,src_t,eval_t):
    # Actual storage model: uint16 key frame index, float32 root translation and quaternions.
    tt=time.perf_counter();idx=np.asarray(keys,dtype=np.uint16); qt=q[idx].astype(np.float32).astype(np.float64);qt/=np.linalg.norm(qt,axis=-1,keepdims=True)
    rt=root[idx].astype(np.float32).astype(np.float64);kt=src_t[idx]
    jj=np.clip(np.searchsorted(kt,eval_t,side='right'),1,len(kt)-1);ii=jj-1
    u=(eval_t-kt[ii])/(kt[jj]-kt[ii]);v=slerp(qt[ii],qt[jj],u);r=rt[ii]+u[:,None]*(rt[jj]-rt[ii])
    p,m=fk(v,r)
    return v,r,p,m,(time.perf_counter()-tt)*1000/len(eval_t)
def metrics(v,r,p,m,ref_q,ref_p,ref_m):
    d=np.linalg.norm(m-ref_m,axis=-1);j=np.linalg.norm(p[:,TIPS]-ref_p[:,TIPS],axis=-1)
    return dict(probe_rms_mm=float(1000*np.sqrt(np.mean(d*d))),probe_max_mm=float(1000*np.max(d)),tip_p95_mm=float(1000*np.quantile(j,.95)),
        local_angle_p95_deg=float(np.rad2deg(np.quantile(angle(v,ref_q),.95))))
def dp_minimax(q,r,pr,budget):
    # Small-case exact all-pairs bottleneck path on sampled frames, no heuristic.
    n=len(q);cost=np.full((n,n),np.inf)
    for i in range(n-1):
        cost[i,i+1]=0
        for j in range(i+2,n):cost[i,j]=interval(q,r,pr,i,j,'object')[0]
    dp=np.full((budget,n),np.inf);par=np.full((budget,n),-1);dp[0,0]=0
    for b in range(1,budget):
        for j in range(b,n):
            v=np.maximum(dp[b-1,:j],cost[:j,j]);p=int(np.argmin(v));dp[b,j]=v[p];par[b,j]=p
    keys=[n-1];j=n-1
    for b in range(budget-1,0,-1):j=int(par[b,j]);keys.append(j)
    return sorted(keys),float(dp[-1,-1]),cost
results=[]
for family in FAMILIES:
    for seed in SEEDS:
        q,r=motion(family,seed,T);qr,rr=motion(family,seed,V)
        _,pr=fk(q,r);rp,rm=fk(qr,rr)
        a=greedy(q,r,pr,BUDGETS,'angle');o=greedy(q,r,pr,BUDGETS,'object')
        for budget in BUDGETS:
            for method,(keys,encode_ms) in [('uniform',(np.linspace(0,len(q)-1,budget).round().astype(int).tolist(),0.0)),('angle',a[budget]),('object',o[budget])]:
                v,root,p,m,dt=decode(q,r,keys,T,V);ms=metrics(v,root,p,m,qr,rp,rm)
                results.append(dict(family=family,seed=seed,budget=budget,method=method,keys=keys,encode_ms=encode_ms,decode_ms_frame=dt,
                  bytes_pose_stream=budget*(2+4*(3+4*N)),**ms))
# Exact smaller sampled minimax oracle, evaluates 25 frames over same 2s, budget 8 on one held-out seed/family.
oracle=[]
for family in FAMILIES:
    smallT=np.linspace(0,DUR,25);q,r=motion(family,233,smallT);_,pr=fk(q,r)
    tt=time.perf_counter();opt,val,cost=dp_minimax(q,r,pr,8);dt=(time.perf_counter()-tt)*1000
    gr,_=greedy(q,r,pr,[8],'object')[8]
    observed=max(cost[i,j] for i,j in zip(opt,opt[1:]));heur=max(cost[i,j] for i,j in zip(gr,gr[1:]))
    assert abs(observed-val)<1e-12 and heur+1e-12>=val
    # Independent complete brute-force enumeration for reduced 9-frame/4-key subproblem, no DP recurrence.
    import itertools
    bq,br=motion(family,233,np.linspace(0,DUR,9));_,bpr=fk(bq,br)
    _,dsmall,ct=dp_minimax(bq,br,bpr,4);brute=min(max(ct[i,j] for i,j in zip([0,*pair],[*pair,8])) for pair in itertools.combinations(range(1,8),2))
    assert abs(brute-dsmall)<1e-12
    oracle.append(dict(family=family,greedy_max_mm=1000*heur,optimal_max_mm=1000*val,ratio=heur/max(val,1e-15),dp_ms=dt,greedy_keys=gr,optimal_keys=opt,brute_9frame_4key_agrees=True))
# Aliasing negative control: no source keys detect a sub-frame 60Hz oscillation.
q,r=motion('subframe',31,T);qr,rr=motion('subframe',31,V);rp,rm=fk(qr,rr);v,ro,p,m,_=decode(q,r,list(range(len(T))),T,V)
control=metrics(v,ro,p,m,qr,rp,rm);assert control['probe_max_mm']>1
# Identity / full sampled reconstruction controls.
q,r=motion('rest',31,T);rp,rm=fk(q,r)
v,ro,p,m,_=decode(q,r,[0,len(T)-1],T,T);assert np.max(abs(m-rm))<1e-6
q,r=motion('bursts',31,T);rp,rm=fk(q,r);v,ro,p,m,_=decode(q,r,list(range(len(T))),T,T);assert np.max(abs(m-rm))<1e-6
summary={}
for budget in BUDGETS:
    summary[str(budget)]={}
    for method in ['uniform','angle','object']:
        u=[x for x in results if x['budget']==budget and x['method']==method]
        summary[str(budget)][method]={k:round(stats.median([x[k] for x in u]),5) for k in ['probe_rms_mm','probe_max_mm','tip_p95_mm','local_angle_p95_deg','encode_ms','decode_ms_frame']}
        summary[str(budget)][method]['worst_probe_max_mm']=round(max(x['probe_max_mm'] for x in u),5)
    for baseline in ['uniform','angle']:
        wins=0
        for family in FAMILIES:
            for seed in SEEDS:
                a=next(x for x in results if x['budget']==budget and x['family']==family and x['seed']==seed and x['method']==baseline)
                o=next(x for x in results if x['budget']==budget and x['family']==family and x['seed']==seed and x['method']=='object')
                wins+=o['probe_max_mm']<a['probe_max_mm']
        summary[str(budget)]['object_max_wins_vs_'+baseline]=wins
report=dict(seed_list=SEEDS,families=FAMILIES,joints=N,source_frames=len(T),heldout_eval_frames=len(V),source_fps=SRC,eval_fps=EVAL,
   sample_stream_bytes_full=len(T)*(2+4*(3+4*N)),python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,summary=summary,oracle=oracle,subframe_negative=control,per_clip=results)
Path('pose-key-results.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='per_clip'},indent=2))

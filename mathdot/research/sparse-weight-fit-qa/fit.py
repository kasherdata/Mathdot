import numpy as np,json,itertools,time
from scipy.optimize import minimize
from pathlib import Path
D=json.load(open('fixture.json'))['rows'];N=json.load(open('native.json'))
def quant(w):
    q=np.floor(np.maximum(w,0)*65535).astype(int)
    # Restrict residual codes to nonzero support, preserve support bound exactly.
    frac=w*65535-q
    need=65535-q.sum()
    ids=np.flatnonzero(w>0)
    for i in ids[np.argsort(-frac[ids],kind='stable')[:need]]:q[i]+=1
    assert q.sum()==65535 and np.all(q>=0)
    return q
class Solver:
    def __init__(self,A,b):
        self.A=A;self.b=b;self.n=A.shape[1];self.cache={};self.calls=0
    def face(self,s):
        s=tuple(sorted(s))
        if s in self.cache:return self.cache[s]
        self.calls+=1
        sub=self.A[:,s];x=np.zeros(self.n)
        if len(s)==1:x[s[0]]=1.
        else:
            z=np.linalg.lstsq(sub[:,:-1]-sub[:,[-1]],self.b-sub[:,-1],rcond=1e-12)[0]
            z=np.r_[z,1-z.sum()]
            if np.min(z)<-1e-10:self.cache[s]=None;return None
            z=np.maximum(z,0);z/=z.sum();x[list(s)]=z
        e=np.sum((self.A@x-self.b)**2)
        self.cache[s]=(e,x)
        return self.cache[s]
    def restricted(self,s):
        s=tuple(sorted(s));best=None
        for k in range(1,len(s)+1):
            for sub in itertools.combinations(s,k):
                a=self.face(sub)
                if a is not None and (best is None or a[0]<best[0]-1e-16):best=a
        return best
    def exhaustive(self,k):
        return self.restricted(tuple(range(self.n))) if k==self.n else min((a for j in range(1,k+1) for s in itertools.combinations(range(self.n),j) if (a:=self.face(s)) is not None),key=lambda a:a[0])
def dense(A,b):
    scale=max(1e-12,b@b)
    fun=lambda x:np.sum((A@x-b)**2)/scale
    jac=lambda x:2*A.T@(A@x-b)/scale
    n=A.shape[1]
    r=minimize(fun,np.ones(n)/n,jac=jac,bounds=[(0,1)]*n,constraints=[{'type':'eq','fun':lambda x:x.sum()-1,'jac':lambda x:np.ones(n)}],method='SLSQP',options={'ftol':1e-13,'maxiter':200})
    x=np.maximum(r.x,0);x/=x.sum()
    return x,r.success
def greedy(S,k):
    support=[];best=None
    for j in range(k):
        choices=[]
        for i in range(S.n):
            if i not in support:
                e,x=S.restricted(support+[i]);choices.append((e,i,x))
        e,i,x=min(choices,key=lambda a:a[0]);support.append(i);best=(e,x)
    return best,tuple(support)
def swap(S,start,k):
    e,x=start;ss=list(np.flatnonzero(x>1e-13))
    for i in np.argsort(-x):
        if len(ss)>=k:break
        if i not in ss:ss.append(i)
    for _ in range(4):
        best=(e,x,ss)
        for i in ss:
            for j in range(S.n):
                if j in ss:continue
                trial=[z for z in ss if z!=i]+[j];ee,xx=S.restricted(trial)
                if ee<best[0]-1e-16:best=(ee,xx,trial)
        if best[0]>=e-1e-16:break
        e,x,ss=best
    return e,x
stats={};solutions=[];bad=0;oracle=0;densefail=0;ambiguous=0;err_quant=0.;max_diff=0
for idx,(row,raw) in enumerate(zip(D,N)):
    f=row['family'];n=row['n'];k=row['k'];T=np.array(raw) # [pose,bone,3]
    truth=np.array(row['truth_q'])/65535
    target=np.einsum('pbi,b->pi',T,truth)+np.array(row['noise'])
    if f==5:target[6:]=np.einsum('pbi,b->pi',T[6:],np.array(row['shift_q'])/65535)
    A=T[:6,:n].transpose(0,2,1).reshape(-1,n);b=target[:6].reshape(-1)
    # Remove common coordinate offset (sum weights=1), improves especially large world coordinates.
    center=A.mean(1);A=A-center[:,None];b=b-center
    start=time.perf_counter();S=Solver(A,b);de,ok=dense(A,b);densefail+=not ok
    topidx=np.argsort(-de,kind='stable')[:k];top=S.restricted(topidx)
    gr,_=greedy(S,k);st=min([top,gr],key=lambda z:z[0]);strong=swap(S,st,k)
    mid=time.perf_counter();calls1=S.calls
    exact=S.exhaustive(k);end=time.perf_counter();calls2=S.calls-calls1
    if exact[0]>strong[0]+1e-12:bad+=1
    # independent optimizer for chosen face, no equality-elimination implementation.
    if idx%6==0:
        supp=np.flatnonzero(exact[1]>1e-10);x,ok2=dense(A[:,supp],b);e=np.sum((A[:,supp]@x-b)**2)
        if abs(e-exact[0])>1e-9:oracle+=1
    ax=exact[1]
    ambiguous_here=False;altgap=1e30
    for z in S.cache.values():
        if z is None or np.count_nonzero(z[1]>1e-10)>k:continue
        if np.sum(abs(z[1]-ax))>.10:
            gap=z[0]-exact[0];altgap=min(altgap,gap)
            if gap<=6*(.0001**2)+1e-14:ambiguous_here=True
    # Exact duplicate training trajectories defeat identity even when leaked weight is small.
    duplicate=False
    for i in range(n):
        for j in range(i):
            if np.linalg.norm(A[:,i]-A[:,j])<=1e-10 and (ax[i]+ax[j])>1e-10:duplicate=True
    active=np.flatnonzero(ax>1e-10)
    rank_amb=False
    if len(active)>1:
        M=A[:,active[:-1]]-A[:,[active[-1]]]
        sv=np.linalg.svd(M,compute_uv=False)
        rank_amb=sv[-1]<=1e-9*max(1.,sv[0])
    ambiguous_here=ambiguous_here or duplicate or rank_amb
    ambiguous+=ambiguous_here
    prior=np.array(row['prior_q'][:n],int);assert prior.sum()==65535
    codes=[prior,quant(top[1]),quant(gr[1]),quant(strong[1]),quant(exact[1])]
    if any(np.count_nonzero(q)>k or q.sum()!=65535 for q in codes):bad+=1
    mats=np.array(codes)/65535
    pred=np.einsum('pbi,kb->kpi',T[:,:n],mats)
    se=np.sum((pred-target)**2,axis=-1)
    # Refuse kinematic ambiguity, and require per-pose train and independent validation no worse than geometry prior.
    # Holdout poses 9..11 not used by gate. Reject nonrepresentable fit if train RMS > authored 4mm.
    # Separate explicitly stricter author QA gate; strong practical local fit, exact search audit only.
    # Absolute tolerances are example authored 4/6/8mm, not universal anatomical targets.
    good=(not ambiguous_here and np.sqrt(se[3,:6].mean())<=.004 and np.sqrt(se[3,6:9].mean())<=.006 and np.sqrt(se[3,6:9].max())<=.008 and np.all(se[3,:9]<=se[0,:9]+1e-14) and np.any(se[3,:9]<se[0,:9]-1e-14))
    final=codes[3] if good else prior
    fp=np.einsum('pbi,b->pi',T[:,:n],final/65535)
    se=np.vstack([se,np.sum((fp-target)**2,axis=-1)])
    code=np.vstack([codes,final]);err_quant=max(err_quant,abs(np.sum((A@(codes[4]/65535)-b)**2)-exact[0]))
    # Native source semantics exact integer sum assumed; prior/fitted leakage relative planted support only.
    leakage=np.sum(code[:,truth[:n]==0],axis=1)/65535
    weight_l1=np.sum(abs(code/65535-truth[:n]),axis=1)+truth[n]
    stats.setdefault((f,k),[]).append((se,leakage,weight_l1,good,ambiguous_here,(mid-start)*1000,(end-mid)*1000,calls1,calls2,altgap))
    solutions.append({'family':f,'k':k,'n':n,'p':row['p'],'q':code.tolist(),'pred':np.einsum('pbi,kb->kpi',T[:,:n],code/65535).tolist(),'accepted':bool(good)})
print('methods prior,dense-top-k,greedy,strong-local-swap,exact,guarded')
print('cases',len(D),'dense failed',densefail,'objective bad',bad,'independent face solver mismatches',oracle,'ambiguous',ambiguous,'max quantized SSE vs continuous gap',err_quant)
total_exact_improve=0
for (f,k),r in stats.items():
    se=np.array([x[0] for x in r]);leak=np.array([x[1] for x in r]);l1=np.array([x[2] for x in r])
    tr=np.sqrt(se[:,:,:6].mean((0,2)))*1000;va=np.sqrt(se[:,:,6:9].mean((0,2)))*1000;ho=np.sqrt(se[:,:,9:].mean((0,2)))*1000
    better=np.sum(se[:,4,:6].sum(1)<se[:,3,:6].sum(1)-1e-10);total_exact_improve+=better
    print('family',f,'k',k,'train/val/hold RMS mm',tr.tolist(),va.tolist(),ho.tolist(),'exact better than strong count',better,'accepted',sum(x[3] for x in r),'ambiguous',sum(x[4] for x in r),'heldout guarded worse than prior cases',np.sum(np.any(se[:,5,9:]>se[:,0,9:]+1e-14,axis=1)))
    print('  weight leakage',leak.mean(0).tolist(),'weight L1',l1.mean(0).tolist(),'median ms strong/exact incremental',np.median([x[5] for x in r]),np.median([x[6] for x in r]),'median face eval counts',np.median([x[7] for x in r]),np.median([x[8] for x in r]))
print('total exact train better vs strong quantized',total_exact_improve)
Path('solutions.json').write_text(json.dumps({'rows':solutions},separators=(',',':')))
assert bad==0 and oracle==0

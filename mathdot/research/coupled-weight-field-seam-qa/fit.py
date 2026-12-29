import numpy as np,json,itertools,time
from scipy import sparse
from scipy.sparse.linalg import spsolve
from pathlib import Path
D=json.load(open('fixture.json'))['rows'];N=json.load(open('native.json'))
def simplex(x):
    u=np.sort(x,axis=-1)[:,::-1];c=np.cumsum(u,axis=1)-1
    rho=np.sum(u-c/np.arange(1,u.shape[1]+1)>0,axis=1)-1
    th=c[np.arange(len(x)),rho]/(rho+1)
    return np.maximum(x-th[:,None],0)
def quant(w):
    out=[]
    for v in w:
        v=np.maximum(v,0);v/=v.sum();q=np.floor(v*65535).astype(int)
        for i in np.argsort(-(v*65535-q),kind='stable')[:65535-q.sum()]:q[i]+=1
        assert q.sum()==65535 and np.min(q)>=0
        out.append(q)
    return np.array(out)
def solve_ind(A,b):
    V=A.shape[0];x=np.zeros((V,4));best=np.full(V,np.inf)
    for n in range(1,5):
        for ss in itertools.combinations(range(4),n):
            sub=A[:,:,ss] if n==1 else A[:,:,list(ss)] # [V,m,n]
            for i in range(V):
                if n==1:w=np.ones(1)
                else:
                    z=np.linalg.lstsq(sub[i,:,:-1]-sub[i,:,[-1]].T,b[i]-sub[i,:,-1],rcond=1e-12)[0]
                    w=np.r_[z,1-z.sum()]
                    if np.min(w)<-1e-10:continue
                    w=np.maximum(w,0);w/=w.sum()
                e=np.sum((sub[i]@w-b[i])**2)
                if e<best[i]-1e-16:best[i]=e;x[i]=0;x[i,list(ss)]=w
    assert np.isfinite(best).all()
    return x
def lap(V,edges):
    e=np.array(sorted(edges),dtype=int)
    if len(e)==0:return sparse.csr_matrix((V,V))
    i=np.r_[e[:,0],e[:,1]];j=np.r_[e[:,1],e[:,0]]
    adj=sparse.coo_matrix((np.ones(len(i)),(i,j)),shape=(V,V)).tocsr()
    return sparse.diags(np.array(adj.sum(1)).ravel())-adj
def coupled(A,b,conf,L,lam,x0):
    H=np.einsum('vmi,vmj,v->vij',A,A,conf);g=np.einsum('vmi,vm,v->vi',A,b,conf)
    bound=2*(np.linalg.eigvalsh(H).max()+2*lam*L.diagonal().max())
    bound=max(bound,1e-15)
    def grad(x):return 2*(np.einsum('vij,vj->vi',H,x)-g+lam*(L@x))
    def obj(x):return np.sum(np.einsum('vmi,vi->vm',A,x).__sub__(b)**2*conf[:,None])+lam*np.sum(x*(L@x))
    x=x0.copy();y=x.copy();t=1.;f=obj(x);steps=0
    for k in range(1200):
        z=simplex(y-grad(y)/bound);fz=obj(z)
        if fz>f+1e-14:
            y=x.copy();t=1.;z=simplex(y-grad(y)/bound);fz=obj(z)
        nt=(1+np.sqrt(1+4*t*t))/2
        y=z+((t-1)/nt)*(z-x);delta=np.max(abs(x-z));x=z;t=nt;f=fz;steps=k+1
        if delta<1e-10:break
    residual=np.max(abs(x-simplex(x-grad(x)/bound)))
    return x,steps,residual,f
def pred(P,w):return np.einsum('vpbi,vb->vpi',P,w)
def score(P,target,w,sl):
    e=np.sum((pred(P,w)[:,sl]-target[:,sl])**2,axis=-1)
    return e.mean(),e.max()
def metrics(P,target,q,truth,edges):
    w=q/65535;pr=pred(P,w);e=np.sum((pr-target)**2,axis=-1)
    et=np.array(sorted(edges),dtype=int)
    d0=np.linalg.norm(target[et[:,0],6:]-target[et[:,1],6:],axis=-1)
    d1=np.linalg.norm(pr[et[:,0],6:]-pr[et[:,1],6:],axis=-1)
    edge=np.abs(d1-d0)
    leak=np.sum(w*(truth==0),axis=1)
    return [np.sqrt(e[:,:4].mean())*1000,np.sqrt(e[:,4:6].mean())*1000,np.sqrt(e[:,6:].mean())*1000,np.sqrt(e[:,6:].max())*1000,np.sqrt(np.mean((w-truth)**2)),leak.mean(),leak.max(),np.sqrt(np.mean(edge*edge))*1000,edge.max()*1000],e
stats={};out=[];fails=0
for row,native in zip(D,N):
    f=row['family'];V=len(row['vertices']);p=np.array(native['vertices']);r=np.array(native['rot']);t=np.array(native['trans'])
    P=np.einsum('pbij,vj->vpbi',r,p)+t[None,:,:,:]
    truth=np.array(row['q'])/65535;target=pred(P,truth)+np.array(row['noise']).transpose(1,0,2)
    A=P[:,:4].transpose(0,1,3,2).reshape(V,12,4);b=target[:,:4].reshape(V,12)
    center=A.mean(2);A=A-center[:,:,None];b=b-center
    conf=np.array(row['confidence'])
    edges={tuple(sorted(x)) for x in native['edges']}
    check=set()
    for i,j,k in np.array(row['indices']).reshape(-1,3):check.update([tuple(sorted((i,j))),tuple(sorted((j,k))),tuple(sorted((k,i)))])
    if edges!=check:fails+=1
    labels=np.array(row['labels']);cut={e for e in edges if labels[e[0]]==labels[e[1]]}
    for a,c in row['links']:
        assert labels[a]==labels[c] and np.linalg.norm(p[a]-p[c])<1e-7
        cut.add(tuple(sorted((a,c))))
    L=lap(V,cut);uncut=lap(V,edges)
    if f==2:assert all(labels[a]==labels[b] for a,b in cut)
    x0=solve_ind(A,b)
    # Structural affine identifiability, exact duplicate or numerical rank deficiency. No automatic fit if weak.
    sv=np.linalg.svd(A[:,:,:3]-A[:,:,[3]],compute_uv=False)
    ambiguous=bool(np.any(sv[:,-1]<1e-9*np.maximum(1.,sv[:,0])))
    q0=quant(x0)
    # Strong post-diffusion baseline (positive graph mass, same confidence, validation-selected).
    bestpost=(score(P,target,q0/65535,slice(4,6))[0],q0,0.)
    for lam in [.05,.2,.8,3.2,12.8]:
        z=spsolve(sparse.diags(conf)+lam*L,conf[:,None]*x0);z=np.maximum(z,0);z/=z.sum(1,keepdims=True)
        q=quant(z);e=score(P,target,q/65535,slice(4,6))[0]
        if e<bestpost[0]:bestpost=(e,q,lam)
    scale=np.median(np.einsum('vmi,vmi,v->v',A,A,conf)/4)
    bestjoint=(score(P,target,q0/65535,slice(4,6))[0],q0,0.,0.,0)
    totalsteps=0;start=time.perf_counter();warm=x0
    for factor in [.005,.02,.08,.32,1.28]:
        lam=scale*factor
        z,steps,res,obj=coupled(A,b,conf,L,lam,warm);totalsteps+=steps;warm=z
        if res>1e-7:continue # numerical convergence refusal
        q=quant(z);e=score(P,target,q/65535,slice(4,6))[0]
        if e<bestjoint[0]:bestjoint=(e,q,factor,res,steps)
    elapsed=time.perf_counter()-start
    # Fixed same strength adverse controls, exact authored edge cuts vs uncut graph.
    factor=.32;z,steps,res,obj=coupled(A,b,conf,uncut,scale*factor,x0);q_uncut=quant(z)
    z,steps,res,obj=coupled(A,b,conf,L,scale*factor,x0);q_cut=quant(z)
    # Strict patch author guard vs BOTH strongest baselines on independent validation.
    qj=bestjoint[1];qp=bestpost[1]
    js=score(P,target,qj/65535,slice(4,6));ps=score(P,target,qp/65535,slice(4,6));rs=score(P,target,q0/65535,slice(4,6))
    accepted=(not ambiguous and js[0]<min(ps[0],rs[0])-1e-14 and js[1]<=min(ps[1],rs[1])+1e-14 and np.sqrt(js[0])<=.010 and np.sqrt(js[1])<=.025)
    # No claim baseline itself is automatically safe; unchanged independent for refused strict candidate.
    final=qj if accepted else q0
    mm=[];ee=[]
    for q in [q0,qp,qj,q_uncut,q_cut,final]:
        m,e=metrics(P,target,q,truth,edges);mm.append(m);ee.append(e)
    seam=[np.mean(np.sum(abs(q[np.array(row['links'])[:,0]]-q[np.array(row['links'])[:,1]]),1))/65535 if row['links'] else 0.0 for q in [q0,qp,qj,q_uncut,q_cut]]
    badhold=int(np.sum(np.any(ee[5][:,6:]>ee[0][:,6:]+1e-14,axis=1)))
    print('mesh',f,row['seed'],'V',V,'edges actual/cut',len(edges),len(cut),'ambiguous',ambiguous,'post/joint factor',bestpost[2],bestjoint[2],'joint residual',bestjoint[3],'accepted strict',accepted,'heldout per-vertex regressions vs independent',badhold,'seam L1',seam,'joint grid sec',elapsed,'steps',totalsteps)
    print('  metrics independent/post/joint/uncut fixed/cut fixed/final',np.array(mm).tolist())
    stats.setdefault(f,[]).append((mm,accepted,ambiguous,badhold,seam))
    out.append({'family':f,'seed':row['seed'],'q':[q.tolist() for q in [q0,qp,qj,q_uncut,q_cut,final]],'pred':[pred(P,q/65535).tolist() for q in [q0,qp,qj,q_uncut,q_cut,final]]})
for f,rows in stats.items():
    m=np.array([r[0] for r in rows])
    print('family',f,'mean metrics independent/post/joint/uncut/cut/final',np.round(m.mean(0),6).tolist(),'accepted',sum(r[1] for r in rows),'ambiguous',sum(r[2] for r in rows),'heldout per-vertex regressions',sum(r[3] for r in rows))
print('topology mismatches',fails)
Path('solutions.json').write_text(json.dumps({'rows':out},separators=(',',':')))
assert fails==0

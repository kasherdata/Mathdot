# Exact author-supplied duplicate equality, independent of the joint smoothing experiment.
from pathlib import Path
exec(Path('fit.py').read_text().split('stats={}')[0])
S=json.load(open('solutions.json'))['rows'];out=[]
for row,native,sol in zip(D,N,S):
    if row['family']!=6:continue
    p=np.array(native['vertices']);P=np.einsum('pbij,vj->vpbi',np.array(native['rot']),p)+np.array(native['trans'])[None,:,:,:]
    truth=np.array(row['q'])/65535;target=pred(P,truth)+np.array(row['noise']).transpose(1,0,2)
    V=len(p);pairs=np.array(row['links']);labels=np.array(row['labels']);conf=np.array(row['confidence'])
    # Strict author identity and same native rest point, not infer from position.
    def eligible(a,b,author,surface_labels,points,trajectory):
        return bool(author and surface_labels[a]==surface_labels[b] and np.array_equal(points[a],points[b]) and np.array_equal(trajectory[a],trajectory[b]))
    assert all(eligible(a,b,True,labels,p,P) for a,b in pairs)
    a,b=pairs[0]
    assert not eligible(a,b,False,labels,p,P) # identical material seam not enough; explicit identity required
    distinct=labels.copy();distinct[b]+=1;assert not eligible(a,b,True,distinct,p,P)
    displaced=p.copy();displaced[b,2]+=.002;assert not eligible(a,b,True,labels,displaced,P)
    mismatch=P.copy();mismatch[b,0,0,0]+=.001;assert not eligible(a,b,True,labels,p,mismatch)
    print('negative identity controls: absent author flag, distinct semantic label, near but nonidentical rest, distinct trajectory all refuse')
    q0=np.array(sol['q'][0]);post=np.array(sol['q'][1]);qavg=q0.copy();qpool=q0.copy()
    for a,b in pairs:
        w=(q0[a]*conf[a]+q0[b]*conf[b])/(65535*(conf[a]+conf[b]))
        q=quant(w[None])[0];qavg[a]=qavg[b]=q
        # Independent exact pooled target fit, same physical native point and transforms.
        A=P[a,:4].transpose(0,2,1).reshape(12,4);ba=target[a,:4].reshape(-1);bb=target[b,:4].reshape(-1)
        M=np.vstack([A*np.sqrt(conf[a]),A*np.sqrt(conf[b])]);B=np.r_[ba*np.sqrt(conf[a]),bb*np.sqrt(conf[b])]
        c=M.mean(1);w=solve_ind((M-c[:,None])[None],(B-c)[None])[0];q=quant(w[None])[0];qpool[a]=qpool[b]=q
    # Quotient graph for equality only; original mesh remains unchanged. Aggregate masses and edge multiplicity.
    parent=np.arange(V)
    for a,b in pairs:parent[b]=a
    _,group=np.unique(parent,return_inverse=True);G=int(group.max())+1
    C=np.bincount(group,weights=conf)
    mass=np.zeros((G,4));np.add.at(mass,group,conf[:,None]*(q0/65535))
    edges={tuple(sorted(x)) for x in native['edges']}
    mapped=[(group[a],group[b]) for a,b in edges if group[a]!=group[b] and labels[a]==labels[b]]
    mm=np.array(mapped);i=np.r_[mm[:,0],mm[:,1]];j=np.r_[mm[:,1],mm[:,0]]
    adj=sparse.coo_matrix((np.ones(len(i)),(i,j)),shape=(G,G)).tocsr()
    L=sparse.diags(np.asarray(adj.sum(1)).ravel())-adj
    # Strong merged post-diffusion, same validation grid as original post baseline.
    best=(float('inf'),None,None)
    for lam in [0,.05,.2,.8,3.2,12.8]:
        z=spsolve(sparse.diags(C)+lam*L,mass);z=np.maximum(z,0);z/=z.sum(1,keepdims=True);q=quant(z)[group]
        val=score(P,target,q/65535,slice(4,6))[0]
        if val<best[0]:best=(val,q,lam)
    qmerge=best[1]
    print('seam mesh',row['seed'],'actual duplicate pairs',len(pairs),'quotient vertices',G,'validation lambda',best[2])
    for name,q in [('independent',q0),('soft post',post),('exact averaged',qavg),('exact pooled',qpool),('exact merged post',qmerge)]:
        m,e=metrics(P,target,q,truth,edges);pr=pred(P,q/65535)
        gap=np.linalg.norm(pr[pairs[:,0],6:]-pr[pairs[:,1],6:],axis=-1)
        l1=np.sum(abs(q[pairs[:,0]]-q[pairs[:,1]]),axis=-1)/65535
        print(name,'global holdout RMS/peak/edge RMS mm',m[2],m[3],m[7],'seam weight L1 mean',l1.mean(),'seam posed gap RMS/max mm',np.sqrt(np.mean(gap*gap))*1000,gap.max()*1000)
        if name.startswith('exact'):
            assert np.max(gap)<1e-12 and np.max(l1)==0
    out.append({'seed':row['seed'],'q':[qavg.tolist(),qpool.tolist(),qmerge.tolist()]})
Path('seam_solutions.json').write_text(json.dumps(out,separators=(',',':')))

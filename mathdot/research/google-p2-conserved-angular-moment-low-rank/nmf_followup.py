"""Ordinary Euclidean NMF positivity follow-up, calculated display proxy only."""
import math,json
import numpy as np
def rand(seed):
    u=seed&0xffffffff
    while True:
        u=(1664525*u+1013904223)&0xffffffff
        yield u/2**32
r=rand(0x6f831ac2);J,M=48,96;mu=-1+2*(np.arange(M)+.5)/M
seeds=[0x104a39b7,0x7d95f102,0xd48fe27a,0x239b77cf]
def display(a):
    a=np.maximum(0.,a);return 255*(a/(1+a))**(1/2.2)
def nmf(A,rank,seed):
    s=rand(seed)
    W=np.array([.1+next(s) for _ in range(J*rank)]).reshape(J,rank)
    H=np.array([.1+next(s) for _ in range(rank*M)]).reshape(rank,M)
    prev=None;increases=0
    for i in range(512):
        H*= (W.T@A)/np.maximum((W.T@W)@H,1e-300)
        W*= (A@H.T)/np.maximum(W@(H@H.T),1e-300)
        n=np.linalg.norm(H,axis=1);H/=n[:,None];W*=n[None,:]
        if i%32==31:
            loss=float(np.sum((A-W@H)**2))
            if prev is not None and loss>prev+1e-12:increases+=1
            prev=loss
    B=W@H
    return B,float(np.sum((A-B)**2)),increases
res=[]
for g in range(3):
    groups={2:[],3:[]}
    for k in range(8):
        c1=-.65+.3*next(r);c2=.35+.3*next(r);phi=2*math.pi*next(r)
        phase=2*math.pi*next(r);speed=.5+.5*next(r);w1=.24+.15*next(r);w2=.17+.2*next(r)
        ls=[]
        for j in range(J):
            t=(j+.5)/J; amp1=.3+1.4*(.5+.5*math.sin(2*math.pi*t+phi));amp2=.2+1.1*(.5+.5*math.cos(4*math.pi*t+phase));center=-.85+1.7*(.5+.5*math.sin(2*math.pi*speed*t+phi))
            narrow=.025+.03*next(r);a0=.08+.1*next(r);br=.6+1.5*next(r);I=np.full(M,a0)
            if g!=1:I+=amp1*np.exp(-.5*((mu-c1)/w1)**2)+amp2*np.exp(-.5*((mu-c2)/w2)**2)
            if g!=0:I+=br*np.exp(-.5*((mu-center)/narrow)**2)
            ls.append(I)
        A=np.stack(ls);u,s,v=np.linalg.svd(A,full_matrices=False)
        for rank in (2,3):
            B=(u[:,:rank]*s[:rank])@v[:rank];tries=[nmf(A,rank,(seed^((g*8+k+1)*0x9e3779b1)&0xffffffff^rank)&0xffffffff) for seed in seeds]
            best=min(tries,key=lambda x:x[1]);target=display(A)
            de=np.mean((display(B)-target)**2);ne=np.mean((display(best[0])-target)**2)
            groups[rank].append(dict(direct_display_mse=float(de),nmf_display_mse=float(ne),nmf_all_start_display_mse=[float(np.mean((display(x[0])-target)**2)) for x in tries],direct_neg=int((B<0).sum()),nmf_neg=int((best[0]<0).sum()),direct_linear_loss=float(np.sum((A-B)**2)),nmf_linear_loss=best[1],increases=sum(x[2] for x in tries)))
    for rank,x in groups.items():
        res.append(dict(group=g,rank=rank,direct_display_rms=float(np.sqrt(np.mean([a["direct_display_mse"] for a in x]))),nmf_display_rms=float(np.sqrt(np.mean([a["nmf_display_mse"] for a in x]))),wins=sum(a["nmf_display_mse"]<a["direct_display_mse"] for a in x),all_starts_win=sum(v<a["direct_display_mse"] for a in x for v in a["nmf_all_start_display_mse"]),direct_neg=sum(a["direct_neg"] for a in x),nmf_neg=sum(a["nmf_neg"] for a in x),checked_loss_increases=sum(a["increases"] for a in x),worst_relative_display_rms_change=max(np.sqrt(a["nmf_display_mse"])/max(np.sqrt(a["direct_display_mse"]),1e-20)-1 for a in x),raw_svd_loss_contradictions=sum(a["nmf_linear_loss"]<a["direct_linear_loss"]-1e-10 for a in x)))
print(json.dumps(dict(scope="24 synthetic matrices, 2 ranks, 4 starts, 512 Euclidean multiplicative updates; not global NMF optimum or hardware",groups=res),indent=2))

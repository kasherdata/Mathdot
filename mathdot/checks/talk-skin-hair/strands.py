import numpy as np,sys
from scipy.spatial import cKDTree
rng=np.random.default_rng(7); z=np.load('/tmp/w/field.npz'); P,N,D,C,K=[z[k] for k in 'PNDCK']
n=int(sys.argv[1]) if len(sys.argv)>1 else 70000; kt=cKDTree(P)
lum=C.mean(1); good=(K==0)&(lum>.2)&(lum<.55); g0=cKDTree(P[good]); bad=(K==2)|(lum<.2)|(lum>.55); C=C.copy(); C[bad]=C[good][g0.query(P[bad]+np.array([0,.02,0]),40)[1]].mean(1); step=.006; fw,bw=18,18
w=np.where(K==2,1.3,np.where(K==1,.9,1.)); i=rng.choice(len(P),n,p=w/w.sum())
def go(p,s,m):
    out=[]; alive=np.ones(n); d0=D[i]*s; p=p.copy()
    for _ in range(m):
        dd,j=kt.query(p,6,workers=4); d=(D[j]).mean(1)*s; g=N[j[:,0]]; d-=(d*g).sum(1)[:,None]*g; d=.45*d+.55*d0; d/=np.linalg.norm(d,axis=1)[:,None]+1e-9
        q=p+d*step; dd,j=kt.query(q,4,workers=4); c=P[j].mean(1); g=N[j[:,0]]; h=((q-c)*g).sum(1); q=q-h[:,None]*g
        alive=alive*(dd[:,0]<.007)*((d*d0).sum(1)>.2); q=np.where(alive[:,None]>0,q,p); d0=np.where(alive[:,None]>0,d,d0); p=q; out.append(q)
    return np.stack(out,1)
f=go(P[i],1,fw); b=go(P[i],-1,bw)[:,::-1]; S=np.concatenate([b,P[i][:,None],f],1); m=S.shape[1]
dd,j=kt.query(S.reshape(-1,3),1,workers=4); G=N[j].reshape(n,m,3)
def noise(x,f,seed): # smooth vector noise
    r=np.random.default_rng(seed); o=np.zeros_like(x)
    for _ in range(6): k=r.normal(size=(3,3))*f; ph=r.uniform(0,6.28,3); o+=np.sin(x@k.T+ph)@np.linalg.qr(r.normal(size=(3,3)))[0]
    return o/6**.5
t=np.linspace(0,1,m)[None,:,None]; skin=K[i]==2
depth=-rng.random(n)**.8*.009; depth[skin]=-rng.random(skin.sum())*.004; lock=noise(P[i],140,1)[:,:1]*.0022
S=S+G*(depth[:,None,None]+lock[:,None]*np.where(skin,0,1)[:,None,None])+noise(S,55,2)*.0012+noise(S+rng.normal(size=(n,1,3))*.02,90,3)*.0007
fly=rng.random(n)<.02; a=np.where(fly,rng.random(n)*.018,0)*~skin; S+=(G+.6*rng.normal(size=(n,1,3)))*(a[:,None,None]*(t**2))
if skin.any(): S[skin]+=G[skin]*np.linspace(0,1,m)[None,:,None]*.002
ln=np.linalg.norm(np.diff(S,axis=1),axis=2).sum(1); ok=ln>.03; S=S[ok]; col=C[i][ok]; col=np.clip(col*(1+rng.normal(size=(len(col),1))*.12),.01,1)
# even spacing, 24 points
M=24; seg=np.linalg.norm(np.diff(S,axis=1),axis=2); cum=np.concatenate([np.zeros((len(S),1)),seg.cumsum(1)],1); O=np.empty((len(S),M,3),'f')
u=np.linspace(0,1,M)[None]*cum[:,-1:]; 
for r in range(M):
    k=np.clip((cum<=u[:,r:r+1]).sum(1)-1,0,m-2); a=np.arange(len(S)); den=np.maximum(cum[a,k+1]-cum[a,k],1e-9); q=((u[:,r]-cum[a,k])/den)[:,None]; O[:,r]=S[a,k]*(1-q)+S[a,k+1]*q
np.savez('/tmp/w/strands.npz',S=O,C=col.astype('f'),skin=skin[ok]); print(O.shape,ln.mean())

import numpy as np,sys
from scipy.spatial import cKDTree
n=int(sys.argv[1]); step=int(sys.argv[2]); z=np.load('/tmp/w/strands.npz'); S,C=z['S'],z['C']; f=np.load('/tmp/w/field.npz')
i=np.random.default_rng(3).permutation(len(S))[:n]; n=len(i); full=S[i]; C=C[i]; idx=np.unique(np.r_[np.arange(0,24,step),23]); S=full[:,idx]; m=len(idx)
T=np.gradient(S,axis=1); T/=np.linalg.norm(T,axis=2)[...,None]+1e-9; j=cKDTree(f['P']).query(S.reshape(-1,3),workers=4)[1]; N=f['N'][j].reshape(S.shape); N-=(N*T).sum(2)[...,None]*T; N/=np.linalg.norm(N,axis=2)[...,None]+1e-9
yu=lambda a:np.stack([a[...,0],a[...,2],-a[...,1]],-1)
t=np.linspace(0,1,m); w=np.clip(np.minimum(t/.08+.3,(1-t)/.3+.25),0,1)
V=np.repeat(yu(S),2,1).astype('<f4'); NN=np.repeat(yu(N),2,1).astype('<f4'); TT=np.concatenate([np.repeat(yu(T),2,1),np.tile(np.repeat(w,2)*np.tile([-1,1],m),(n,1))[...,None]],-1).astype('<f4'); r=np.random.default_rng(5).random(n)
CC=np.concatenate([np.repeat(C[:,None],2*m,1),np.repeat(r[:,None],2*m,1)[...,None]],-1).astype('<f4')
q=np.arange(m-1)*2; I=np.stack([q,q+1,q+2,q+1,q+3,q+2],1).ravel()[None]+(np.arange(n)*2*m)[:,None]; I=I.astype('<i4')
for nme,a in dict(v=V,n=NN,t=TT,c=CC,i=I).items(): a.tofile('/tmp/w/rib_%s.bin'%nme)
print(V.reshape(-1,3).shape,I.size//3)

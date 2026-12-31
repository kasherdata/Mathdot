import numpy as np
r=np.random.default_rng(1);n=9;N=n*n;idx=lambda y,x:y*n+x
nb=[[idx(y+a,x+b) for a,b in((0,1),(1,0),(0,-1),(-1,0)) if 0<=y+a<n and 0<=x+b<n and not(x+b==4 and y+a>2)] for y in range(n) for x in range(n)]
s=.94;Q=np.zeros((N,N))
for i in range(N):
    for j in nb[i]:Q[i,j]=s/4
G=np.linalg.inv(np.eye(N)-Q);a,b=idx(6,2),idx(5,3);pred=G[a]*G[:,b]/G[a,b]
# walks from a, dying with leftover probability, that end (die) at b; count visits
vis=np.zeros(N);ok=0;M=400000;p=np.full(M,a);al=np.ones(M,bool);hist=[]
die=1-Q.sum(1);NB=np.full((N,4),-1)
for i in range(N):NB[i,:len(nb[i])]=nb[i]
H=[p.copy()];end=np.full(M,-1)
while al.any() and len(H)<400:
    k=r.integers(0,4,M);u=r.random(M);q=NB[p,k];d=al&((u>s)|(q<0));end[d]=p[d];al=al&~d;p=np.where(al,q,p);H.append(np.where(al,p,-1))
# last visit reweighted so that every ending counts alike
w=(end==b);H=np.array(H)[:,w];v=np.bincount(H[H>=0],minlength=N)/w.sum()
print('walks kept',w.sum(),'max diff',abs(v-pred).max(),'largest',pred.max(),'corr',np.corrcoef(v,pred)[0,1])

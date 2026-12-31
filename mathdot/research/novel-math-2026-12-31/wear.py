import numpy as np, time, scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.sparse.csgraph import dijkstra
from scipy.ndimage import gaussian_filter as gf, distance_transform_edt as edt, zoom
from PIL import Image, ImageDraw
n=384; L=48.0; h=L/n   # 48 m village, 12.5 cm cells
rng=np.random.default_rng(3)
yy,xx=(np.mgrid[0:n,0:n]+.5)*h
B=[(6,5,14,11,4),(20,3,28,9,5),(34,6,42,13,4),(4,18,10,28,4),(37,20,44,30,5),(6,36,15,43,4),(22,38,30,44,4.5),(35,37,43,43,4)]
bld=np.zeros((n,n));
for a,b,c,d,z in B: bld[(xx>a)&(xx<c)&(yy>b)&(yy<d)]=z
well=(xx-23)**2+(yy-22)**2<1.3**2; bld[well]=1.0
for (a,b,c,d) in [(14,14,20,14.4),(28,30,28.4,35),(13,31,18,31.4)]: bld[(xx>a)&(xx<c)&(yy>b)&(yy<d)]=.9 # fences
free=bld==0
P=[(10,11.5,2),(24,9.5,3),(38,13.5,2),(10.5,23,2),(36.5,25,2),(10.5,35.5,2),(26,37.5,3),(39,36.5,1),(23,20.2,5),(23,23.8,3),(.4,16,4),(47.5,16.5,4),(20,47.5,2)] # doors, well, roads; importance
ids=-np.ones((n,n),int); ids[free]=np.arange(free.sum()); m=free.sum()
src=[]
for x,y,w in P:
    d=(xx-x)**2+(yy-y)**2; d[~free]=1e9; src.append(ids.flat[np.argmin(d)])
W=np.array([p[2] for p in P],float); O=np.outer(W,W); np.fill_diagonal(O,0); O/=O.sum()
wall=edt(free)*h
def solve(c,eps):
    # (c^2 - eps^2 Lap) G = delta : one factorization for all places
    I,J,V=[],[],[]; diag=np.zeros(m)
    for dy,dx,w in [(0,1,4/6),(1,0,4/6),(1,1,1/6),(1,-1,1/6)]:
        a=ids[max(0,-dy):n-max(0,dy),max(0,-dx):n-max(0,dx)]; b=ids[max(0,dy):,max(0,dx):n+min(0,dx)]
        k=(a>=0)&(b>=0); a,b=a[k],b[k]; g=eps*eps*w/h/h; I+=[a,b];J+=[b,a];V+=[np.full(a.size,-g)]*2
        np.add.at(diag,a,g);np.add.at(diag,b,g)
    A=sp.csc_matrix((np.concatenate(V+[diag+c[free]**2]),(np.concatenate(I+[np.arange(m)]),np.concatenate(J+[np.arange(m)]))),shape=(m,m))
    lu=sl.splu(A,permc_spec='MMD_AT_PLUS_A',options=dict(SymmetricMode=True)); R=np.zeros((m,len(src))); R[src,range(len(src))]=1
    return lu.solve(R)
def traffic(c,eps):
    G=solve(c,eps); g=G[src,:]; K=O/g            # K_ij
    r=((G@K)*G).sum(1)*c[free]**2                # sum_ij O_ij G_i G_j / G_ij  (all pairs at once)
    o=np.zeros((n,n)); o[free]=r; return o
eps=.22
t=time.time(); c0=1+1.5*np.exp(-wall/.35); wear=np.zeros((n,n)); maps=[]
for it in range(5):
    T=traffic(c0*(1-.45*wear),eps); s=T/np.quantile(T[free],.97); wear=.4*wear+.6*(1-np.exp(-1.2*s)); maps.append(wear.copy())
t1=time.time()-t; print('soft paths, 5 rounds, %d places %d pairs: %.1f s'%(len(P),len(P)*(len(P)-1)//2,t1))
# baseline: shortest paths, walked and blurred
t=time.time();I,J,V=[],[],[]
for dy,dx in [(0,1),(1,0),(1,1),(1,-1)]:
    a=ids[0:n-dy,max(0,-dx):n-max(0,dx)];b=ids[dy:,max(0,dx):n+min(0,dx)];ca=c0[0:n-dy,max(0,-dx):n-max(0,dx)];k=(a>=0)&(b>=0);I.append(a[k]);J.append(b[k]);V.append(np.hypot(dx,dy)*h*ca[k])
A=sp.csr_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),shape=(m,m)); D,Pr=dijkstra(A,directed=False,indices=src,return_predecessors=True)
cnt=np.zeros(m)
for i in range(len(src)):
    for j in range(len(src)):
        if i<j:
            q=src[j]
            while q!=src[i] and q>=0: cnt[q]+=O[i,j]; q=Pr[i,q]
sh=np.zeros((n,n)); sh[free]=cnt; print('shortest paths: %.1f s'%(time.time()-t))
shb=gf(sh,3)*free; shb=1-np.exp(-1.2*shb/np.quantile(shb[free],.97))
# check: probability is conserved: every circle around a place is crossed; compare with a direct random-walk count
np.savez('wear.npz',wear=wear,sh=shb,bld=bld,first=maps[0])
Image.fromarray(np.uint8(255*np.hstack([maps[0],wear,shb]))).save('maps.png')

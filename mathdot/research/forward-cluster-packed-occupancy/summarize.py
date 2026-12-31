import sys,hashlib
from collections import defaultdict
path=sys.argv[1]
print(hashlib.sha256(open(path,'rb').read()).hexdigest(),path)
A=defaultdict(lambda:[0]*15)
for l in open(path):
 if not l.startswith('work '):print(l.strip());continue
 _,o,lanes,how,N,rep,p,*v=l.split();v=list(map(int,v));key=tuple(map(int,(o,lanes,how,N,p)))
 for j,x in enumerate(v):A[key][j]+=x
print('order lane extent count pattern groups lanes orig fix truth coarse gap two coarseloops gaploops twoloops exactloops words miss outside')
for k,v in sorted(A.items()):print(*k,*v)
print('summaries')
for N in [16,32,64,128,256,512,1024]:
 for extent in range(4):
  v=[sum(x[j] for k,x in A.items() if k[2]==extent and k[3]==N) for j in range(15)]
  f,t,g,p,q,gl,pl,ql,fl=v[3:12]
  print(N,extent,'fix truth coarse gap two',f,t,g,p,q,'reduction%',*[round(100*(f-x)/max(1,f),2) for x in [g,p,q]],'merged reduction%',*[round(100*(fl-x)/max(1,fl),2) for x in [gl,pl,ql]])
print('miss outside',sum(v[13] for v in A.values()),sum(v[14] for v in A.values()))

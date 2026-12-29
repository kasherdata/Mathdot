import sys, hashlib
from collections import defaultdict
path=sys.argv[1]
print(hashlib.sha256(open(path,'rb').read()).hexdigest(),path)
A=defaultdict(lambda:[0]*10)
for l in open(path):
 if not l.startswith('work '):print(l.strip());continue
 _,o,lanes,how,N,rep,p,*v=l.split();v=list(map(int,v));key=tuple(map(int,(o,lanes,how,N,p)))
 for j,x in enumerate(v):A[key][j]+=x
print('order lane extent count pattern groups lanes orig fix truth oldloops newloops words miss outside')
for k,v in sorted(A.items()):print(*k,*v)
print('summaries (order=distance)')
for N in [16,32,64,128,256,512,1024]:
 for p in range(4):
  v=[sum(x[j] for k,x in A.items() if k[0]==1 and k[3]==N and k[4]==p) for j in range(10)]
  o,f,t,ol,nl=v[2:7];print(N,p,o,f,t,ol,nl,'saved',round(100*(o-f)/max(o,1),2),round(100*(ol-nl)/max(ol,1),2))
print('miss and outside',sum(v[8] for v in A.values()),sum(v[9] for v in A.values()))

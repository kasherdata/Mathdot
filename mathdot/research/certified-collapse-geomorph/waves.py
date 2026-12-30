import numpy as np,struct,json
from guard import read,guard,clean
def readops(p):
 a=np.fromfile(p,dtype='<u4');j=0;n=int(a[j]);j+=1;out=[]
 for z in range(n):
  m=int(a[j]);j+=1;g=[]
  for i in range(m):
   b=int(a[j]);j+=1;g.append(a[j:j+2*b].reshape(-1,2).astype(int));j+=2*b
  out.append(g)
 assert j==len(a)
 return out
def schedule(F,op,n):
 vid=np.full(n,-1,int)
 for i,g in enumerate(op):
  assert np.all(vid[g[:,0]]==-1);vid[g[:,0]]=i
 # native order of operations touching the same source triangle becomes precedence.
 preds=[set()for _ in op]
 for t in F:
  a=sorted(set(vid[t]) - {-1})
  for s,r in zip(a,a[1:]):preds[r].add(s)
 wave=np.zeros(len(op),int)
 for i,p in enumerate(preds):
  if p:wave[i]=max(wave[j]+1 for j in p)
 out=[]
 for w in range(wave.max()+1):
  m=np.arange(n)
  for g in [op[i]for i in np.where(wave==w)[0]]:m[g[:,0]]=g[:,1]
  # Every actual source face has at most one distinct native operation in this wave.
  for t in F:assert sum(1 for a in set(vid[t])if a>=0 and wave[a]==w)<=1
  out.append(m)
 return out
def run(k,t):
 P,A,F,C,T,maps,e=read(k,t);ops=readops(f'{k}.{t}.opmap.ops');assert len(ops)==len(maps)
 cur=F.copy();total=np.arange(len(P));allwaves=[];length=[];stats=[];passes=[];bytes0=0;min_dot=1.;norm_bad=0
 for p,(m,groups)in enumerate(zip(maps,ops)):
  direct=np.arange(len(P))
  for g in groups:direct[g[:,0]]=g[:,1]
  assert np.array_equal(m,direct)
  w=schedule(cur,groups,len(P));passes.append(len(w));start=cur.copy()
  for j,M in enumerate(w):
   used=np.unique(cur);d=np.sum(A[used,:3]*A[M[used],:3],axis=1);min_dot=min(min_dot,float(d.min()));norm_bad+=int(np.count_nonzero(d<-.9))
   r=guard(P,A,cur,P[M],C,C[M]);r.update(pass_index=p,wave=j);cur=clean(P,M[cur]);r['result_faces']=len(cur);stats.append(r);allwaves.append(M);total=M[total]
   length.append(float(np.linalg.norm(P[M[used]]-P[used],axis=1).max()));bytes0+=4*int(np.count_nonzero(M[used]!=used))+4
  assert np.array_equal(cur,clean(P,m[start]))
 assert np.array_equal(cur,T)
 assert np.array_equal(clean(P,total[F]),T)
 np.savez(f'{k}.{t}.waves.npz',maps=np.array(allwaves),length=length,globalmap=total)
 print(json.dumps(dict(kind=k,tier=t,waves=len(allwaves),per_pass=passes,operations=sum(map(len,ops)),sparse_bytes=bytes0,min_normal_dot=min_dot,normal_bad=norm_bad,total_path_bound=sum(length),max_wave=max(length),stats=stats)),flush=True)
if __name__=='__main__':
 for k in ['carved','torus','lobes','seam']:
  for t in ['h2','h3']:run(k,t)


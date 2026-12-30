import numpy as np,json
from guard import read,clean,intpos,sub,cross,dot
S=[.001,.1,.25,.5,.75,.9,.99,.999,.9999,.999999,float(np.nextafter(np.float32(1),np.float32(0))),1.]
def run(k,t):
 P,A,F,C,T,maps,e=read(k,t);w=np.load(f'{k}.{t}.waves.npz')['maps'];cur=F.copy();rows=[]
 for z,m in enumerate(w):
  Q=P[m];used=np.unique(cur);moved=m!=np.arange(len(P));tri=cur[moved[cur].any(1)]
  gone=(Q[tri[:,0]]==Q[tri[:,1]]).all(1)|(Q[tri[:,0]]==Q[tri[:,2]]).all(1)|(Q[tri[:,1]]==Q[tri[:,2]]).all(1)
  X=P[tri].astype(float);g=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]);g0=(g*g).sum(1)
  assert np.all(g0>0)
  for a0 in S:
   a=np.float32(a0);one=np.float32(1)-a
   variants={'separate':P+(Q-P)*a,'bidirectional':P+(Q-P)*a if a<=.5 else Q+(P-Q)*one,'rounded_exact_mix':((1-float(a))*P.astype(float)+float(a)*Q.astype(float)).astype(np.float32)}
   for label,R in variants.items():
    Y=R[tri].astype(float);h=np.cross(Y[:,1]-Y[:,0],Y[:,2]-Y[:,0]);v=np.sum(g*h,axis=1);relative=v/g0
    # Exact sign for all zero/negative and near-cancellation candidates, F64 ordinary sample screen otherwise.
    suspect=np.where(relative<1e-6)[0];bad=0;removed=0;survive=0;nonzero_negative=0;maxremain=0.
    if len(suspect):
     Z=intpos(np.concatenate([P,R],0));n=len(P);p=Z[:n];r=Z[n:]
     for j in suspect:
      i0,i1,i2=map(int,tri[j]);G=cross(sub(p[i1],p[i0]),sub(p[i2],p[i0]));H=cross(sub(r[i1],r[i0]),sub(r[i2],r[i0]))
      if dot(G,H)<=0:
       bad+=1;removed+=bool(gone[j]);survive+=not gone[j];nonzero_negative+=dot(G,H)<0
       maxremain=max(maxremain,float(np.linalg.norm(Q[tri[j]]-R[tri[j]],axis=1).max()))
    end_mismatch=int(np.count_nonzero((R[used]!=Q[used]).any(1)))if a==1 else 0
    rows.append(dict(wave=z,t=float(a),method=label,affected=len(tri),suspect=len(suspect),nonpositive=bad,intended_removed=removed,surviving_nonpositive=survive,negative=nonzero_negative,max_remaining_m=maxremain,end_mismatch=end_mismatch))
  cur=clean(P,m[cur])
 assert np.array_equal(cur,T)
 print(json.dumps(dict(kind=k,tier=t,rows=rows)),flush=True)
if __name__=='__main__':
 for k in ['carved','torus','lobes','seam']:
  for t in ['h2','h3']:run(k,t)


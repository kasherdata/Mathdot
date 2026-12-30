import numpy as np,json,struct,math
from collections import defaultdict,Counter
from scipy.spatial import cKDTree
def intpos(P):
 # Exact represented binary float coordinates, one common power-of-two denominator.
 arr=[float(x).as_integer_ratio()for x in P.ravel()];D=max(y for x,y in arr);assert all(D%y==0 for x,y in arr)
 X=[x*(D//y)for x,y in arr];return list(zip(X[::3],X[1::3],X[2::3]))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def guard(P,A,F,Q,chart=None,C=None):
 # Q is endpoint positions, same vertex index space as P. Exact dyadic arithmetic across BOTH arrays.
 X=intpos(np.concatenate([P,Q],0));n=len(P);S=X[:n];T=X[n:];fail=0;endpoint_flip=0;interior_flip=0;early_removed=0;collapsed=0;nonzero=0;near=0;unchanged=0;examples=[]
 for ids in F:
  a,b,c=map(int,ids);p0,p1,p2=[S[i]for i in [a,b,c]];q0,q1,q2=[T[i]for i in [a,b,c]]
  if p0==q0 and p1==q1 and p2==q2:unchanged+=1;continue
  u=sub(p1,p0);v=sub(p2,p0);U=sub(q1,q0);V=sub(q2,q0);g=cross(u,v);g0=dot(g,g)
  if g0==0:fail+=1;examples.append(('source_degenerate',a,b,c));continue
  g1=dot(g,add(cross(u,V),cross(U,v)));g2=dot(g,cross(U,V))
  gone=q0==q1 or q0==q2 or q1==q2
  if gone:
   collapsed+=1
   assert g2==0
   ok=g1>=0
   if not ok:early_removed+=1
  else:
   nonzero+=1
   # Exact positivity of g0 + g1*r + g2*r^2 for r=t/(1-t)>=0, g0>0.
   ok=g2>0 and (g1>=0 or g1*g1<4*g0*g2)
   if g2<=0:endpoint_flip+=1
   elif not ok:interior_flip+=1
   if ok:
    # Flag tiny projected orientation minima (exact threshold via transformed quadratic).
    # g(t)-g0/100 has Bernstein scaled coefficients 99*g0,100*g1-2*g0,100*g2-g0.
    a0=99*g0;a1=100*g1-2*g0;a2=100*g2-g0
    if a2<=0 or (a1<0 and a1*a1>=4*a0*a2):near+=1
  if not ok:
   fail+=1
   if len(examples)<6:examples.append(('collapse'if gone else'persist',a,b,c))
 used=np.unique(F);groups=defaultdict(list)
 for i in used:groups[tuple(S[i])].append(int(i))
 seam_bad=0
 for v in groups.values():
  seam_bad+=any(T[i]!=T[v[0]]for i in v)
 # chart preservation only on actual authored chart labels.
 chart_bad=0 if C is None or chart is None else int(np.count_nonzero(chart[used]!=C[used]))
 return dict(faces=len(F),unchanged=unchanged,collapsing=collapsed,persisting=nonzero,orientation_refuse=fail,endpoint_nonpositive=endpoint_flip,interior_nonpositive=interior_flip,early_collapsing_nonpositive=early_removed,near_projected_area_1pct=near,seam_groups=sum(len(v)>1 for v in groups.values()),seam_bad=int(seam_bad),chart_bad=chart_bad,examples=examples)
def read(k,t):
 d=np.load(k+'.npz');P=d['P'];A=d['A'];F=d['F'].astype(int);C=d['chart']
 b=open(f'{k}.{t}.obs','rb').read();m,e=struct.unpack('<If',b[:8]);T=np.frombuffer(b[8:],dtype='<u4').reshape(-1,3).astype(int);assert T.size==m
 b=open(f'{k}.{t}.map','rb').read();a,n=struct.unpack('<II',b[:8]);maps=np.frombuffer(b[8:],dtype='<u4').reshape(a,n).astype(int);assert n==len(P)
 assert open(f'{k}.{t}.base','rb').read()==open(f'{k}.{t}.obs','rb').read()
 return P,A,F,C,T,maps,e
def clean(P,F):
 Q=P[F];same=(Q[:,0]==Q[:,1]).all(1)|(Q[:,0]==Q[:,2]).all(1)|(Q[:,1]==Q[:,2]).all(1)
 return F[~same]
def canon(F):
 k=np.argmin(F,axis=1);x=F[np.arange(len(F))[:,None],(k[:,None]+np.arange(3))%3];return x[np.lexsort((x[:,2],x[:,1],x[:,0]))]
def nearest(P,A,F,C,T,point=False):
 Q=P.astype(float);V=np.unique(T);J=np.empty(len(P),int);Pout=np.empty_like(Q);Aout=np.empty_like(A,dtype=float);Cout=np.empty_like(C);ids=np.empty(len(P),int)
 for chart in np.unique(C):
  ii=np.where(C==chart)[0];v=V[C[V]==chart]
  if not len(v):v=V
  tree=cKDTree(Q[v]);j=v[tree.query(Q[ii])[1]]
  if not point:
   Pout[ii]=Q[j];Aout[ii]=A[j];Cout[ii]=C[j];ids[ii]=j;continue
  # Strong approximate closest-point baseline: 48 nearest face centroids + incident faces at nearest 4 target vertices.
  t=T[np.all(C[T]==chart,axis=1)]
  if not len(t):t=T
  S=Q[t];tree=cKDTree(S.mean(1));inc=defaultdict(list)
  for r,tri in enumerate(t):
   for x in tri:inc[int(x)].append(r)
  vr=cKDTree(Q[v]);J=vr.query(Q[ii],k=min(4,len(v)))[1];J=J.reshape(len(ii),-1);K=tree.query(Q[ii],k=min(48,len(t)))[1];K=K.reshape(len(ii),-1)
  for row,i in enumerate(ii):
   js=sorted(set(map(int,K[row]))|set(y for j0 in J[row]for y in inc[int(v[j0])]))
   t0=t[js];X=Q[t0];p=Q[i];a=X[:,0];b=X[:,1];c=X[:,2];u=b-a;v0=c-a;w=p-a
   d00=(u*u).sum(1);d01=(u*v0).sum(1);d11=(v0*v0).sum(1);d20=(w*u).sum(1);d21=(w*v0).sum(1);den=d00*d11-d01*d01;safe=np.where(den>1e-30,den,1)
   s=(d11*d20-d01*d21)/safe;r=(d00*d21-d01*d20)/safe;B=np.stack([1-s-r,s,r],1);valid=(den>1e-30)&(B.min(1)>=0)
   vals=[B];ds=[np.where(valid,((np.einsum('ti,tij->tj',B,X)-p)**2).sum(1),np.inf)]
   for a0,b0 in [(0,1),(1,2),(2,0)]:
    dx=X[:,b0]-X[:,a0];z=np.clip(((p-X[:,a0])*dx).sum(1)/np.maximum((dx*dx).sum(1),1e-30),0,1);W=np.zeros_like(B);W[:,a0]=1-z;W[:,b0]=z;vals.append(W);ds.append(((np.einsum('ti,tij->tj',W,X)-p)**2).sum(1))
   k1,k2=np.unravel_index(np.argmin(ds),np.asarray(ds).shape);w=vals[k1][k2];idx=t0[k2];Pout[i]=w@Q[idx];Aout[i]=w@A[idx];Cout[i]=C[idx[np.argmax(w)]];ids[i]=idx[np.argmax(w)]
 return Pout.astype(np.float32),Aout.astype(np.float32),Cout,ids
def run(k,t):
 P,A,F,C,T,maps,e=read(k,t);cur=F.copy();total=np.arange(len(P));rows=[];length=[];sparse=0
 for q,m in enumerate(maps):
  assert np.all(m[m]==m)
  Q=P[m];r=guard(P,A,cur,Q,C,C[m]);r['stage']=q
  used=np.unique(cur);sparse+=int(np.count_nonzero(m[used]!=used));length.append(float(np.linalg.norm(Q[used]-P[used],axis=1).max()))
  cur=clean(P,m[cur]);r['result_faces']=len(cur);rows.append(r);total=m[total]
 assert np.array_equal(cur,T)
 assert np.array_equal(clean(P,total[F]),T)
 g=guard(P,A,F,P[total],C,C[total]);g['endpoint_exact']=True
 # independent nearest correspondence endpoints, topology and triangle coverage mismatch.
 near=[]
 for point in [False,True]:
  pp,aa,cc,ids=nearest(P,A,F,C,T,point);r=guard(P,A,F,pp,C,cc)
  Y=clean(pp,F);r['target_exact_indices']=bool(not point and np.array_equal(canon(clean(P,ids[F])),canon(T)))
  r['remaining_faces']=len(Y);r['max_displacement']=float(np.linalg.norm(pp-P,axis=1).max());r['method']='nearest_point'if point else'nearest_vertex'
  near.append(r);np.savez(f'{k}.{t}.{r["method"]}.npz',P=pp,A=aa,C=cc,ids=ids)
 np.savez(f'{k}.{t}.trajectory.npz',globalmap=total,length=length)
 used=np.unique(F);v=np.unique(T);ixbytes=2 if len(P)<65536 else 4
 o=dict(kind=k,tier=t,fine=len(F),coarse=len(T),vertices=len(P),coarse_vertices=len(v),native_error=e,passes=len(maps),global_guard=g,staged=rows,nearest=near,global_map_bytes=len(P)*ixbytes,changed_sparse_pairs=int(np.count_nonzero(total!=np.arange(len(P))))*ixbytes*2,stage_sparse_bytes=sparse*ixbytes*2+(len(maps)+1)*4,stage_displacement=length,global_displacement=float(np.linalg.norm(P[total]-P,axis=1).max()))
 print(json.dumps(o),flush=True)
if __name__=='__main__':
 import sys
 for k in ['carved','torus','lobes','seam']:
  for t in ['h2','h3','2','3']:run(k,t)

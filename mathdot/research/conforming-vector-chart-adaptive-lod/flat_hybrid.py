import numpy as np,sys,json,os
from adaptive import *
from overlay_guard import exact,measure
def local_source(kind):
 u,v,B,D,P,F,ob=source('ornate_chip'if kind=='localized_chip'else'ornate')
 islands=[(.32,.37,.20,.14),(.70,.64,.17,.15)]if kind=='localized' else [(.27,.31,.13,.19),(.62,.48,.14,.15),(.72,.78,.13,.10)]
 mask=np.zeros_like(u)
 for x,y,a,b in islands:
  rr=((u-x)/a)**2+((v-y)/b)**2;mask=np.maximum(mask,np.maximum(1-rr,0)**3)
 P=B+D*mask[...,None]
 return B.reshape(-1,3),P.reshape(-1,3),F,ob
def flat_hybrid(B,P,F):
 nn,_=norm(P,F);z=np.c_[np.zeros((len(nn),2)),np.ones(len(nn))]
 active=np.any(P!=B,axis=1)|np.any(nn!=z,axis=1)
 A=active.reshape(M,M);leaf=[];stack=[(0,0,N,N)];flat=0;fine=0
 while stack:
  i,j,a,b=t=stack.pop()
  # All original vertices in collapsed tile exactly source base and all native source smooth normals are exactly plane.
  if not A[i:a+1,j:b+1].any():leaf.append(t);flat+=1;continue
  if a-i==1 and b-j==1:leaf.append(t);fine+=1;continue
  h=(i+a)//2;v=(j+b)//2
  if a-i>1 and b-j>1:stack.extend([(i,j,h,v),(i,v,h,b),(h,j,a,v),(h,v,a,b)])
  elif a-i>1:stack.extend([(i,j,h,b),(h,j,a,b)])
  else:stack.extend([(i,j,a,v),(i,v,a,b)])
 T=triangulate_tiles(leaf);return T,dict(flat_tiles=flat,fine_tiles=fine,active_vertices=int(active.sum()))
def contact_bound(P,F,ob,eps):
 # z globally Lipschitz wrt original convex parameter coordinates; source oblique map strongly monotone μ.
 # Bound ||L|| <= 1+|kx|+|ky| and ||grad z||<=|dz/du|+|dz/dv| with rational represented coordinate values.
 from fractions import Fraction as Q
 z=[Q(float(x)) for x in P[:,2]];Lz=Q(0);w=Q(W);h=Q(H);mu=Q(1,16)
 for i in range(N):
  for j in range(N):
   a=i*M+j;b=a+M;c=b+1;d=a+1
   Lz=max(Lz,abs(z[b]-z[a])*N/w+abs(z[c]-z[b])*N/h,abs(z[c]-z[d])*N/w+abs(z[d]-z[a])*N/h)
 L=1+abs(Q(float(ob[0])))+abs(Q(float(ob[1])))
 results=[]
 for delta in [Q(1,1000),Q(1,100000),Q(1,10**13)]:
  clearance=delta/(1+Lz*L/mu);ok=clearance>2*Q(eps)
  results.append(dict(delta_m=float(delta),source_clearance_lower_m=float(clearance),eps_m=float(Q(eps)),eligible=ok))
 return results
def run(od):
 for k in ['localized','localized_chip','original_ornate']:
  if k=='original_ornate':
   u,v,B,D,P,F,ob=source('ornate');B=B.reshape(-1,3);P=P.reshape(-1,3)
  else:B,P,F,ob=local_source(k)
  nn,_=norm(P,F);ff,stats=flat_hybrid(B,P,F);chk=chart_check(ff);target=len(ff)
  # Source topology exact projection and final overlay exact certificate; eps=1e-12m to allow grid float64 interpolation residual.
  E=exact(P,ff,F,ob,'0.000000000001',1);sourceE=exact(P,F,F,ob,'0.000000000001',1)
  assert E['certified'] and sourceE['certified']
  print(json.dumps(dict(kind=k,method='exact_flat_hybrid',source_tri=len(F),triangles=target,**stats,**chk,**E,source_projection_certified=sourceE['certified'],contact=contact_bound(P,F,ob,'0.000000000001'))),flush=True)
  if k=='original_ornate':continue
  # Same exact source smoothing retained at chosen nodes.
  models={'ref':(P,nn,F),'flat_hybrid':compact(P,ff,nn)}
  for lock in [False,True]:
   name='native_lock'if lock else 'native_free';m=native_mode(P,nn,F,target,lock,f'{od}/{k}.{target}.{name}');models[name]=m
   from scipy.spatial import cKDTree
   dist,idx=cKDTree(P).query(m[0]);assert max(dist)<1e-6
   z=idx[m[2]];C=chart_check(z);a=measure(P,z,F,ob)if C['chart_valid']else{}
   print(json.dumps(dict(kind=k,method=name,triangles=len(z),**C,**a)),flush=True)
  z=uniform(target,P);models['uniform']=compact(P,z,nn)
  print(json.dumps(dict(kind=k,method='uniform',triangles=len(z),**measure(P,z,F,ob))),flush=True)
  for ci in range(4):
   for fr,t in enumerate(np.linspace(0,1,3)):
    eye,Z=camera(t,ci)
    with open(f'{od}/{k}.{target}.{ci}.{fr}.txt','w')as f:
     f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,Z.ravel()))+'\n')
     for lab,A in models.items():
      p,n,T=transform(A,t);f.write(f'{lab} {len(p)} {len(T)}\n');np.savetxt(f,np.c_[p,n],fmt='%.10g');np.savetxt(f,T[:,[0,2,1]],fmt='%d')
if __name__=='__main__':run(sys.argv[1])

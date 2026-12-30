from variance import *
def ray_aabb_before(x,d,t,lo,hi):
 # conservative slab intersection with closed AABB, F64 reference, margin expands box
 lo=np.asarray(lo)-1e-9;hi=np.asarray(hi)+1e-9
 near=np.full(len(d),-np.inf);far=np.full(len(d),np.inf);possible=np.ones(len(d),bool)
 for k in range(3):
  parallel=np.abs(d[:,k])<1e-14
  possible&=~(parallel&((x[:,k]<lo[k])|(x[:,k]>hi[k])))
  a=np.divide(lo[k]-x[:,k],d[:,k],out=np.zeros(len(d)),where=~parallel)
  b=np.divide(hi[k]-x[:,k],d[:,k],out=np.zeros(len(d)),where=~parallel)
  near=np.maximum(near,np.where(parallel,-np.inf,np.minimum(a,b)))
  far=np.minimum(far,np.where(parallel,np.inf,np.maximum(a,b)))
 return possible&(far>=np.maximum(near,0))&(near<=t+1e-9)&(far>=0)
def paired_tables(o,n,pow2,seed,delta):
 N=len(o['P']);U=qmc.Sobol(4,scramble=True,seed=seed).random_base2(pow2);M=len(U);J0=np.empty((N,M),np.int16);J1=np.empty_like(J0)
 skip0=np.zeros(N);skip1=np.zeros(N);fail0=fail1=0;hits=0
 mover=np.array([n['rects'][k].label=='bench' for k in n['surf']])
 oldlo=np.array([2.1,1,.18]);oldhi=np.array([3.95,2.3,1.05])
 sweptLo=np.minimum(oldlo,oldlo+[delta,0,0]);sweptHi=np.maximum(oldhi,oldhi+[delta,0,0])
 for i in range(N):
  a=o['surf'][i];rect=o['rects'][a];da,db,*_=o['local'][i]
  x=np.broadcast_to(o['P'][i],(M,3)).copy();x[:,rect.a]+=da*(U[:,0]-.5);x[:,rect.b]+=db*(U[:,1]-.5)
  d=np.empty((M,3));rr=np.sqrt(U[:,2]);ph=2*np.pi*U[:,3];d[:,rect.a]=rr*np.cos(ph);d[:,rect.b]=rr*np.sin(ph);d[:,rect.axis]=rect.sign*np.sqrt(1-U[:,2])
  z0,t0=hit(o,x,d,skip=a);z1,t1=hit(n,x+(n['P'][i]-o['P'][i]),d,skip=a);J0[i]=z0;J1[i]=z1
  if np.any(z0<0)|np.any(z1<0):raise ValueError('closed scene')
  hits+=np.count_nonzero(z0!=z1)
  if mover[i]:continue
  unchanged=~mover[z1]
  s0=unchanged & ~ray_aabb_before(x,d,t1,sweptLo,sweptHi)
  s1=unchanged & ~ray_aabb_before(x,d,t1,oldlo,oldhi)
  skip0[i]=s0.mean();skip1[i]=s1.mean()
  fail0+=np.count_nonzero(s0&(z0!=z1));fail1+=np.count_nonzero(s1&(z0!=z1))
 P0=np.array([np.bincount(j,minlength=N)/M for j in J0]);P1=np.array([np.bincount(j,minlength=N)/M for j in J1])
 return J0,J1,P0,P1,skip0,skip1,fail0,fail1,hits/(N*M)
def cost_state(P,p,k,skip):
 # paired residual event always new ray; old ray iff no certified unchanged result.
 c=2-skip;x=solve(np.eye(len(P))-p*P,c)
 for _ in range(k):x=c+P@x
 return x
for delta in [.12,.45,1.]:
 o,n,E0,E1=old_new('furnished',delta,0)
 J0,J1,P0,P1,s0,s1,f0,f1,changed=paired_tables(o,n,13,917,delta)
 B0=solveP(P0,o['rho'],E0);B1=solveP(P1,n['rho'],E1);area=n['A']/sum(n['A']);avg=lambda z:np.sum(area[:,None]*z)/3
 V,oldcost=var_policy(P0,P1,J0,J1,o['rho'],n['rho'],E0,E1,B0,B1,'paired shared',.72,0,True)
 c0=area@cost_state(P1,.72,0,s0);c1=area@cost_state(P1,.72,0,s1)
 F,fc=var_policy(P0,P1,J0,J1,o['rho'],n['rho'],E0,E1,B0,B1,'full',.72,2,True)
 print(delta,'changed',changed,'swept old-only skip uniform',s0.mean(),s1.mean(),'area',area@s0,area@s1,'false skip',f0,f1,'pair ray costs before swept oldonly',oldcost,c0,c1,'variance cost vs full',avg(V)*np.array([oldcost,c0,c1])/(avg(F)*fc),flush=True)

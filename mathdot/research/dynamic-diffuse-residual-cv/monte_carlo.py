from variance import *
def sample_paths(J0,J1,P0,P1,r0,r1,E0,E1,B0,mode,p,k,reps,seed,geom=True,correct_old=True,alpha=None):
 rng=np.random.default_rng(seed);n=len(P1);M=J1.shape[1];q=np.repeat(np.arange(n),reps);j0state=q.copy();active=np.arange(len(q));rays=0
 x=np.zeros((len(q),3));w=np.ones_like(x);wo=np.ones_like(x);coef=np.ones(3) if alpha is None else np.asarray(alpha)
 H=B0*coef
 R0=E0+r0*(P0@B0)-B0
 # generalized old residual included as deterministic anchor correction
 base=(E1-coef*E0)+(coef*R0 if correct_old else 0)
 exactR=E1+r1*(P1@H)-H
 if mode!='full':x[:]=H[q]
 if mode=='whole correlated':
  if not correct_old:raise ValueError('only exact B0 supported for whole correlation')
  x[:]=B0[q]; # coefficient =1 for this baseline
 if not geom and mode=='paired': # known identical geometry -> conditional residual deterministic even if albedo changes
  exactR=E1+r1*(P1@H)-H
 for step in range(1000):
  if not len(active):break
  i=q[active];pp=1. if step<k else p
  if mode=='full':
   x[active]+=w[active]*E1[i];newhit=None
  elif mode=='paired' and geom:
   u=rng.integers(M,size=len(i));newhit=J1[i,u];oldhit=J0[i,u];rays+=2*len(i)
   g=base[i]+r1[i]*H[newhit]-r0[i]*H[oldhit];x[active]+=w[active]*g
  elif mode=='paired' or mode=='oracle':
   g=exactR[i] if correct_old else exactR[i]-coef*R0[i]
   x[active]+=w[active]*g;newhit=None
  elif mode=='uncoupled':
   u=rng.integers(M,size=len(i));newhit=J1[i,u];rays+=len(i)
   x[active]+=w[active]*(E1[i]-H[i]+r1[i]*H[newhit])
  elif mode=='whole correlated':
   io=j0state[active];x[active]+=w[active]*E1[i]-wo[active]*E0[io];newhit=None
  else:raise ValueError(mode)
  alive=rng.random(len(i))<pp
  a=active[alive];ii=i[alive]
  if len(a):
   if mode=='whole correlated':
    u=rng.integers(M,size=len(a));q[a]=J1[ii,u];j0state[a]=J0[io[alive],u];rays+=2*len(a);wo[a]*=r0[io[alive]]/pp
   elif newhit is None:
    u=rng.integers(M,size=len(a));q[a]=J1[ii,u];rays+=len(a)
   else:q[a]=newhit[alive]
   w[a]*=r1[ii]/pp
  active=a
 else:raise ValueError('roulette did not terminate')
 return x.reshape(n,reps,3),rays/(n*reps)
def mc_run():
 old=scene('furnished');J0,P0=table(old,12,332)
 for delta,ld in [(0,.12),(.45,0),(1.,2.)]:
  o,n,E0,E1=old_new('furnished',delta,ld);geom=delta>0
  if geom:J1,P1=table(n,12,332)
  else:J1,P1=J0,P0
  r0=o['rho'];r1=n['rho'];B0=solveP(P0,r0,E0);B1=solveP(P1,r1,E1)
  area=n['A']/sum(n['A']);avg=lambda x:np.sum(area[:,None]*x)/3
  scale=avg(B1*B1)
  for mode,p,k,meth in [('full',.72,2,'full'),('paired',.72,0,'paired shared'),('uncoupled',.72,0,'uncoupled residual'),('whole correlated',.72,0,None),('whole correlated',.72,2,None)]:
   z,cost=sample_paths(J0,J1,P0,P1,r0,r1,E0,E1,B0,mode,p,k,2048,3107,geom)
   mean=z.mean(1);var=z.var(1,ddof=1);mse=avg((mean-B1)**2);pred=avg(var)/2048
   if meth:V,c=var_policy(P0,P1,J0,J1,r0,r1,E0,E1,B0,B1,meth,p,k,geom);ratio=avg(var)/avg(V)
   else:ratio=np.nan
   print('MC',delta,ld,mode,p,k,'ray cost',cost,'var*cost normalized',avg(var)*cost/scale,'mean MSE/expected MC var',mse/max(1e-30,pred),'variance ratio empirical/model',ratio,'negative sample fraction',np.mean(z<0),flush=True)
  if delta==.45:
   # deliberately approximate old cache. Exact old residual term maintains unbiasedness.
   s=(1+.08*np.sin(np.arange(len(B0))[:,None]*.721+np.arange(3)[None,:]))*B0
   R0=E0+r0*(P0@s)-s
   bias=-solveP(P1,r1,R0)
   for corr in [True,False]:
    z,cost=sample_paths(J0,J1,P0,P1,r0,r1,E0,E1,s,'paired',.72,0,2048,4401,True,corr)
    mean=z.mean(1);err=mean-B1;target=B1 if corr else B1+bias
    print('approx cache correction',corr,'observed mean error relative L2',np.sqrt(avg(err*err)/scale),'predicted deterministic omitted-R0 bias',0 if corr else np.sqrt(avg(bias*bias)/scale),'MSE vs theoretical mean / expected MC variance',avg((mean-target)**2)/(avg(z.var(1,ddof=1))/2048),flush=True)
if __name__=='__main__':mc_run()

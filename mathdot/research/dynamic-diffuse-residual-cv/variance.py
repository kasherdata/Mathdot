from core import *

def table(sc,pow2,seed):
 n=len(sc['P']);U=qmc.Sobol(4,scramble=True,seed=seed).random_base2(pow2);M=len(U)
 J=np.empty((n,M),dtype=np.int16);P=np.zeros((n,n))
 for i in range(n):
  k=sc['surf'][i];r=sc['rects'][k];da,db,_,_=sc['local'][i]
  x=np.broadcast_to(sc['P'][i],(M,3)).copy();x[:,r.a]+=da*(U[:,0]-.5);x[:,r.b]+=db*(U[:,1]-.5)
  d=np.empty((M,3));rr=np.sqrt(U[:,2]);ph=2*np.pi*U[:,3]
  d[:,r.a]=rr*np.cos(ph);d[:,r.b]=rr*np.sin(ph);d[:,r.axis]=r.sign*np.sqrt(1-U[:,2])
  idx,_=hit(sc,x,d,skip=k)
  if np.any(idx<0):raise ValueError('scope requires closed scene hits')
  J[i]=idx;P[i]=np.bincount(idx,minlength=n)/M
 return J,P
def old_new(scene_name,delta=0,light_delta=0,repaint=False,seed=626,pow2=13):
 old=scene(scene_name);new=scene(scene_name)
 if delta:
  for k,r in enumerate(new['rects']):
   if r.label!='bench':continue
   d=np.array([delta,0.,0.]);r.level+=d[r.axis];r.a0+=d[r.a];r.a1+=d[r.a];r.b0+=d[r.b];r.b1+=d[r.b];new['P'][r.ids.ravel()]+=d
 if repaint:
  mask=np.array([new['rects'][k].label=='east' for k in new['surf']]);new['rho'][mask]=[.73,.23,.09]
 p0=[1.1,2.,2.45];p1=[1.1+light_delta,2.,2.45]
 fixed=[([4.2,3.2,1.6],[.6,1.2,2.2])]
 E0=direct(old,[(p0,[4.6,4.0,3.3])]+fixed,8);E1=direct(new,[(p1,[4.6,4.0,3.3])]+fixed,8)
 return old,new,E0,E1
def solveP(P,rho,E):
 n=len(P);return np.stack([solve(np.eye(n)-rho[:,k,None]*P,E[:,k],assume_a='gen') for k in range(3)],1)
def var_policy(P0,P1,J0,J1,r0,r1,E0,E1,B0,B1,method,p,k=0,geom=True,oldres=None):
 # conditional exact variance of infinite RR estimator on finite transition table.
 # k deterministic initial steps before p-roulette; new geometry/old hits coupled via same sampled index.
 n=len(P1);Delta=B1-B0
 if method=='full':
  m=B1;local=np.maximum(0,r1*r1*(P1@(m*m)-(P1@m)**2));mode=0
 elif method=='uncoupled residual':
  m=Delta;local=np.maximum(0,r1*r1*(P1@(B1*B1)-(P1@B1)**2));mode=1
 elif method=='oracle residual':
  m=Delta;local=np.maximum(0,r1*r1*(P1@(m*m)-(P1@m)**2));mode=0
 elif method=='paired shared':
  m=Delta;local=np.empty_like(m)
  # E and cached residual deterministic, so no effect on variance of conditional g+rho Delta.
  if geom:
   for i in range(n):
    v=r1[i]*B1[J1[i]]-r0[i]*B0[J0[i]]
    local[i]=np.var(v,axis=0)
  else:local=np.maximum(0,r1*r1*(P1@(m*m)-(P1@m)**2))
  mode=2 if geom else 0
 elif method=='paired independent':
  m=Delta;local=np.empty_like(m)
  if geom:
   for i in range(n):
    v=r1[i]*B0[J1[i]]-r0[i]*B0[J0[i]]
    local[i]=np.var(v,axis=0)
  else:local[:]=0
  local+=np.maximum(0,r1*r1*(P1@(m*m)-(P1@m)**2));mode=3 if geom else 0
 elif method=='guided oracle':
  # ideal previous-cache guided proposal, knows current transition table, mixed floor for support.
  m=B1;vv=[];cost=k+p/(1-p)
  for ch in range(3):
   g=np.maximum(B0[:,ch],1e-10);Q=.25*P1+.75*P1*g[None,:]/np.maximum((P1@g)[:,None],1e-30)
   R=np.divide(P1*P1,Q,out=np.zeros_like(P1),where=Q>0)
   # conditional full path continuation expectation/squared moment under proposal
   mom=R@(m[:,ch]**2);mu=P1@m[:,ch]
   var0=r1[:,ch]**2*np.maximum(0,mom-mu*mu)
   M=(r1[:,ch]**2/p)[:,None]*R
   # spectral radius upper via positive power iteration bound
   v=np.ones(n)
   for j in range(40):v=M@v
   rb=np.max((M@v)/np.maximum(v,1e-100))
   if rb>=1:vv.append(np.full(n,np.inf));continue
   val=solve(np.eye(n)-M,var0+(1/p-1)*r1[:,ch]**2*mom)
   for j in range(k):val=var0+r1[:,ch]**2*(R@val)
   vv.append(val)
  return np.stack(vv,1),cost
 else:raise ValueError(method)
 V=np.empty_like(m)
 for ch in range(3):
  A=(r1[:,ch]**2/p)[:,None]*P1
  b=local[:,ch]+(1/p-1)*r1[:,ch]**2*(P1@(m[:,ch]**2))
  z=solve(np.eye(n)-A,b)
  for j in range(k):z=local[:,ch]+r1[:,ch]**2*(P1@z)
  V[:,ch]=z
 steps=k+1/(1-p);transitions=k+p/(1-p)
 cost=[transitions,steps,2*steps,2*steps+transitions][mode]
 return V,cost
def finite_cache(P,r,E,B0,k):
 m=B0.copy();V=np.zeros_like(m)
 for _ in range(k):
  V=r*r*np.maximum(0,P@V+P@(m*m)-(P@m)**2);m=E+r*(P@m)
 return m,V
def evaluate(name,delta,ld,repaint,old,J0,P0):
 o,n,E0,E1=old_new(name,delta,ld,repaint)
 geom=delta>0
 if geom:J1,P1=table(n,13,626)
 else:J1,P1=J0,P0
 r0=o['rho'];r1=n['rho'];B0=solveP(P0,r0,E0);B1=solveP(P1,r1,E1)
 area=n['A']/sum(n['A']);avg=lambda z:np.sum(area[:,None]*z)/3
 truepow=avg(B1*B1)
 print('SCENARIO',name,delta,ld,repaint,'changed hits',np.mean(J0!=J1),'mean worst source delta',np.sqrt(avg((B1-B0)**2)/truepow), 'normalizer',truepow,flush=True)
 choices={}
 methods=['full','uncoupled residual','paired shared','paired independent','oracle residual','guided oracle']
 # compare practical RR startup and optimize cost*variance per method over small common grid
 for m in methods:
  best=None
  for p in [.72,.82,.90,.95]:
   for k in [0,2,4]:
    V,cost=var_policy(P0,P1,J0,J1,r0,r1,E0,E1,B0,B1,m,p,k,geom)
    vc=avg(V)*cost
    if best is None or vc<best[0]:best=(vc,p,k,cost,avg(V),V)
  choices[m]=best
 ref=choices['full'][0]
 for m in methods:
  b=choices[m];print(m,'cost variance / full',b[0]/ref,'p,k',b[1:3],'step ray visits',b[3],'avg normalized variance',b[4]/truepow,flush=True)
 # biased finite cache: compare expected MSE at budget64 and budget256 vs optimal finite table unbiased policies
 for budget in [16,64,256]:
  best=min((avg((m-B1)**2)+avg(v)/max(1,int(budget/k)),k) for k in [1,2,4,8] for m,v in [finite_cache(P1,r1,E1,B0,k)])
  print('budget',budget,'best finite cache MSE',best[0]/truepow,'k',best[1],'paired RR MSE',choices['paired shared'][4]/max(1,int(budget/choices['paired shared'][3]))/truepow,'full RR MSE',choices['full'][4]/max(1,int(budget/choices['full'][3]))/truepow,flush=True)
 return (n,J0,J1,P0,P1,E0,E1,r0,r1,B0,B1,choices)
def run():
 name='furnished';old=scene(name);J0,P0=table(old,13,626)
 for delta,ld,repaint in [(0,.12,False),(0,.6,False),(0,2.,False),(.12,0,False),(.45,0,False),(1.,0,False),(1.,2.,False),(0,0,True)]:
  evaluate(name,delta,ld,repaint,old,J0,P0)
if __name__=='__main__':run()

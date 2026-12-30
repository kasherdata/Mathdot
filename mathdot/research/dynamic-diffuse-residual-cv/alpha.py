from variance import *
def alpha_coeff(P,J0,J1,r0,r1,B0,B1,p,k,geom):
 n=len(P);area=np.ones(n)/n
 l0=np.zeros_like(B0);l1=np.zeros_like(B0);l2=np.zeros_like(B0)
 for i in range(n):
  x=r1[i]*B1[J1[i]]
  y=(r0[i]*B0[J0[i]]) if geom else (r1[i]*B0[J1[i]])
  x=x-x.mean(0);y=y-y.mean(0)
  l0[i]=np.mean(x*x,0);l1[i]=np.mean(x*y,0);l2[i]=np.mean(y*y,0)
 M0=P@(B1*B1);M1=P@(B1*B0);M2=P@(B0*B0)
 vals=[]
 for local,mom in [(l0,M0),(l1,M1),(l2,M2)]:
  ans=np.zeros_like(B0)
  for ch in range(3):
   M=(r1[:,ch]**2/p)[:,None]*P
   b=local[:,ch]+(1/p-1)*r1[:,ch]**2*mom[:,ch]
   v=solve(np.eye(n)-M,b)
   for _ in range(k):v=local[:,ch]+r1[:,ch]**2*(P@v)
   ans[:,ch]=v
  vals.append(ans)
 return vals
def run_alpha():
 old=scene('furnished');J0,P0=table(old,13,626)
 for delta,ld,repaint in [(0,.12,False),(0,.6,False),(0,2.,False),(.12,0,False),(.45,0,False),(1.,0,False),(1.,2.,False),(0,0,True)]:
  o,n,E0,E1=old_new('furnished',delta,ld,repaint);geom=delta>0
  if geom:J1,P1=table(n,13,626)
  else:J1,P1=J0,P0
  r0=o['rho'];r1=n['rho'];B0=solveP(P0,r0,E0);B1=solveP(P1,r1,E1);area=n['A']/sum(n['A'])
  avg=lambda x:np.sum(area[:,None]*x)/3
  # no sampling for regression, use known direct term, clipped positive coefficient
  ls=np.clip(np.sum(area[:,None]*E0*E1,0)/np.maximum(1e-20,np.sum(area[:,None]*E0*E0,0)),0,2)
  opt=None
  for p,k in [(0.72,0),(.72,2),(.82,0),(.9,0)]:
   C,B,A=alpha_coeff(P1,J0,J1,r0,r1,B0,B1,p,k,geom);agg=lambda x:np.sum(area[:,None]*x,0)
   aa=np.clip(agg(B)/np.maximum(1e-20,agg(A)),0,2)
   V=lambda a:np.maximum(0,C-2*B*a+A*a*a)
   cost=2*(k+1/(1-p)) if geom else k+p/(1-p)
   r=[avg(V(1))*cost,avg(V(ls))*cost,avg(V(aa))*cost]
   if opt is None or r[-1]<opt[0][-1]:opt=(r,p,k,aa,ls)
  full=min(avg(V)*cost for p,k in [(0.72,0),(.72,2),(.82,0),(.9,0),(.72,4)] for V,cost in [var_policy(P0,P1,J0,J1,r0,r1,E0,E1,B0,B1,'full',p,k,geom)])
  print('alpha',delta,ld,repaint,'p,k',opt[1:3],'oracle perRGB',opt[3],'direct LS',opt[4],'cost variance alpha1/LS/oracle vs full',np.array(opt[0])/full,flush=True)
if __name__=='__main__':run_alpha()

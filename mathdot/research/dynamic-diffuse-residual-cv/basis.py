from variance import *
def paired_variance(P,J0,J1,r0,r1,H,B1,p,k,geom):
 D=B1-H;n=len(P);local=np.zeros_like(D)
 if geom:
  for i in range(n):local[i]=np.var(r1[i]*B1[J1[i]]-r0[i]*H[J0[i]],axis=0)
 else:local=np.maximum(0,r1*r1*(P@(D*D)-(P@D)**2))
 vv=[]
 for ch in range(3):
  M=(r1[:,ch]**2/p)[:,None]*P
  z=solve(np.eye(n)-M,local[:,ch]+(1/p-1)*r1[:,ch]**2*(P@(D[:,ch]**2)))
  for _ in range(k):z=local[:,ch]+r1[:,ch]**2*(P@z)
  vv.append(z)
 return np.stack(vv,1),2*(k+1/(1-p)) if geom else k+p/(1-p)
def run_basis():
 old=scene('furnished');J0,P0=table(old,12,606);r0=old['rho']
 shifts=[0.,.6,1.2,1.8,2.4];fixed=[([4.2,3.2,1.6],[.6,1.2,2.2])]
 EE=np.array([direct(old,[([1.1+ld,2.,2.45],[4.6,4.,3.3])]+fixed,8) for ld in shifts])
 BB=np.array([solveP(P0,r0,E) for E in EE])
 for delta,ld,repaint in [(0,.3,False),(0,.9,False),(0,1.5,False),(0,2.1,False),(.45,1.5,False),(1.,2.1,False),(0,1.5,True)]:
  o,n,E0,E1=old_new('furnished',delta,ld,repaint);geom=delta>0
  if geom:J1,P1=table(n,12,606)
  else:J1,P1=J0,P0
  r1=n['rho'];B1=solveP(P1,r1,E1);area=n['A']/sum(n['A']);avg=lambda x:np.sum(area[:,None]*x)/3
  variants=[BB[0],BB[int(np.argmin(abs(np.array(shifts)-ld)))]] 
  hi=np.searchsorted(shifts,ld);lo=max(0,hi-1);t=(ld-shifts[lo])/(shifts[hi]-shifts[lo]);variants.append((1-t)*BB[lo]+t*BB[hi])
  weights=np.stack([nnls(np.sqrt(area)[:,None]*EE[:,:,ch].T,np.sqrt(area)*E1[:,ch])[0] for ch in range(3)],1)
  variants.append(np.einsum('knc,kc->nc',BB,weights))
  best=[]
  for H in variants:
   vc=min(avg(V)*cost for p,k in [(.72,0),(.72,2),(.82,0),(.9,0)] for V,cost in [paired_variance(P1,J0,J1,r0,r1,H,B1,p,k,geom)])
   best.append(vc)
  full=min(avg(V)*cost for p,k in [(.72,0),(.72,2),(.82,0),(.9,0)] for V,cost in [var_policy(P0,P1,J0,J1,r0,r1,E0,E1,BB[0],B1,'full',p,k,geom)])
  print('basis',delta,ld,repaint,'stale nearest lerp NNLS cache-only relative RMS',np.round([np.sqrt(avg((h-B1)**2)/avg(B1*B1)) for h in variants],6),'variance-cost ratios vs full',np.array(best)/full,'NNLS nonnegative weights',np.round(weights.sum(0),4),flush=True)
if __name__=='__main__':run_basis()

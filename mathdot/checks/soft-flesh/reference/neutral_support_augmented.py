#!/usr/bin/env python3
'''Ordinary sparse augmented-Lagrangian neutral static capsule support.
Same energy, box constraints and numerical full-tet witness as dense SLSQP
reference. No engine or dynamic claim. Standard method to avoid cubic dense
contact solve; compare n2/n3 against ordinary SLSQP before n4.
'''
from __future__ import annotations
import argparse,json,numpy as np
from scipy.optimize import minimize
from neutral_static_reference import Specimen
from neutral_support_reference import segment_tet_distance
from slanted_support_witness import capsule,a,r,hs

def key(ids,w):return tuple(sorted((int(j),round(float(i),9)) for j,i in zip(ids,w) if i>1e-9))
def projected_box(g,x,bounds):
 z=g.copy()
 for i,(lo,hi) in enumerate(bounds):
  if lo is not None and x[i]<=lo+1e-9 and z[i]>0:z[i]=0
  if hi is not None and x[i]>=hi-1e-9 and z[i]<0:z[i]=0
 return z

def run(n):
 s=Specimen(n,.065,.2,50);x=s.p.copy();gravity=np.zeros(3);nodes=np.arange(len(x));ids=np.repeat(nodes[:,None],4,axis=1);weights=np.zeros((len(x),4));weights[:,0]=1.;lm=np.zeros(len(ids));keys={key(a,b) for a,b in zip(ids,weights)}
 bounds=[(0,None) if i%3==2 else (None,None) for i in range(x.size)]
 for i in s.base:
  bounds[3*i+2]=(0,0)
  for q in range(2):bounds[3*i+q]=(s.p[i,q]-.5,s.p[i,q]+.5)
 rho=10.;records=[];status='STATIC_SUPPORT_CANDIDATE';nit=0;outer_total=0
 def contact(flat,c):
  pts=np.einsum('nk,nkj->nj',weights,flat.reshape(-1,3)[ids]);return capsule(pts,c,a)[:2]
 def scatter(g,wg):
  z=g.reshape(-1,3).copy()
  for j in range(4):np.add.at(z,ids[:,j],weights[:,j,None]*wg)
  return z.ravel()
 for load in np.linspace(0,1,21):
  c=np.array([0.,-1.55+load,.45]);rho=10.;last_v=np.inf;converged=False;res=None
  for outer in range(70):
   outer_total+=1
   def aug(flat):
    E,g=s.objective(flat,gravity);phi,j=contact(flat,c);mu=np.maximum(0.,lm-rho*phi)
    return E+float(np.dot(mu,mu)-np.dot(lm,lm))/(2*rho),scatter(g,-mu[:,None]*j)
   res=minimize(aug,x.ravel(),jac=True,method='L-BFGS-B',bounds=bounds,options={'maxiter':1800,'ftol':1e-13,'gtol':1e-8,'maxls':50});x=res.x.reshape(-1,3);nit+=res.nit
   _,_,J=s.deformation(x)
   if not np.isfinite(J).all() or J.min()<=.05:status='INVALID_ELEMENT';break
   phi,j=contact(x.ravel(),c);lm=np.maximum(0.,lm-rho*phi);_,gradient=s.objective(x.ravel(),gravity);pg=projected_box(scatter(gradient,-lm[:,None]*j),x.ravel(),bounds)
   primal=max(0.,float(-phi.min()));station=float(np.max(np.abs(pg)));comp=float(np.max(np.abs(lm*phi)));dist,w,_=segment_tet_distance(x[s.t],c-hs*a,c+hs*a);gaps=dist-r;bad=np.flatnonzero(gaps < -1e-5)
   if dist.min()<1e-9:status='UNRESOLVED_AXIS';break
   additions=[]
   for k in bad:
    kk=key(s.t[k],w[k])
    if kk not in keys:keys.add(kk);additions.append(k)
   if not len(bad) and primal<=1e-8 and station<=1e-5 and comp<=1e-8:
    converged=True;break
   if additions:
    ids=np.concatenate([ids,s.t[additions]]);weights=np.concatenate([weights,w[additions]]);lm=np.concatenate([lm,np.zeros(len(additions))])
   if primal>max(1e-8,.5*last_v):rho=min(1e6,2*rho)
   last_v=primal
  if not converged and status=='STATIC_SUPPORT_CANDIDATE':status='UNRESOLVED_NUMERICAL_KKT'
  records.append({'load':float(load),'outer':outer+1,'inner_iterations_total':nit,'samples':len(ids),'penalty':rho,'primal_gap_R':primal,'projected_stationarity_inf':station,'complementarity':comp,'min_tet_gap_R':float(gaps.min()),'violating_tets':len(bad),'volume_ratio':float(np.dot(s.vol,J)/s.rest_volume),'min_J':float(J.min()),'candidate_accepted':converged})
  print('AUGMENTED',n,records[-1],flush=True,file=__import__('sys').stderr)
  if not converged:break
 out=s.result(x,gravity,0.,None,converged,res.message,nit,bounds,True);out.update(status=status,achieved_load=records[-1]['load'],n=n,shape='capsule',continuous_path_records=records,outer_total=outer_total,scope='ordinary sparse augmented Lagrangian with same numerical all-tet check, static neutral reference only')
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--n',type=int,choices=[2,3,4],required=True);a1=p.parse_args();print(json.dumps(run(a1.n),allow_nan=False))

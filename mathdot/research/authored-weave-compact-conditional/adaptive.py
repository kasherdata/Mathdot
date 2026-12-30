from warp import *
import itertools
def expand_axis(X,coarse,fine,axis,period=None):
 if period is None:
  i=np.clip(np.searchsorted(coarse,fine)-1,0,len(coarse)-2);j=i+1;t=np.clip((fine-coarse[i])/(coarse[j]-coarse[i]),0,1)
 else:
  z=fine/(period/len(coarse));i=np.floor(z).astype(int)%len(coarse);j=(i+1)%len(coarse);t=z-np.floor(z)
 shape=[1]*X.ndim;shape[axis]=len(fine);t=t.reshape(shape)
 return (1-t)*np.take(X,i,axis=axis)+t*np.take(X,j,axis=axis)
def expand_grid(X,coarse,fine):
 for i,period in enumerate([None,360,None,180]):X=expand_axis(X,coarse[i],fine[i],i,period)
 return X
def physical_factors(axes,mass,F):
 ht,hp,dt,dp=axes;h=np.deg2rad(ht)[:,None,None,None];u=dt[None,None,:,None]/90;p=np.deg2rad(dp)[None,None,None,:]
 d=u*dmax(h,p);a=np.cos(h)*np.cos(d);b=np.sin(h)*np.sin(d)*np.cos(p)
 vz=a-b;lz=a+b
 shape=(len(ht),len(hp),len(dt),len(dp));v=np.broadcast_to(vz,shape);l=np.broadcast_to(lz,shape)
 factor=F.reshape(shape)*mass.reshape(len(ht),len(hp),1,1)/(4*np.maximum(.001,v))
 return factor,l
def choose_grids(R,Q,M,axes,mass,F,MM,budget):
 W,L=physical_factors(axes,mass,F);shape=tuple(map(len,axes))
 Y=np.concatenate((R[...,None],Q),axis=2).reshape(shape+(4,))
 scale=np.concatenate((W[...,None],np.repeat(L[...,None],3,axis=4)),axis=4)
 target=Y*scale;den=np.linalg.norm(target)
 best=None;count=0
 for steps in itertools.product([1,2,3,4,6],[1,2,3,4,6],[1,2,3],[1,2,3,4,6]):
  ax,rt,qt,mt=subsample(R,Q,M,axes,steps)
  nbytes=2*(rt.size+qt.size+MM[2].size)
  if nbytes>budget or nbytes<.48*budget:continue
  # All warped nodes physically valid. Do not use held-out path samples to select this grid.
  Y0=np.concatenate((rt[...,None],qt),axis=2).reshape(tuple(map(len,ax))+(4,))
  Y1=expand_grid(Y0,ax,axes)
  score=np.linalg.norm((Y1-Y)*scale)/max(1e-20,den)
  count+=1
  if best is None or score<best[0]:best=(score,steps,ax,rt,qt,mt,nbytes)
 return best,count
def run(kind):
 E=fabric(kind);S=grid(E,64);th,ph,D,A=build_table(E,S,20);axes=grid_axes_warp()
 R,Q,M,mass,F=angle_table_warp(E,S,th,ph,A,axes);MM=mass_map(E,S,2)
 print('valid warp table',kind,int(M.sum()),M.size,flush=True)
 choices={}
 for budget in [16384,24576,36864,65536]:
  chosen,count=choose_grids(R,Q,M,axes,mass,F,MM,budget)
  if chosen is None:continue
  choices['adaptive'+str(budget)]=chosen;print('adaptive train',kind,budget,'of',count,'score/steps/bytes',chosen[0],chosen[1],chosen[-1],flush=True)
 Q2=Q.reshape(len(Q),-1);M3=np.repeat(M,3,axis=1)
 fit=(positive_fit(R,M*np.maximum(1e-5,mass[:,None]/max(1e-10,mass.max()))**1.5,4),positive_fit(Q2,M3,4))
 fs=(signed_fit(R,M,4),signed_fit(Q2,M3,4))
 t,w=lagfit(6,128.);X,W=make_features(E,S,D,A,t);r0=16 if kind in ['silk','narrow'] else 8;U=lowbasis(X,W,r0);C=(X@U).reshape(len(th),len(ph),len(t),U.shape[1]).astype(np.float16).astype(float);HH=htable(E,S,U,3);reps=rep_cache(E,S,clusters(S,8),A,th,ph,4)
 def evals(v,l):
  c=coords_warp(v,l);h=c[0];f=fres(E,v,l,h)/(4*max(1e-20,v[2]));massq=lookup(MM[2],MM[0],MM[1],h)
  da=lookup(C,th,ph,v);db=lookup(C,th,ph,l);hm=hlookup(HH,h,U.shape[1]);g=max(0,f*np.sum(w*np.einsum('ki,ij,kj->k',da,hm,db)))+rest_pred(E,reps,th,ph,v,l)
  out={'gram':g}
  for name,(sf,rf) in [('weighted4',fit),('signed4',fs)]:
   out[name]=f*massq*np.clip(eval_factor(sf,axes,c)[0],0,1)+np.maximum(0,eval_factor(rf,axes,c,3))*l[2]
  for name,(_,steps,ax,rt,qt,mt,nbytes) in choices.items():
   rr,s=eval_direct(rt,ax,c,mt);qq,z=eval_direct(qt,ax,c,mt)
   out[name]=f*massq*np.clip(rr,0,1)+np.maximum(0,qq)*l[2]
  mw=np.clip((min(v[2],l[2])-.18)/.16,0,1);mw=mw*mw*(3-2*mw)
  if not corner_guard_warp(c,axes):mw=0.
  out.update({'hybrid_'+k:mw*y+(1-mw)*g for k,y in list(out.items()) if k!='gram'})
  return out,mw
 def evaluate(pairs,label):
  refs=[];data={};mws=[];qs=[]
  for v,l in pairs:
   r=render_pair(E,S,v,l).mean(0);out,mw=evals(v,l);refs.append(r);mws.append(mw);qs.append(min(v[2],l[2]))
   for k,y in out.items():data.setdefault(k,[]).append(y)
  ref=np.array(refs);mws=np.array(mws);qs=np.array(qs);s=qs>=.25
  print('hybrid coverage',kind,label,'compact only',np.sum(mws==1),'blend',np.sum((mws>0)&(mws<1)),'gram only',np.sum(mws==0),'total',len(mws),'old gram term proxy',6*r0*r0,'average hybrid Gram fraction',np.mean(mws<1),flush=True)
  for k,y in data.items():
   y=np.array(y);e=np.linalg.norm(y-ref,axis=1)/np.linalg.norm(ref,axis=1)
   diff=np.linalg.norm(np.diff(y,axis=0)-np.diff(ref,axis=0))/max(1e-20,np.linalg.norm(np.diff(ref,axis=0)))
   print('adaptive validation',kind,label,k,'all L2',np.linalg.norm(y-ref)/np.linalg.norm(ref),'nongraze L2',np.linalg.norm((y-ref)[s])/max(1e-20,np.linalg.norm(ref[s])),'mean/max rel',e.mean(),e.max(),'ordered diff L2',diff,flush=True)
 evaluate(direction_set(),'heldout128')
 for a in [0,45]:evaluate([(dvec(55,a),dvec(55,p)) for p in np.arange(0,360,2)],'moving-'+str(a))
 # Directional hemispheric integrated radiance, finite QMC only; not continuum energy or device.
 dirs=[dvec(np.rad2deg(np.arccos(z)),360*p) for z,p in qmc.Sobol(2,scramble=True,seed=381).random_base2(8)]
 for angle in [0,60,80]:
  v=dvec(angle,0);E0=np.zeros(3);Es={}
  for l in dirs:
   E0+=render_pair(E,S,v,l).mean(0);out,mw=evals(v,l)
   for k,y in out.items():Es[k]=Es.get(k,0)+y
  print('energy',kind,angle,'reference',E0*2*np.pi/len(dirs),'candidate',[(k,np.round(y*2*np.pi/len(dirs),6)) for k,y in Es.items() if k.startswith('hybrid_')],flush=True)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('kind',nargs='*',default=['silk','linen','velvet']);a=p.parse_args()
 for k in a.kind:run(k)

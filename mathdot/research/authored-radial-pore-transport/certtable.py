from variance import *
def table_bound(E,step=.5,K=512,include_Dupper=False):
 maxth=np.rad2deg(np.arctan2(1,maxslope(E.rho)))-1e-8
 th=np.r_[np.arange(0,maxth,step),maxth];edges=np.linspace(0,1,K+1)
 t0,t1=edges[:-1],edges[1:];s0=np.minimum(slope(E.rho,t0),slope(E.rho,t1));s1=np.maximum(np.maximum(slope(E.rho,t0),slope(E.rho,t1)),np.where((t0<=.2)&(.2<=t1),maxslope(E.rho),0))
 amax=np.cos(np.deg2rad(th[:-1]))[:,None]/np.sqrt(1+s0*s0)[None,:]
 amin=np.cos(np.deg2rad(th[1:]))[:,None]/np.sqrt(1+s1*s1)[None,:]
 bmin=np.sin(np.deg2rad(th[:-1]))[:,None]*s0[None,:]/np.sqrt(1+s0*s0)[None,:]
 bmax=np.sin(np.deg2rad(th[1:]))[:,None]*s1[None,:]/np.sqrt(1+s1*s1)[None,:]
 out=[]
 def f1(A,B):
  d=(A-B)*(A+B);r=np.sqrt(np.maximum(1e-300,d));return np.where(d>0,1/r+A/(d*r),np.inf)
 def f4(A,B):
  d=(A-B)*(A+B);safe=np.where(d>0,d,np.nan);r=np.sqrt(safe)
  return 5/32*(1/r+A/(safe*r))+1/8*(2*A*A+B*B)/(2*safe*safe*r)+1/16*A*(2*A*A+3*B*B)/(2*safe*safe*safe*r)
 for a in E.alpha:
  k=np.sqrt(1-a*a);L=(f1(1-k*amin,k*bmin)+f1(1+k*amax,k*bmin))*a*a/(4*PI)
  Dhi=(f1(1-k*amax,k*bmax)+f1(1+k*amin,k*bmax))*a*a/(4*PI)
  U=(f4(1-k*amax,k*bmax)+f4(1+k*amin,k*bmax))*(a*a/PI)**2
  L=np.mean(L*np.sqrt(1+s0*s0)[None,:],axis=1);Dhi=np.mean(Dhi*np.sqrt(1+s1*s1)[None,:],axis=1);U=np.mean(U*(1+s1*s1)[None,:],axis=1);U=np.where(np.isfinite(U),U,np.inf)
  # Bake one-sided half representation; modest engineering pad, not directed-rounding proof of CPU arithmetic.
  L=np.maximum(0,np.nextafter((L*(1-1e-6)).astype(np.float16),np.float16(-np.inf)).astype(float))
  with np.errstate(over='ignore'):U=np.nextafter((U*(1+1e-6)).astype(np.float16),np.float16(np.inf)).astype(float)
  with np.errstate(over='ignore'):Dhi=np.nextafter((Dhi*(1+1e-6)).astype(np.float16),np.float16(np.inf)).astype(float)
  out.append(np.stack([L,U,Dhi],axis=1) if include_Dupper else np.stack([L,U],axis=1))
 return th,np.stack(out)
def sigma_lookup(E,v,l,tab):
 h=unit(v+l);t=np.rad2deg(np.arccos(np.clip(h[2],0,1)));th,Q=tab
 if not admitted(E,v,l) or not 0<=t<=th[-1]:return np.inf
 i=np.clip(np.searchsorted(th,t,side='right')-1,0,len(th)-2);L=U=0.;s=maxslope(E.rho)
 for j,(a,w) in enumerate(zip(E.alpha,E.weights)):
  l1,u2=Q[j,i,:2];L+=w*l1*ring_G_bounds(v,l,np.array([s]),a)[0][0];U+=w*u2
 if not np.isfinite(U):
  cap=np.sqrt(1+s*s)*sum(w/(PI*a*a) for a,w in zip(E.alpha,E.weights));U=cap*cap
 return fres(E,v,h)/(4*v[2])*np.sqrt(max(0,U-L*L))
def run_table():
 rng=np.random.default_rng(240);tot=np.zeros(4,int)
 for name in ['fine','medium','oily','deep']:
  E=preset(name);tab=table_bound(E,.5,512);X,Y,G=surface(E,256);H,N,A,mask,dx,dy=G;disk=mask.mean();R=np.sqrt(E.fraction/PI)+np.sqrt(2)/(2*256)
  print('certificate table',name,'bytes',2*tab[1].size,'infinite upper cells',np.sum(~np.isfinite(tab[1][:,:,1])),flush=True)
  for tv,tl,phi in [(25,25,180),(55,50,165),(75,65,180)]:
   v,l=vec(tv,0),vec(tl,phi)
   if not admitted(E,v,l):continue
   rv=image_spec(E,N,A,v,l);base=macro(E,v,l);poremean=rv[mask].mean();sigma=np.std(rv[mask]);upper=sigma_lookup(E,v,l,tab);direct=moment_bound(E,v,l)
   cap=fres(E,v,unit(v+l))/(4*v[2])*np.sqrt(1+maxslope(E.rho)**2)*sum(w/(PI*a*a) for a,w in zip(E.alpha,E.weights))
   print('table sigma',name,tv,tl,sigma,upper,direct,'violation',sigma>upper+1e-10,flush=True)
   for w,h in [(.25,.25),(.6,.6),(1,1),(1.4,2.2),(2,2),(4.3,2.6),(8.2,7.3),(16.2,15.3)]:
    stats=np.zeros(4,int);vals=[]
    for i in range(64):
     x,y=rng.uniform(-.5,.5,2);truth=box(rv,x,y,w,h);f=box(mask.astype(float),x,y,w,h);err=abs(truth-((1-f)*base+f*poremean))
     full,n=counts(x,y,w,h,R);p=np.clip((f*w*h-full*disk)/max(1e-20,n*disk),0,1);fac=n*disk/(w*h)*np.sqrt(p*(1-p))
     b0=min(1,n*disk/(w*h))*cap;b1=fac*upper
     if abs(w-round(w))<1e-12 and abs(h-round(h))<1e-12:b0=b1=0.
     stats+=np.array([err>b0+2e-5,err>b1+2e-5,b0<=.05*truth,b1<=.05*truth],int)
    tot+=stats;print('table coverage',name,tv,tl,w,h,'cap/table violation, admit',stats,flush=True)
 print('table total cap/table violations, admit',tot,flush=True)

def pore_interval_lookup(E,v,l,tab):
 h=unit(v+l);t=np.rad2deg(np.arccos(np.clip(h[2],0,1)));th,Q=tab
 if not admitted(E,v,l) or not 0<=t<=th[-1]:return 0.,np.inf
 i=np.clip(np.searchsorted(th,t,side='right')-1,0,len(th)-2);lo=hi=0.;s=maxslope(E.rho)
 def maxcos(d):
  z=d[2];xy=np.linalg.norm(d[:2])
  return 1. if xy/z<=s else min(1.,(z+s*xy)/np.sqrt(1+s*s))
 for j,(a,w) in enumerate(zip(E.alpha,E.weights)):
  dl,d2,du=Q[j,i];glo=ring_G_bounds(v,l,np.array([s]),a)[0][0];ghi=2/(smith(maxcos(v),a)+smith(maxcos(l),a))
  if not np.isfinite(du):du=np.sqrt(1+s*s)/(PI*a*a)
  lo+=w*dl*glo;hi+=w*du*ghi
 scale=fres(E,v,h)/(4*v[2]);return scale*lo,scale*hi
def run_full_guard():
 rng=np.random.default_rng(240);tot=np.zeros(5,int)
 for name in ['fine','medium','oily','deep']:
  E=preset(name);tab=table_bound(E,.25,1024,True);bake0=bake(E,2,.5,True);X,Y,G=surface(E,256);H,N,A,mask,dx,dy=G;disk=mask.mean();R=np.sqrt(E.fraction/PI)+np.sqrt(2)/(2*256)
  print('full guard table',name,'bytes',2*tab[1].size,flush=True)
  for tv,tl,phi in [(25,25,180),(55,50,165),(75,65,180)]:
   v,l=vec(tv,0),vec(tl,phi)
   if not admitted(E,v,l):continue
   rv=image_spec(E,N,A,v,l);base=macro(E,v,l);poremean=rv[mask].mean();sigma=sigma_lookup(E,v,l,tab);lo,hi=pore_interval_lookup(E,v,l,tab)
   porehat=(eval_bake(E,v,l,bake0,2)-(1-E.fraction)*base)/E.fraction
   berr=max(abs(porehat-lo),abs(porehat-hi))
   print('full pore lookup interval',name,tv,tl,poremean,porehat,lo,hi,'pore interval contains',lo<=poremean<=hi,flush=True)
   for w,h in [(.25,.25),(.6,.6),(1,1),(1.4,2.2),(2,2),(4.3,2.6),(8.2,7.3),(16.2,15.3)]:
    stats=np.zeros(5,int)
    for i in range(64):
     x,y=rng.uniform(-.5,.5,2);truth=box(rv,x,y,w,h);f=box(mask.astype(float),x,y,w,h);est=(1-f)*base+f*porehat;ideal=(1-f)*base+f*poremean
     full,n=counts(x,y,w,h,R);p=np.clip((f*w*h-full*disk)/max(1e-20,n*disk),0,1);fac=n*disk/(w*h)*np.sqrt(p*(1-p))
     bpartial=fac*sigma
     if abs(w-round(w))<1e-12 and abs(h-round(h))<1e-12:bpartial=0.
     B=bpartial+f*berr
     # Implementable relative criterion: if B<=eps/(1+eps)*abs(est), then B/abs(truth)<=eps.
     accept=B<=.05/1.05*max(1e-20,est)
     stats+=np.array([abs(truth-ideal)>bpartial+2e-5,abs(truth-est)>B+2e-5,accept,accept and abs(truth-est)>.05*truth,bpartial<=.05*truth],int)
    tot+=stats;print('full guard coverage',name,tv,tl,w,h,'partial/full violations, accepted, false accepts, partial oracle accepts',stats,flush=True)
 print('full guard totals',tot,flush=True)

if __name__=='__main__':run_table();run_full_guard()

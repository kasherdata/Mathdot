import numpy as np
rng=np.random.default_rng(405)
T=1.;S=2.;L=6*(T+S)/S**2
def f(q,T=T,S=S,bloom=0,cap=np.inf):
 t=np.clip((q-T)/S,0,1);a=np.maximum(bloom,t*t*(3-2*t))
 return np.minimum(cap,q*a)
for fam in ['binary','narrow','broad','half_floored']:
 rows=[];viol=0;passed=0;refused=0
 for i in range(800):
  # coverage p from random mip/phase, explicit dark uncovered fraction
  p=10**rng.uniform(-4,0);ex=10**rng.uniform(-1,1)
  base=10**rng.uniform(-.7,1.5)
  if fam=='binary':xs=np.array([base]);w=np.array([1.])
  elif fam=='narrow':xs=base*np.exp(rng.uniform(-.06,.06,64));w=rng.dirichlet(np.ones(64))
  else:xs=base*np.exp(rng.uniform(-1.5,1.5,64));w=rng.dirichlet(np.ones(64))
  q=ex*xs;mu=w@q;var=w@((q-mu)**2)
  b=.1 if fam=='half_floored' else 0.;cap=12. if fam=='half_floored' else np.inf
  exact=p*(w@f(q,bloom=b,cap=cap))
  naive=f(p*mu,bloom=b,cap=cap);cand=p*f(mu,bloom=b,cap=cap)
  # only no cap/no floor for primary Taylor theorem; exact if whole range below/above thresholds and no cap
  if b==0 and np.isinf(cap):
   bound=p*.5*L*var
   if q.max()<=T or q.min()>=T+S:bound=0.
   if abs(cand-exact)>bound+1e-10:viol+=1
   if bound<=.01*max(exact,1e-6):passed+=1
  else:
   # demonstrate unsafe reuse of bound across kink, do not claim valid
   bound=p*.5*L*var
   if abs(cand-exact)>bound+1e-10:viol+=1
   refused+=1
  rows.append([exact,naive,cand,bound])
 a=np.array(rows);active=a[:,0]>1e-7
 print(fam,'n',len(a),'active',active.sum(),'naive normalized L1',np.abs(a[:,1]-a[:,0]).sum()/max(1e-20,a[:,0].sum()),'cond mean norm L1',np.abs(a[:,2]-a[:,0]).sum()/max(1e-20,a[:,0].sum()),'zero naive w nonzero',np.count_nonzero(active&(a[:,1]==0)),'bound violations',viol,'certified at 1%',passed,'policy refusal',refused)
# targeted floor and clamp kink around q0, where symmetric tiny spread produces first-order error
for mode in ['floor','cap']:
 if mode=='floor':
  from scipy.optimize import brentq
  b=.1;cap=np.inf;u=brentq(lambda u:u*u*(3-2*u)-b,0,1);q0=T+S*u
 else:b=0.;cap=12.;q0=12.
 for h in [.0001,.001,.01]:
  exact=.5*(f(q0-h,bloom=b,cap=cap)+f(q0+h,bloom=b,cap=cap));cand=f(q0,bloom=b,cap=cap)
  print('negative',mode,'h',h,'error',abs(exact-cand),'invalid bound',.5*L*h*h)
# positive HDR packed storage audit (round-to-nearest, conceptual formats)
def ufloat(x,m):
 x=np.asarray(x);m=np.asarray(m);bias=15;emin=-14;emax=15
 minnorm=2.**emin;maxfinite=(2-2.**(-m))*2.**emax
 e=np.floor(np.log2(np.maximum(x,minnorm)));e=np.clip(e,emin,emax)
 step=2.**(e-m);return np.clip(np.round(x/step)*step,0,maxfinite)
q=10**rng.uniform(-9,4.8,(40000,1))*rng.uniform(0,1,(40000,3))
for name,a in [('half',q.astype(np.float16).astype(float)),('r11g11b10',ufloat(q,[6,6,5]))]:
 use=q.max(1)>1e-3;color=q/q.sum(1)[:,None];acol=a/np.maximum(a.sum(1)[:,None],1e-30)
 print(name,'all positive energy mean normalized L1',np.abs(a-q).sum()/q.sum(),'max relative energy above .001',np.max(abs(a.sum(1)[use]-q.sum(1)[use])/q.sum(1)[use]),'max chromaticity L1 above .001',np.max(np.abs(color-acol).sum(1)[use]),'lost positive channels',np.count_nonzero((q>0)&(a==0)))

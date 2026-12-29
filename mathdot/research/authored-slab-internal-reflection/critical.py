import math,random,numpy as np
from test import *
rng=random.Random(15755);tex=mktex()
counts={'tir':0,'cap':0,'valid':0,'group_win':0,'direct':0,'hybrid':0,'max_diff':0.,'max_energy_error':0.}
for i in range(240):
 eta=rng.uniform(.6,.99);c=math.sqrt((1-eta)*(1+eta));mu=c+(-1 if i%3==0 else 1)*10**rng.uniform(-8,-2)
 if mu<=0 or mu>=1:continue
 # Independent stable critical cosine calculation to identify TIR vs legal input.
 mt2=(mu-c)*(mu+c)/(eta*eta)
 F=fresnel(mu,eta)
 if mt2<=0:
  assert F is None
  counts['tir']+=1;continue
 assert F is not None
 for kind in ['transmit','reflect']:
  tau=0 if i%2 else 10**rng.uniform(-8,-4)
  W,Q,T,mt,R=params(mu,eta,tau,kind)
  if tau==0:
   _,_,tt,_,_=params(mu,eta,0,'transmit');_,_,tr,_,_=params(mu,eta,0,'reflect')
   counts['max_energy_error']=max(counts['max_energy_error'],max(abs(t+r+u-1) for t,r,u in zip(tt,R,tr)))
  N=[truncation(t,q,1e-5) for t,q in zip(T,Q)]
  if any(n is None or n>4096 for n in N):counts['cap']+=1;continue
  scale=10**rng.uniform(-6,-1);h=(scale*math.sqrt(1-mt*mt)/mt,scale*.3*math.sqrt(1-mt*mt)/mt)
  base=(rng.uniform(0,64),rng.uniform(0,64));a,d=direct(tex,base,h,W,Q,N);g,e=grouped(tex,base,h,W,Q,N)
  err=float(np.max(abs(a-g)));assert err<2e-10;counts['max_diff']=max(counts['max_diff'],err)
  counts['valid']+=1;counts['group_win']+=e<d;counts['direct']+=d;counts['hybrid']+=min(d,e)
print(counts)

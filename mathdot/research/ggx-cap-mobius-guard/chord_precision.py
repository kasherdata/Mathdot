import numpy as np
rng=np.random.default_rng(365)
n=120000
R=rng.normal(size=(n,3));R/=np.linalg.norm(R,axis=1)[:,None];T=rng.normal(size=(n,3));T-=R*np.sum(T*R,axis=1)[:,None];T/=np.linalg.norm(T,axis=1)[:,None]
rv=10**rng.uniform(-6,np.log10(np.pi/2),n);alpha=10**rng.uniform(-4,0,n)
d=np.clip(rv+rng.uniform(-3,3,n)*alpha,0,np.pi)
d[n//2:]=rng.uniform(0,np.pi,n//2)
B=R*np.cos(d)[:,None]+T*np.sin(d)[:,None];AO=np.sin(rv)**2
def norm(x,d):
 x=np.array(x,dtype=d);return x/np.sqrt(np.sum(x*x,axis=1,dtype=d))[:,None]
def chord(a,ao,B,R,dt):
 a=np.asarray(a,dtype=dt);ao=np.asarray(ao,dtype=dt);B=norm(B,dt);R=norm(R,dt);aa=a*a
 hd=dt(.5)*np.sum((B-R)**2,axis=1,dtype=dt);hp=dt(.5)*np.sum((B+R)**2,axis=1,dtype=dt)
 cv=np.sqrt(np.maximum(dt(0),dt(1)-ao));hv=ao/(dt(1)+cv)
 c=np.where(hd<=dt(1),dt(1)-hd,hp-dt(1))
 delta=hv-hd
 z=delta+aa*(c+cv);h=-delta+aa*(c+cv);x=dt(2)*a*np.sqrt(np.maximum(dt(0),hd*hp));W=np.hypot(z,x)
 tail=dt(2)*aa*ao/(W*(W+abs(h)));return np.where(h>=0,tail,dt(1)-tail)
def dotpath(a,ao,B,R):
 a=a.astype(np.float32);aa=a*a;ao=ao.astype(np.float32);B=norm(B,np.float32);R=norm(R,np.float32)
 c=np.clip(np.sum(B*R,axis=1,dtype=np.float32),-1,1);v=np.sqrt(np.maximum(0,1-ao))
 z=(c-v)+aa*(c+v);h=(v-c)+aa*(c+v);W=np.hypot(z,2*a*np.sqrt(np.maximum(0,(1-c)*(1+c))))
 tail=2*aa*np.maximum(0,(1-v)*(1+v))/(W*(W+abs(h)));return np.where(h>=0,tail,1-tail)
ref=chord(alpha,AO,B,R,np.float64)
rot=chord(alpha.astype(np.float32),AO.astype(np.float32),B.astype(np.float32),R.astype(np.float32),np.float64)
p=chord(alpha,AO,B,R,np.float32);q=dotpath(alpha,AO,B,R)
for name,x,y in [('chord original',p,ref),('chord represented',p,rot),('dot original',q,ref)]:
 e=abs(x-y);print(name,'max',e.max(),'mean',e.mean(),'p99',np.quantile(e,.99),'over .005',np.count_nonzero(e>.005),'nonfinite',np.count_nonzero(~np.isfinite(x)))
print('represented vector input difference max',abs(rot-ref).max(),'AO smallest',AO.min())

from routes import *

def spectral_env(d,lam,sharp=True):
 if d is None:return 0.
 # known analytic distant radiance, neutral except broad environment tint
 v1=norm(np.array([.3,.2,.93]));v2=norm(np.array([-.6,.45,-.66]));v3=norm(np.array([.65,-.2,.73]))
 sig=.035 if sharp else .18
 disks=sum(w*np.exp(-max(0,1-d@v)/(sig*sig)) for w,v in [(3,v1),(1.5,v2),(2,v3)])
 band=.45*(.5+.5*np.sin(10*d[0]+2*d[2])) if not sharp else .5*(np.sin(15*d[0]+2*d[2])>.1)
 return .08+.2*(d[2]*.5+.5)+band+disks
def absorb(lam):return 14+65*np.exp(-.5*((lam-.46)/.045)**2) # authored synthetic absorption in m^-1
def signal(z,lam,sharp=True):
 return z[5]*np.exp(-absorb(lam)*.02*z[2])*spectral_env(z[4],lam,sharp) if z[1] else 0.
def rgb(y,L):
 L=np.asarray(L);sens=np.exp(-.5*((L[:,None]-np.array([.61,.545,.455]))/np.array([.045,.038,.037]))**2)
 weights=np.ones(len(L));weights[[0,-1]]=.5
 return (weights[:,None]*sens*np.asarray(y)[:,None]).sum(0)/(weights[:,None]*sens).sum(0)
def compare():
 sh=SHAPES['cutgem'];N,b,*_=sh;wave=np.linspace(.4,.7,121);idx=(np.arange(7)*20,np.arange(13)*10,np.arange(31)*4)
 for sharp in [False,True]:
  stats=[];incomplete=0;changed=0
  for j in range(180):
   x,f,U,W,s=entry(sh);mat=sf11 if j%2 else bk7
   rays=[trace(N,b,x,f,U,W,s,n) for n in mat(wave)]
   if any(not z[1] for z in rays):incomplete+=1;continue
   if len(set(z[0] for z in rays))>1:changed+=1
   y=np.array([signal(z,l,sharp) for z,l in zip(rays,wave)]);ref=rgb(y,wave)
   m=rays[len(rays)//2];mono=rgb([signal(m,l,sharp) for l in wave],wave)
   rgb3=np.array([signal(trace(N,b,x,f,U,W,s,mat(l)),l,sharp) for l in [.61,.545,.455]])
   pred=[mono,rgb3]+[rgb(y[k],wave[k]) for k in idx]
   stats.append([np.linalg.norm(t-ref)/max(.05,np.linalg.norm(ref)) for t in pred])
  q=np.array(stats)
  print('sharp',sharp,'eligible complete',len(q),'incomplete held',incomplete,'route varying',changed,'mean errors mono RGB3 7 13 31',q.mean(0),'max',q.max(0))
if __name__=='__main__':compare()

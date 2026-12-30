import numpy as np
rng=np.random.default_rng(704)
N=64
xk=np.arange(N)/N
profiles={
 'sine':.085*np.sin(2*np.pi*xk),
 'ribbed':.07*np.sin(6*np.pi*xk)+.015*np.cos(2*np.pi*xk),
 'saw':.095*(2*xk-1),
 'double':.06*np.cos(2*np.pi*xk)-.025*np.cos(8*np.pi*xk),
 'pits':-.15*np.exp(-((xk-.32)/.065)**2)-.115*np.exp(-((xk-.78)/.11)**2),
 'ridge':.15*np.exp(-((xk-.30)/.06)**2)+.075*np.exp(-((xk-.68)/.10)**2),
 'flat':np.zeros(N)
}
def field(h,x):
 f=x*N;i=np.floor(f).astype(int);t=f-i
 a=h[i%N];b=h[(i+1)%N]
 return a+(b-a)*t,(b-a)*N
def horizon(h,x,side,seg=None,at_endpoint=False):
 # one-sided interior segment supplied when evaluating endpoint
 i=np.floor(x*N).astype(int) if seg is None else np.asarray(seg).astype(int)
 z,m=field(h,x)
 m=(h[(i+1)%N]-h[i%N])*N
 j=(i[:,None]+(np.arange(1,N+1) if side==1 else -np.arange(N))) 
 d=(j/N-x[:,None])*side
 z2=h[j%N];val=np.divide(z2-z[:,None],d,out=np.full_like(d,-np.inf),where=d>0)
 val=np.column_stack((np.zeros(len(x)),side*m,val))
 index=np.argmax(val,axis=1)
 # index 0 flat horizontal, index1 tangent; others relative periodic blockers
 return val.max(axis=1),index,j
def ray(h,x,L):
 # independent forward segment intersection via slope and intercept at each interval,
 # evaluate sign at endpoints of each interval; a strict obstruction anywhere blocks.
 i=np.floor(x*N).astype(int);z,m=field(h,x)
 dxy=L[:,0];dz=L[:,2]
 # broadcast query-specific light arrays
 obs=np.zeros((len(x),len(L)),dtype=bool)
 for k in range(1,N+1):
  j=i[:,None]+np.where(dxy[None,:]>=0,k,1-k);dx=j/N-x[:,None]
  # cross multiply by |Lx|; no division
  signed=(h[j%N]-z[:,None])*np.abs(dxy)[None,:]-dz[None,:]*np.abs(dx)
  obs|=signed>1e-13
 return ~(obs| (dz[None,:]<0))
def lights(M):
 az=rng.uniform(0,2*np.pi,M);el=rng.uniform(.002,np.pi/2-.002,M)
 return np.column_stack((np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el))),az,el
def approx(h,x,L,az,el):
 z,m=field(h,x);s=np.sqrt(1+m*m);ns=np.column_stack((-m/s,np.zeros(len(x)),1/s));nl=np.maximum(0,ns@L.T)
 p,_,_=horizon(h,x,1);n,_,_=horizon(h,x,-1);lx=L[:,0];lz=L[:,2]
 v=lz[None,:]>=p[:,None]*np.maximum(lx,0)[None,:]+n[:,None]*np.maximum(-lx,0)[None,:]
 ref=ray(h,x,L);diff=np.count_nonzero(v!=ref)
 G=np.clip(lz[None,:]/np.maximum(1e-30,nl*ns[:,2,None]),0,1);chi=nl*(-G**3+G**2+G)
 a2=np.minimum(1,.125*m*m)
 este=nl*(2/(1+np.sqrt(1+a2[:,None]*(1-lz*lz)/np.maximum(lz*lz,1e-30))))
 out=[nl,chi,este]
 for K in (4,8,16):
  a=np.arange(K)*2*np.pi/K; c=np.cos(a)
  ha=np.arctan(p[:,None]*np.maximum(c,0)+n[:,None]*np.maximum(-c,0))
  f=az*K/(2*np.pi);j=np.floor(f).astype(int);w=f-j
  hv=ha[:,j]*(1-w)+ha[:,(j+1)%K]*w
  out.append(nl*(el>=hv))
 rr=nl*ref
 e=[np.mean(np.abs(o-rr)) for o in out]
 # hard visibility classification of conventional angular bins
 vh=[np.count_nonzero((o>0)!=(rr>0)) for o in out]
 return diff,e,vh,rr,nl,p,n
allres=[]
for name,h in profiles.items():
 x=(np.arange(512)+rng.uniform(.1,.9,512))/512;L,az,el=lights(340)
 d,e,v,rr,nl,p,n=approx(h,x,L,az,el)
 print(name,'n',rr.size,'mismatch',d,'meanabs',np.round(e,6),'lit-class mismatch',v,'native false bright flux',np.mean(nl-rr))
 allres.append([d,*e])
# interval certificate: monotonic signs within physical profile cell, same-active blocker implies exact across entire cell
ncase=0;bad=0;cert=0;exactbad=0;fpbad=0;unresolved=0;interpwrong=0
for name,h in profiles.items():
 for k in range(N):
  t=np.r_[0,np.linspace(.001,.999,257),1.]
  x=(k+t)/N;seg=np.full(len(x),k,int)
  L,az,el=lights(72);lx=L[:,0];lz=L[:,2]
  vals=[];lims=[];linear=[]
  for side in [1,-1]:
   p,idx,j=horizon(h,x,side,seg=seg,at_endpoint=True)
   ncase+=len(x)-2
   lo=min(p[0],p[-1]);hi=max(p[0],p[-1])
   bad+=np.count_nonzero((p[1:-1]<lo-1e-11)|(p[1:-1]>hi+1e-11))
   if idx[0]==idx[-1]:
    cert+=len(x)-2
    if idx[0]<2:got=np.full(len(x)-2,p[0])
    else:
     node=j[0,idx[0]-2];zz,_=field(h,x[1:-1]);got=(h[node%N]-zz)/((node/N-x[1:-1])*side)
    exactbad+=np.count_nonzero(np.abs(got-p[1:-1])>1e-11)
   # directed half rounding: use nextafter if ordinary round goes inward
   loh=np.float16(lo);hih=np.float16(hi)
   if float(loh)>lo:loh=np.nextafter(loh,np.float16(-np.inf))
   if float(hih)<hi:hih=np.nextafter(hih,np.float16(np.inf))
   vals.append(p[1:-1]);lims.append((float(loh),float(hih)))
   linear.append(p[0]*(1-t[1:-1])+p[-1]*t[1:-1])
  threshold=vals[0][:,None]*np.maximum(lx,0)+vals[1][:,None]*np.maximum(-lx,0)
  lower=lims[0][0]*np.maximum(lx,0)+lims[1][0]*np.maximum(-lx,0)
  upper=lims[0][1]*np.maximum(lx,0)+lims[1][1]*np.maximum(-lx,0)
  # margin includes FP32 eventual compute error; here FP64 sampled metadata
  surelit=lz>=upper+1e-6;suredark=lz<lower-1e-6
  actual=lz>=threshold
  fpbad+=np.count_nonzero((surelit&~actual)|(suredark&actual))
  unresolved+=np.count_nonzero(~(surelit|suredark))*len(threshold)
  naive=lz>=linear[0][:,None]*np.maximum(lx,0)+linear[1][:,None]*np.maximum(-lx,0)
  interpwrong+=np.count_nonzero(naive!=actual)
 print('interval through',name,'inside samples',ncase,'bad',bad,'same-active',cert,'same-active bad',exactbad,'bounds false',fpbad,'unresolved',unresolved,'endpoint linear wrong',interpwrong)
print('TOTAL',np.array(allres).mean(0))

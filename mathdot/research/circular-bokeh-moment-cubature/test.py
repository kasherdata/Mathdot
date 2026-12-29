import numpy as np, json
from scipy.special import j1
from numpy.polynomial.legendre import leggauss
rng=np.random.default_rng(791025)
G=2.39996323
def current(R,s,maximum):
    p=[[0.,0.]]; r=s; a=0.
    while r<maximum:
        p.append([r*np.cos(a),r*np.sin(a)]);r+=s/r;a+=G
    return np.array(p)
def golden(N,R):
    i=np.arange(N);r=R*np.sqrt((i+.5)/N);a=i*G
    return np.column_stack([r*np.cos(a),r*np.sin(a)])
def bits(i):
    return sum(((i>>j)&1)*2.**(-j-1) for j in range(24))
def hammersley(N,R):
    i=np.arange(N);r=R*np.sqrt((i+.5)/N);a=2*np.pi*np.array([bits(int(k)) for k in i])
    return np.column_stack([r*np.cos(a),r*np.sin(a)])
def balanced(N,R):
    if N==1:return np.zeros((1,2))
    if N==2:return np.array([[R/np.sqrt(2),0],[-R/np.sqrt(2),0]])
    m=[4]*(N//4)
    if not m:m=[N]
    else:m[-1]+=N%4
    k=0; ps=[]
    for j,n in enumerate(m):
        r=R*np.sqrt((k+n/2)/N);a=j*G+np.arange(n)*2*np.pi/n
        ps.extend(zip(r*np.cos(a),r*np.sin(a)));k+=n
    return np.array(ps)
def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)
def weights(p,R):
    w=np.zeros(len(p));w[0]=1
    for i,r in enumerate(np.linalg.norm(p[1:],axis=1),1):
        m=smooth(R-r+.5);w*=1-m/(i+1);w[i]=m/(i+1)
    return w
def moments(p,w,R):
    x,y=(p/R).T
    return np.array([w@x,w@y,w@(x*x)-.25,w@(x*y),w@(y*y)-.25])
def percent(a):
    a=np.asarray(a);return dict(mean=float(a.mean()),p95=float(np.quantile(a,.95)),max=float(a.max()))
# exact uniform disk average of cosine and polynomial. Independent dense quadrature for other tests.
t,ww=leggauss(64);r=np.sqrt((t+1)/2)
a=np.arange(256)*2*np.pi/256
ref=np.stack([np.outer(r,np.cos(a)),np.outer(r,np.sin(a))],axis=-1).reshape(-1,2)
rw=np.repeat(ww/2/256,256)
fams=['linear','quadratic','low_sine','high_sine','edge','spot']
results={f:{} for f in fams}; geometry={}; occlusion={}; occlusion_variable={}; eligible={f:{} for f in fams}
for R in [2,4,8,16,32]:
 for s in [8,4,1,.5]:
    p=current(R,s,32);w=weights(p,R)
    N=len(p); K=int(np.count_nonzero(w>1e-14))
    # equal total reads including zero-weight taps; additionally same number of useful reads, avoiding inflated advantage
    methods={'current':(p,w)}
    for n,lab in [(N,'full'),(K,'effective')]:
        for name,fun in [('golden',golden),('hammersley',hammersley),('rings',balanced)]:
            methods[name+'_'+lab]=(fun(n,R),np.ones(n)/n)
    geometry[str(R)+','+str(s)]={'N':N,'K':K,'moments':{name:float(np.max(np.abs(moments(pp,wt,R)))) for name,(pp,wt) in methods.items()}}
    for trial in range(48):
      theta=rng.uniform(0,2*np.pi);d=np.array([np.cos(theta),np.sin(theta)])
      phase=rng.uniform(0,2*np.pi);bias=rng.uniform(-1.1,1.1)
      cen=rng.uniform(-1,1,size=2);sigma=rng.uniform(.025,.16)
      qlow=rng.uniform(.2,2.5);qhigh=rng.uniform(5,25)
      def evaluate(P):
        u=P@d
        return np.stack([.5+.3*u,.5+.3*u*u,.5+.5*np.cos(qlow*u+phase),.5+.5*np.cos(qhigh*u+phase),(u>bias).astype(float),np.exp(-np.sum((P-cen)**2,axis=1)/(2*sigma*sigma))])
      # exact circular-segment edge area
      b=np.clip(bias,-1,1);edge=(np.arccos(b)-b*np.sqrt(1-b*b))/np.pi
      truth=np.array([.5,.575,.5+np.cos(phase)*j1(qlow)/qlow,.5+np.cos(phase)*j1(qhigh)/qhigh,edge,evaluate(ref)[-1]@rw])
      for name,(pp,wt) in methods.items():
        err=abs(evaluate(pp/R)@wt-truth)
        for f,v in zip(fams,err):
            results[f].setdefault(name,[]).append(float(v))
            if K>=3:eligible[f].setdefault(name,[]).append(float(v))
    # two opaque layers: foreground disk-edge and textured constant background. True aperture samples foreground first.
    for trial in range(32):
      d=np.array([np.cos(trial*.73),np.sin(trial*.73)])
      edge=rng.uniform(-R,R);F=-R;B=R
      # foreground occupies pinhole half plane dot(P,d)>edge. color of hidden background arbitrary.
      targetForeground=0>edge; init=F if targetForeground else B
      a=(ref*F)@d>edge
      true=(a*.9+(~a)*.15)@rw
      co=np.where(p@d>edge,F,B); vals=np.where(co==F,.9,.15)
      mean=vals[0]; num=1
      for j,rr in enumerate(np.linalg.norm(p[1:],axis=1),1):
          sample=abs(co[j])
          if co[j]>init:sample=min(sample,abs(init)*2)
          m=smooth(sample-rr+.5);num+=1;mean+=m*(vals[j]-mean)/num
      ww2=np.ones(len(p));ww2[1:]=smooth(np.abs(co[1:])-np.linalg.norm(p[1:],axis=1)+.5)
      normmean=vals@ww2/ww2.sum()
      naive=(balanced(len(p),R)@d>edge).mean()*.75+.15
      for name,v in [('current',mean),('normalized',normmean),('uniform_ring',naive)]:
          occlusion.setdefault(name,[]).append(abs(v-true))
    for trial in range(32):
      d=np.array([np.cos(trial*.73),np.sin(trial*.73)])
      edge=rng.uniform(-R,R);F=-R*rng.uniform(.1,1);B=R*rng.uniform(.1,1)
      init=F if 0>edge else B
      a=(ref*F)@d>edge
      true=(a*.9+(~a)*.15)@rw
      co=np.where(p@d>edge,F,B); vals=np.where(co==F,.9,.15)
      mean=vals[0]; num=1
      for j,rr in enumerate(np.linalg.norm(p[1:],axis=1),1):
          sample=abs(co[j])
          if co[j]>init:sample=min(sample,abs(init)*2)
          m=smooth(sample-rr+.5);num+=1;mean+=m*(vals[j]-mean)/num
      ww2=np.ones(len(p));ss=np.where(co[1:]>init,np.minimum(abs(co[1:]),abs(init)*2),abs(co[1:]))
      ww2[1:]=smooth(ss-np.linalg.norm(p[1:],axis=1)+.5)
      naive=(balanced(len(p),abs(init))@d>edge).mean()*.75+.15
      for name,v in [('current',mean),('normalized',vals@ww2/ww2.sum()),('uniform_ring',naive)]:
          occlusion_variable.setdefault(name,[]).append(abs(v-true))
out={'eligible':{f:{m:percent(a) for m,a in ms.items()} for f,ms in eligible.items()},'eligible_count':len(eligible['linear']['current']),'occlusion_variable_abs_coc':{m:percent(a) for m,a in occlusion_variable.items()},'geometry':geometry,'cases_per_family':20*48,'error':{f:{m:percent(a) for m,a in ms.items()} for f,ms in results.items()},'occlusion_equal_abs_coc':{m:percent(a) for m,a in occlusion.items()}}
# Explicit non-identifiability: center foreground, edge at -R/2; background color hidden on foreground side can differ between worlds
# At aperture x positive, fore ray shifts left, becomes background; background ray shifts right into region hidden in pinhole.
# set foreground 0.9, visible background .15. worlds background hidden halfplane .15 vs .85.
R=1;edge=-.5
a=(ref[:,0]*-R)>edge
bg_hidden=(ref[:,0]*R)>edge
out['hidden_background_reference_delta']=float((~a*bg_hidden)@rw*.7)
# Actual compute half-res geometry: half pixel stores source center at even full index.
# For a target full-resolution parity h, half-grid neighbors have offsets [-2,0] or [-1,+1],
# interpolation weight 1/4 on previous or next, 3/4 on near. Linear source sampler.
half={f:{} for f in ['low_sine','high_sine','edge','spot']}
for R in [4,8,16,32]:
 for sc in [8,4,1,.5]:
    p=current(R,sc,32); w=weights(p,R); N=len(p);K=int(np.count_nonzero(w>1e-14))
    if K<3:continue
    methods={'current':(p,w),'golden_full':(golden(N,R),np.ones(N)/N),'rings_full':(balanced(N,R),np.ones(N)/N),'golden_effective':(golden(K,R),np.ones(K)/K),'rings_effective':(balanced(K,R),np.ones(K)/K)}
    for trial in range(20):
      theta=rng.uniform(0,2*np.pi);d=np.array([np.cos(theta),np.sin(theta)])
      phase=rng.uniform(0,2*np.pi);bias=rng.uniform(-1,1);cen=rng.uniform(-.8,.8,2);sigma=rng.uniform(.04,.18)
      q=[rng.uniform(.2,2.5),rng.uniform(5,min(25,np.pi*R))]
      def tex(P):
         P=P/R; u=P@d
         return np.stack([.5+.5*np.cos(q[0]*u+phase),.5+.5*np.cos(q[1]*u+phase),(u>bias).astype(float),np.exp(-np.sum((P-cen)**2,axis=1)/(2*sigma*sigma))])
      def linear(P):
         k=np.floor(P); t=P-k
         res=np.zeros((4,len(P)))
         for i in [0,1]:
          for j in [0,1]:
           res+=tex(k+[i,j])*(t[:,0] if i else 1-t[:,0])*(t[:,1] if j else 1-t[:,1])
         return res
      # Reference same pinhole sampled texture's disk reconstruction at full pixel center.
      truth=linear(ref*R)@rw
      for name,(pp,wt) in methods.items():
       for parity in [(0,0),(1,0),(0,1),(1,1)]:
        acc=np.zeros(4)
        for i in [0,1]:
         for j in [0,1]:
          # nearest half index relative to target is 0 or -1; neighbor -2 or +1.
          off=np.array([(-2 if i else 0) if parity[0]==0 else (1 if i else -1),(-2 if j else 0) if parity[1]==0 else (1 if j else -1)])
          acc+=linear(pp+off)@wt*(.25 if i else .75)*(.25 if j else .75)
        for f,v in zip(half,abs(acc-truth)):half[f].setdefault(name,[]).append(float(v))
out['linear_sampler_half_composite']={f:{m:percent(a) for m,a in ms.items()} for f,ms in half.items()}
out['linear_sampler_half_composite_count']=len(half['low_sine']['current'])
print(json.dumps(out,indent=2))
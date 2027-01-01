import numpy as np,math,heapq,itertools,collections,time
E=2e-10; OBJ=2e-7; WIDTH=2e-8; MAXN=12000
def point(u):return np.array([math.cos(u[0]),math.sin(u[0]),u[1]])
def wall_margin(u,W):return min((float(n@point(u)-b) for n,b in W),default=math.inf)
def valid(u,B,L,W,strict=True):
 a,c,z0,z1=B;t,z=u
 if not (a<=t<=c and z0<=z<=z1 and t*t+z*z<=L*L+1e-14):return False
 return wall_margin(u,W)>=(E if strict else -E)
def score(u,q):p=point(u)-q;return float(p@p)
def max_trig(x,y,a,b):
 A=math.hypot(x,y)
 if A==0:return 0.
 phi=math.atan2(y,x);m=max(x*math.cos(a)+y*math.sin(a),x*math.cos(b)+y*math.sin(b))
 k=math.ceil((a-phi)/(2*math.pi))
 if a<=phi+2*math.pi*k<=b:m=A
 return m+E*(1+A)
def z_bounds(t,B,L,W,strict=True):
 _,_,zlo,zhi=B
 if abs(t)>L:return None
 m=math.sqrt(max(0.,L*L-t*t));lo=max(zlo,-m);hi=min(zhi,m)
 for n,b in W:
  a=n[0]*math.cos(t)+n[1]*math.sin(t);rhs=b+(4*E if strict else 0)-a
  if n[2]==0:
   if rhs>0:return None
  elif n[2]>0:lo=max(lo,rhs/n[2])
  else:hi=min(hi,rhs/n[2])
 if lo>hi:return None
 return lo,hi
def optimistic(a,b,B,L,W,q):
 _,_,zlo,zhi=B;m0=0. if a<=0<=b else min(abs(a),abs(b));m=math.sqrt(max(0.,L*L-m0*m0));lo=max(zlo,-m-E);hi=min(zhi,m+E)
 for n,w in W:
  xy=max_trig(n[0],n[1],a,b);rhs=w-E-xy
  if abs(n[2])<1e-12:
   if rhs>abs(n[2])*max(abs(lo),abs(hi))+E:return None
  elif n[2]>0:lo=max(lo,rhs/n[2]-E)
  else:hi=min(hi,rhs/n[2]+E)
  if lo>hi+E:return None
 if lo>hi:return 0.
 zdist=max(lo-q[2],q[2]-hi,0.)
 radial=max(0.,1+q[0]*q[0]+q[1]*q[1]-2*max_trig(q[0],q[1],a,b))
 return max(0.,radial+zdist*zdist-E*(1+float(q@q)))
def oracle(q,B,L,W):
 a,b,zlo,zhi=B;a=max(a,-L);b=min(b,L)
 if a>b+E:return dict(status='infeasible_bound',nodes=0)
 if a>b:return dict(status='unresolved',nodes=0)
 best=math.inf;u=None
 def consider(t):
  nonlocal best,u
  zb=z_bounds(t,B,L,W)
  if zb is None:return
  cand=np.array([t,np.clip(q[2],zb[0],zb[1])]);v=score(cand,q)
  if valid(cand,B,L,W) and v<best:best=v;u=cand
 for t in np.linspace(a,b,65):consider(float(t))
 lb=optimistic(a,b,B,L,W,q)
 if lb is None:return dict(status='infeasible_bound',nodes=1)
 heap=[(lb,a,b)];nodes=0;unresolved=[]
 while heap and nodes<MAXN:
  lb,a,b=heapq.heappop(heap)
  if math.isfinite(best) and lb>=best-OBJ:continue
  nodes+=1;m=(a+b)/2;consider(m)
  if b-a<WIDTH:
   unresolved.append(lb);continue
  for x,y in ((a,m),(m,b)):
   k=optimistic(x,y,B,L,W,q)
   if k is not None and (not math.isfinite(best) or k<best-OBJ):heapq.heappush(heap,(k,x,y))
 remaining=[x[0] for x in heap]+unresolved
 if u is None:return dict(status='infeasible_bound' if not remaining else 'unresolved',nodes=nodes)
 lb=min([best-OBJ]+remaining);gap=max(0.,best-lb)
 return dict(status='verified_candidate' if gap<=OBJ*1.001 else 'feasible_optimum_unresolved',u=u,score=best,gap=gap,nodes=nodes)
def chart_clamp(q,B,L):
 a,b,c,d=B;theta=math.atan2(q[1],q[0])
 candidates=[a,b]+[theta+2*math.pi*k for k in (-1,0,1) if a<=theta+2*math.pi*k<=b]
 t=min(candidates,key=lambda u:-q[0]*math.cos(u)-q[1]*math.sin(u));z=float(np.clip(q[2],c,d));v=np.array([t,z]);m=np.linalg.norm(v)
 if m>L:v*=L/m
 return v
def seq(q,B,L,W,steps):
 u=chart_clamp(q,B,L);p=point(u)
 for _ in range(steps):
  for n,b in W:
   depth=b+8*E-n@p
   if depth>0:p=p+depth*n/(n@n)
  u=chart_clamp(p,B,L);p=point(u)
 return u
def active2(target,A,L):
 best=math.inf;u=None
 def take(p):
  nonlocal best,u
  if p@p>L*L+1e-12 or any(a@p<b-1e-12 for a,b in A):return
  d=p-target;v=d@d
  if v<best:best=v;u=p.copy()
 take(target);m=np.linalg.norm(target)
 if m>L:take(target*(L/m))
 for a,b in A:
  den=a@a
  if den<1e-24:continue
  take(target+a*(b-a@target)/den);base=a*b/den;delta=L*L-base@base
  if delta>=0:
   per=np.array([-a[1],a[0]])/math.sqrt(den)*math.sqrt(delta)
   take(base+per);take(base-per)
 for (a,b),(c,d) in itertools.combinations(A,2):
  det=a[0]*c[1]-a[1]*c[0]
  if abs(det)<1e-12:continue
  take(np.array([(b*c[1]-a[1]*d)/det,(a[0]*d-b*c[0])/det]))
 return u
def local(q,B,L,W):
 a,b,c,d=B;u=chart_clamp(q,B,L);target=u.copy()
 for _ in range(16):
  if valid(u,B,L,W):return u
  t,z=u;p=point(u);tangent=np.array([-math.sin(t),math.cos(t),0.]);A=[]
  for n,w in W:
   g=np.array([n@tangent,n[2]]);A.append((g,w+8*E-n@p+g@u))
  nxt=None
  for trust in (.35,.7,1.4,3.):
   box=[(np.array([1.,0.]),max(a,t-trust)),(np.array([-1.,0.]),-min(b,t+trust)),(np.array([0.,1.]),max(c,z-trust)),(np.array([0.,-1.]),-min(d,z+trust))]
   nxt=active2(target,A+box,L)
   if nxt is not None:break
  if nxt is None or np.linalg.norm(nxt-u)<1e-13:break
  u=nxt
 return u
rng=np.random.default_rng(20270101);counts=collections.Counter();errors=collections.defaultdict(list);nodes=[];gaps=[];worst=collections.defaultdict(float);start=time.perf_counter()
for k in range(180):
 B=(-rng.uniform(.2,1.25),rng.uniform(.2,1.25),-rng.uniform(.2,1.25),rng.uniform(.2,1.25));L=rng.uniform(.3,1.4)
 u=np.array([rng.uniform(.8*B[0],.8*B[1]),rng.uniform(.8*B[2],.8*B[3])]);m=np.linalg.norm(u)
 if m>.7*L:u*=.7*L/m
 W=[]
 for j in range(rng.integers(1,5)):
  n=rng.normal(size=3);n/=np.linalg.norm(n);W.append((n,float(n@point(u)-rng.uniform(.007,.22))))
 q=rng.uniform(-1.8,1.8,3)
 assert valid(u,B,L,W)
 o=oracle(q,B,L,W);counts['oracle_'+o['status']]+=1;nodes.append(o['nodes'])
 if 'u' in o:
  assert valid(o['u'],B,L,W);gaps.append(o['gap'])
 for name,v in [('seq1',seq(q,B,L,W,1)),('seq16',seq(q,B,L,W,16)),('local16',local(q,B,L,W))]:
  margin=wall_margin(v,W);worst[name]=max(worst[name],max(0.,-margin))
  label='verified' if valid(v,B,L,W) else ('violated' if not valid(v,B,L,W,False) else 'near_boundary')
  counts[name+'_'+label]+=1
  if label=='verified' and 'u' in o:errors[name].append(score(v,q)-o['score'])
print('RANDOM seed=20270101 n=180',dict(counts),'nodes median/max',float(np.median(nodes)),max(nodes),'max oracle gap',max(gaps,default=None),'sec',time.perf_counter()-start)
for name,v in errors.items():print(name,'verified objective excess median/max/min',float(np.median(v)),max(v),min(v),'worst wall violation',worst[name])
for name,B,L,W,q in [('joint_wall',(-1.2,1.2,-1,1),2.,[(np.array([1.,0,0]),.9)],np.array([.9,1.2,0.])),('infeasible_arc',(-math.pi/6,math.pi/6,-1,1),1.2,[(np.array([0.,1,0]),.75)],np.array([0.,1.,0.])),('tangent_only',(-math.pi/6,math.pi/6,-1,1),1.2,[(np.array([0.,1,0]),.5)],np.array([0.,1.,0.])),('near_tangent',(-math.pi/6,math.pi/6,-1,1),1.2,[(np.array([0.,1,0]),.5-1e-11)],np.array([0.,1.,0.])),('arc_vs_chord',(-1.4,1.4,-1,1),1.,[],np.array([.1,1.,0.]))]:
 o=oracle(q,B,L,W);print(name,{k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in o.items()},'seq16',seq(q,B,L,W,16).tolist(),'local16',local(q,B,L,W).tolist())

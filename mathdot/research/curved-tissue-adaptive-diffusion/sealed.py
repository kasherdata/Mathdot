from normal import *
def uphalf(x):
 a=x.astype(np.float16);return np.where(a.astype(float)<x,np.nextafter(a,np.float16(np.inf)),a).astype(float)
def up32(x):
 a=x.astype(np.float32);return np.where(a.astype(float)<x,np.nextafter(a,np.float32(np.inf)),a).astype(float)
def seal(rows,nodes,p,rs,cap_arg=None):
 # Packed mass normalized per row, decoded normalized mass rescales by represented row sum.
 # Nonnegative coefficient matrix column cap ensures total escaping modeled energy <= input.
 rs32=rs.astype(np.float32).astype(float);A=np.zeros((len(rows),p['source_M'],3));out=[]
 for i,(sel,mass,dev) in enumerate(rows):
  q=(mass/np.maximum(rs32[i],1e-30)).astype(np.float16).astype(float);q=q/np.maximum(q.sum(0),1e-30)*rs32[i];devup=uphalf(dev/np.maximum(rs32[i],1e-30))*rs32[i]
  quant=up32(np.sum(abs(q-mass),axis=0))
  for j,k in enumerate(sel):
   ind,ch,w=nodes[k];A[i,ind]=q[j]*w[:,None]
  out.append((sel,q,devup,quant))
 cap=(np.asarray(p['source'].sum(0)).ravel())[:,None] if cap_arg is None else cap_arg;ex=A.sum(0);scale=np.minimum(1,cap/np.maximum(ex,1e-30))
 # round scale downward in F32. Preserve physical energy within exact decoded arithmetic.
 sf=scale.astype(np.float32);sf=np.where(sf>scale,np.nextafter(sf,np.float32(-np.inf)),sf).astype(float)
 # row total removed mass upper, using nonnegative cap correction.
 loss=up32(np.einsum('ijc,jc->ic',A,1-sf))
 print('energy cap max ratio before',np.max(ex/cap,axis=0),'num excess',np.count_nonzero(ex>cap+1e-10),'after',np.max((A*sf[None,:,:]).sum(0)/cap,axis=0),'max relative row mass loss',np.max(loss/np.maximum(rs,1e-30)),flush=True)
 return out,sf,loss
def seal_eval(out,nodes,L,sf,loss):
 avg=np.array([(L[ind]*w[:,None]).sum(0) for ind,ch,w in nodes]);act=np.array([((L*sf)[ind]*w[:,None]).sum(0) for ind,ch,w in nodes]);ra=np.array([np.ptp(L[ind],axis=0) for ind,ch,w in nodes])
 mx=np.max(L,axis=0);y=[];b=[]
 for i,(sel,q,devup,quant) in enumerate(out):
  y.append(np.sum(q*act[sel],axis=0));b.append(np.sum(devup*ra[sel],axis=0)+(quant+loss[i])*mx)
 return np.array(y),np.array(b)
def adaptive(K,nodes,mass,dev,L,tol,max_rows):
 # Fixed offline tree at .025, store every ancestor of selected leaves.
 # Runtime greedy refinement is a work lower bound/proof of concept; actual priority overhead not assessed.
 ra=np.array([np.ptp(L[ind],axis=0) for ind,ch,w in nodes]);mx=np.maximum(1e-20,L.max(0));rs=mass[:,0]
 avg=np.array([(L[ind]*w[:,None]).sum(0) for ind,ch,w in nodes]);out=[];bound=[];sizes=[];stored=[]
 for i,(leaves,_,_) in enumerate(max_rows):
  allowed=set(leaves.tolist());keep=set()
  def visit(j):
   keep.add(j)
   if j not in allowed:
    for k in nodes[j][1]:visit(k)
  visit(0);stored.append(len(keep))
  D=dev[i]*ra;cur={0};tot=D[0].copy();heap=[(-np.max(tot/np.maximum(rs[i]*mx,1e-30)),0)]
  while np.any(tot>tol*rs[i]*mx+1e-15):
   if not heap:break
   _,j=heapq.heappop(heap)
   if j in allowed:continue
   cur.remove(j);tot-=D[j]
   for k in nodes[j][1]:
    cur.add(k);tot+=D[k]
    if k not in allowed:heapq.heappush(heap,(-np.max(D[k]/np.maximum(rs[i]*mx,1e-30)),k))
  sel=np.array(sorted(cur));out.append(np.sum(mass[i,sel]*avg[sel],axis=0));bound.append(tot);sizes.append(len(sel))
 return np.array(out),np.array(bound),np.array(sizes),np.array(stored)
def validate():
 sc=domain('ear',.4);p=normal_ports(sc,2);K=response_norm(sc,p);nodes=normtree(p);mass,dev=stat_tree(K,nodes);rs=K.sum(2).T;rows,st=compressnorm(K,nodes,mass,dev,.025)
 out,sf,loss=seal(rows,nodes,p,rs)
 rng=np.random.default_rng(226)
 for i in range(50):
  L=rng.random((p['source_M'],3))**(1+i%4);D=np.einsum('cij,jc->ic',K,L);v,b=seal_eval(out,nodes,L,sf,loss)
  if i==0:maxer=0;viol=0
  maxer=max(maxer,err(v,D));viol+=np.count_nonzero(abs(v-D)>b+1e-10)
 print('sealed randomized',viol,'worst rel L2',maxer,flush=True)
 for case in ['front','back','rim','pattern','white']:
  L,q,I=groupednorm(sc,p,case);u,it=full(sc,q);ref=projected(sc,p,u);D=np.einsum('cij,jc->ic',K,L)
  # intra-port source grouping error envelope: per face deviation from group average
  d=np.zeros_like(L);np.maximum.at(d,p['source_inv'],abs(I-L[p['source_inv']]))
  v,b=seal_eval(out,nodes,L,sf,loss);vd,bd=seal_eval(out,nodes,d,sf,loss);total=b+vd+bd
  print('total certificate',case,'actual rel L2',err(v,ref),'group error',err(D,ref),'max bound relative row',np.max(total/rs),'violations',np.count_nonzero(abs(v-ref)>total+1e-9),'admitted output rows at absolute .025 row response',np.count_nonzero(np.all(total<=.025*rs+1e-10,axis=1)),flush=True)
  for tol in [.005,.01,.025]:
   va,ba,sizes,stored=adaptive(K,nodes,mass,dev,L,tol,rows);bad=np.count_nonzero(np.any(ba>tol*rs*np.maximum(1e-20,L.max(0))+1e-10,axis=1))
   print('adaptive',case,tol,'groups mean max',sizes.mean(),sizes.max(),'stored hierarchy mean max',stored.mean(),stored.max(),'refusals',bad,'comp rel L2',err(va,D),'viol',np.count_nonzero(abs(va-D)>ba+1e-10),flush=True)
if __name__=='__main__':validate()

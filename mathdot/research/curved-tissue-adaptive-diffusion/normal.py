from response import *
def normal_ports(sc,step=2):
 p=ports(sc,step);l=sc['loc'][sc['pi']];orientation=sc['p'][:,1]*2+(sc['p'][:,2]>0)
 # source orientation, side, x, y tuple. Whole-cell face areas as averaging weights.
 coords=np.c_[orientation,sc['side'],l[:,0]//step,l[:,1]//step]
 uniq,inv=np.unique(coords,axis=0,return_inverse=True);M=len(uniq);rows=sc['pi'];source=sparse.coo_matrix((np.full(len(rows),sc['h']**2),(rows,inv)),shape=(sc['N'],M)).tocsc()
 p['source']=source;p['source_ij']=uniq;p['source_inv']=inv;p['source_M']=M;p['source_count']=np.bincount(inv,minlength=M);return p
def response_norm(sc,p):
 M=p['source_M'];K=np.empty((3,p['M'],M));start=time.time()
 for ch in range(3):
  lu=splu(sc['As'][ch].tocsc());t=time.time()
  for k in range(0,M,32):
   A=lu.solve(p['source'][:,k:k+32].toarray());K[ch,:,k:k+32]=p['out'][ch]@A
  print('normal response output/input',p['M'],M,'ch',ch,'time total',time.time()-start,'min',K[ch].min(),'maximum column ratio',(K[ch].sum(0)/np.asarray(p['source'].sum(0)).ravel()).max(),flush=True)
 return K
def normtree(p):
 ij=p['source_ij'];nodes=[]
 def rec(ind):
  i=len(nodes);nodes.append(None)
  if len(ind)==1:children=[]
  else:
   mn=ij[ind].min(0);mx=ij[ind].max(0);span=mx-mn
   if span[0]:
    g=ij[ind,0];children=[rec(ind[g==k]) for k in np.unique(g)]
   elif span[1]:
    g=ij[ind,1];children=[rec(ind[g==k]) for k in np.unique(g)]
   else:
    x=ij[ind,2]>=((mn[2]+mx[2]+1)//2);y=ij[ind,3]>=((mn[3]+mx[3]+1)//2);gid=2*x+y;children=[rec(ind[gid==k]) for k in np.unique(gid)]
  w=p['source_count'][ind].astype(float);w/=w.sum();nodes[i]=(ind,children,w);return i
 rec(np.arange(p['source_M']));return nodes
def stat_tree(K,nodes):
 M=K.shape[1];mass=np.empty((M,len(nodes),3));dev=np.empty_like(mass)
 for k,(ind,ch,w) in enumerate(nodes):
  a=K[:,:,ind].transpose(1,2,0);m=a.sum(1);mass[:,k]=m;dev[:,k]=np.sum(abs(a-m[:,None,:]*w[None,:,None]),axis=1)/2
 return mass,dev
def compressnorm(K,nodes,mass,dev,tol):
 rows=[];stats=[]
 for i in range(K.shape[1]):
  row=mass[i,0];cur={0};total=dev[i,0].copy();heap=[(-np.max(total/np.maximum(row,1e-20)),0)]
  while np.any(total>tol*row+1e-15):
   if not heap:break
   _,j=heapq.heappop(heap)
   if j not in cur:continue
   ind,ch,w=nodes[j]
   if not ch:continue
   cur.remove(j);total-=dev[i,j]
   for a in ch:
    cur.add(a);total+=dev[i,a];val=np.max(dev[i,a]/np.maximum(row,1e-20))
    if nodes[a][1]:heapq.heappush(heap,(-val,a))
  sel=np.array(sorted(cur));rows.append((sel,mass[i,sel],dev[i,sel]));stats.append([len(sel),max(total/np.maximum(row,1e-20))])
 return rows,np.array(stats)
def evalnorm(rows,nodes,L,packed=False,rowsum=None):
 avg=np.array([(L[ind]*w[:,None]).sum(0) for ind,ch,w in nodes]);ranges=np.array([np.ptp(L[ind],axis=0) for ind,ch,w in nodes]);out=[];lim=[]
 for i,(sel,mass,dev) in enumerate(rows):
  if packed:
   # normalize by full row mass, pack half, then restore F32 row sum. Cert includes |quantization residual|.
   base=np.maximum(1e-30,rowsum[i]);mq=(mass/base).astype(np.float16).astype(float);mq=mq/np.maximum(1e-30,mq.sum(0))*base
   quant=np.sum(abs(mass-mq)*abs(avg[sel]),axis=0)
  else:mq=mass;quant=0
  out.append(np.sum(mq*avg[sel],axis=0));lim.append(np.sum(dev*ranges[sel],axis=0)+quant)
 return np.array(out),np.array(lim)
def groupednorm(sc,p,case):
 q,I=illum(sc,case);L=np.zeros((p['source_M'],3));np.add.at(L,p['source_inv'],I);L/=p['source_count'][:,None];return L,q,I
def main():
 for kind in ['ear','posed']:
  sc=domain(kind,.4);p=normal_ports(sc,2);K=response_norm(sc,p);nodes=normtree(p);mass,dev=stat_tree(K,nodes)
  rs=K.sum(2).T
  cases={}
  for case in ['front','back','rim','pattern','white']:
   L,q,I=groupednorm(sc,p,case);u,it=full(sc,q);ref=projected(sc,p,u);D=np.einsum('cij,jc->ic',K,L);cases[case]=(L,ref,D)
  for tol in [.005,.01,.025,.05,.1]:
   rows,st=compressnorm(K,nodes,mass,dev,tol);print('norm compress',kind,tol,'mean max groups',st[:,0].mean(),st[:,0].max(),'nodes',len(nodes),'max normalized bound',st[:,1].max(),'dense entries',p['source_M'],'bytes/port',14*st[:,0].mean(),flush=True)
   for case,(L,ref,D) in cases.items():
    v,b=evalnorm(rows,nodes,L);vp,bp=evalnorm(rows,nodes,L,True,rs)
    print('norm case',kind,case,'group error',err(D,ref),'comp',err(v,D),'total',err(v,ref),'pack err',err(vp,v),'pack total',err(vp,ref),'max actual normalized bound',np.max(bp/np.maximum(1e-20,rs)),'viol',np.count_nonzero(abs(v-D)>b+1e-10),np.count_nonzero(abs(vp-D)>bp+1e-10),'min',vp.min(),flush=True)
  # 200 arbitrary nonnegative illumination vectors with random coherence/contrast; validate bound on actual rectangular operator.
  rng=np.random.default_rng(626);rows,st=compressnorm(K,nodes,mass,dev,.025)
  worst=0;viol=0
  for i in range(100):
   L=rng.random((p['source_M'],3))**(1+i%4);D=np.einsum('cij,jc->ic',K,L);v,b=evalnorm(rows,nodes,L,True,rs);viol+=np.count_nonzero(abs(v-D)>b+1e-10);worst=max(worst,err(v,D))
  print('random packed certificate',kind,viol,'worst rel L2',worst,flush=True)
if __name__=='__main__':main()

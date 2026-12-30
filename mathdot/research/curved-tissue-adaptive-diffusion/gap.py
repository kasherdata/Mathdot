from normal import *
def comp_forced(K,nodes,mass,dev,tol,force):
 rows=[]
 for i in range(K.shape[1]):
  rs=mass[i,0];start=nodes[0][1] if force else [0];cur=set(start);total=dev[i,start].sum(0);heap=[(-np.max(dev[i,k]/np.maximum(rs,1e-20)),k) for k in start if nodes[k][1]];heapq.heapify(heap)
  while np.any(total>tol*rs+1e-15) and heap:
   _,j=heapq.heappop(heap);cur.remove(j);total-=dev[i,j]
   for a in nodes[j][1]:
    cur.add(a);total+=dev[i,a]
    if nodes[a][1]:heapq.heappush(heap,(-np.max(dev[i,a]/np.maximum(rs,1e-20)),a))
  sel=np.array(sorted(cur));rows.append((sel,mass[i,sel],dev[i,sel]))
 return rows
def gaptest():
 sc=domain('split',.8);p=normal_ports(sc,2);K=response_norm(sc,p)
 # verify real components on actual volume adjacency.
 nc,ids=sparse.csgraph.connected_components(sc['As'][0],directed=False)
 print('split geometric components',nc,'component counts',np.bincount(ids),'input/output sides',p['source_M'],p['M'],flush=True)
 L=np.ones((p['source_M'],3));L[p['source_ij'][:,1]==0]=0
 D=np.einsum('cij,jc->ic',K,L);other=p['ij'][:,0]==0
 print('exact cross-gap flux',np.max(D[other]),flush=True)
 for force in [False,True]:
  pp=p.copy()
  if force:pp['source_ij']=p['source_ij'][:,[1,0,2,3]]
  nodes=normtree(pp);m,d=stat_tree(K,nodes)
  for tol in [.025,.1,.3,1.]:
   rows=comp_forced(K,nodes,m,d,tol,force);v,b=evalnorm(rows,nodes,L,True,K.sum(2).T);print('gap tol',tol,'partition by component',force,'max cross flux',np.max(v[other]),'positive wrong-side cells',np.count_nonzero(v[other]>1e-15),'mean groups',np.mean([len(x[0]) for x in rows]),flush=True)
if __name__=='__main__':gaptest()

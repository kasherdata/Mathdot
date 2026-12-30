from model import *
from scipy.sparse.linalg import splu
import heapq
def ports(sc,step=2):
 l=sc['loc'][sc['pi']];side=sc['side'];shape=(2,int(np.ceil(len(sc['x'])/step)),int(np.ceil(len(sc['y'])/step)))
 raw=np.ravel_multi_index((side,l[:,0]//step,l[:,1]//step),shape);unique,inv=np.unique(raw,return_inverse=True);ij=np.array(np.unravel_index(unique,shape)).T;M=len(unique)
 # each source unit irradiance per raw surface port; output flux per coarse projected cell.
 rows=sc['pi'];cols=inv;source=sparse.coo_matrix((np.full(len(rows),sc['h']**2),(rows,cols)),shape=(sc['N'],M)).tocsc()
 out=[]
 for ch in range(3):out.append(sparse.coo_matrix((sc['leak'][:,ch],(cols,rows)),shape=(M,sc['N'])).tocsr())
 return locals()
def response(sc,p):
 M=p['M'];K=np.empty((3,M,M));start=time.time()
 for ch in range(3):
  lu=splu(sc['As'][ch].tocsc());t=time.time()
  for k in range(0,M,32):
   A=lu.solve(p['source'][:,k:k+32].toarray());K[ch,:,k:k+32]=p['out'][ch]@A
  print('response',M,'ch',ch,'seconds factor',t-start,'total',time.time()-start,'min',K[ch].min(),'maximum column ratio',(K[ch].sum(0)/np.asarray(p['source'].sum(0)).ravel()).max(),flush=True)
 return K
def tree(p):
 ij=p['ij'];nodes=[]
 def rec(ind):
  i=len(nodes);nodes.append(None)
  if len(ind)==1:children=[]
  else:
   mn=ij[ind].min(0);mx=ij[ind].max(0);span=mx-mn
   # separate sides at root, then quadtree xy until all leaves.
   if span[0]:
    g=ij[ind,0];children=[rec(ind[g==k]) for k in np.unique(g)]
   else:
    x=ij[ind,1]>=((mn[1]+mx[1]+1)//2);y=ij[ind,2]>=((mn[2]+mx[2]+1)//2)
    gid=2*x+y;children=[rec(ind[gid==k]) for k in np.unique(gid)]
  nodes[i]=(ind,children)
  return i
 rec(np.arange(p['M']))
 return nodes
def compress(K,nodes,tol):
 M=K.shape[1];stats=[]
 # per output row, jointly split to satisfy all RGB relative bounds.
 rows=[]
 for i in range(M):
  v=K[:,i,:];row=v.sum(1);mass=np.empty((len(nodes),3));dev=np.empty_like(mass)
  for k,(ind,ch) in enumerate(nodes):
   a=v[:,ind];mass[k]=a.sum(1);dev[k]=np.sum(abs(a-mass[k,:,None]/len(ind)),axis=1)/2
  cur={0};total=dev[0].copy();heap=[(-np.max(dev[0]/np.maximum(1e-20,row)),0)]
  while np.any(total>tol*row+1e-15):
   if not heap:break
   _,j=heapq.heappop(heap)
   if j not in cur:continue
   ind,ch=nodes[j]
   if not ch:continue
   cur.remove(j);total-=dev[j]
   for a in ch:
    cur.add(a);total+=dev[a];val=np.max(dev[a]/np.maximum(1e-20,row))
    if nodes[a][1]:heapq.heappush(heap,(-val,a))
  sel=np.array(sorted(cur));rows.append((sel,mass[sel],dev[sel]));stats.append([len(sel),max(total/np.maximum(1e-20,row))])
 return rows,np.array(stats)
def evalcomp(rows,nodes,L):
 avg=np.array([L[ind].mean(0) for ind,ch in nodes]);ranges=np.array([np.ptp(L[ind],axis=0) for ind,ch in nodes]);out=[];lim=[]
 for sel,mass,dev in rows:
  out.append(np.sum(mass*avg[sel],axis=0));lim.append(np.sum(dev*ranges[sel],axis=0))
 return np.array(out),np.array(lim)
def grouped(sc,p,case):
 q,I=illum(sc,case);L=np.zeros((p['M'],3));np.add.at(L,p['inv'],I);L/=np.bincount(p['inv'],minlength=p['M'])[:,None]
 return L,q,I
def projected(sc,p,u):
 a=np.zeros((p['M'],3))
 np.add.at(a,p['inv'],sc['leak']*u[sc['pi']]);return a
def test():
 sc=domain('ear',.4);p=ports(sc,2);K=response(sc,p);nodes=tree(p)
 for tol in [.005,.01,.025,.05,.1]:
  rows,st=compress(K,nodes,tol);print('compress',tol,'mean max groups',st[:,0].mean(),st[:,0].max(),'max normalized bound',st[:,1].max(),'dense entries',p['M'],'storage raw RGB16F+uint16+boundRGB16F avg bytes/port',14*st[:,0].mean(),flush=True)
  for case in ['front','back','rim','pattern','white']:
   L,q,I=grouped(sc,p,case);u,_=full(sc,q);ref=projected(sc,p,u);D=np.einsum('cij,jc->ic',K,L);v,b=evalcomp(rows,nodes,L);viol=np.count_nonzero(abs(v-D)>b+1e-10)
   print('case',case,'uniform group input relative L2',err(D,ref),'compression relative L2',err(v,D),'total',err(v,ref),'max normalized bound',np.max(b/np.maximum(1e-20,K.sum(2).T)),'viol',viol,'min',v.min(),flush=True)
if __name__=='__main__':test()

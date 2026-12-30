from geometry import *
from normal import *
def correct_response(sc,p):
 M=p['source_M'];K=np.empty((3,p['M'],M));start=time.time();src=[]
 for ch in range(3):
  q=sparse.coo_matrix((sc['area_port']*sc['kap'][:,ch],(sc['pi'],p['source_inv'])),shape=(sc['N'],M)).tocsc();src.append(q)
  lu=splu(sc['As'][ch].tocsc())
  for k in range(0,M,32):K[ch,:,k:k+32]=p['out'][ch]@lu.solve(q[:,k:k+32].toarray())
  print('correct response',p['M'],M,'ch',ch,'time',time.time()-start,'column max ratio',np.max(K[ch].sum(0)/np.maximum(1e-30,np.asarray(q.sum(0)).ravel())),flush=True)
 return K,src
def verify():
 sc=correct_domain('ear',.4);p=normal_ports(sc,2);p['source_count']=np.bincount(p['source_inv'],weights=sc['area_port'],minlength=p['source_M']);K,src=correct_response(sc,p);nodes=normtree(p);mass,dev=stat_tree(K,nodes);rs=K.sum(2).T
 for tol in [.01,.025,.05]:
  rows,st=compressnorm(K,nodes,mass,dev,tol);print('correct compress',tol,'mean max groups',st[:,0].mean(),st[:,0].max(),'max normalized bound',st[:,1].max(),flush=True)
  # Avoid overclaim energy cap on channel-specific source; directly audit compressed column sums.
  cols=np.zeros((p['source_M'],3))
  for i,(sel,m,dv) in enumerate(rows):
   for j,k in enumerate(sel):
    ind,ch,w=nodes[k];cols[ind]+=m[j]*w[:,None]
  cap=np.stack([np.asarray(x.sum(0)).ravel() for x in src],1);print('correct compressed energy column maximum',np.max(cols/np.maximum(cap,1e-20),axis=0),'over 1',np.count_nonzero(cols>cap+1e-10),flush=True)
  for case in ['front','back','rim','pattern','white']:
   _,I=illum(sc,case);L=np.zeros((p['source_M'],3));np.add.at(L,p['source_inv'],I*sc['area_port'][:,None]);L/=p['source_count'][:,None]
   q=np.stack([src[ch]@L[:,ch] for ch in range(3)],1);qtrue=np.zeros_like(q);np.add.at(qtrue,sc['pi'],I*sc['area_port'][:,None]*sc['kap'])
   u,it=full(sc,qtrue,1e-10);ref=projected(sc,p,u)
   D=np.einsum('cij,jc->ic',K,L);v,b=evalnorm(rows,nodes,L,True,rs)
   prompt=np.zeros_like(ref);np.add.at(prompt,p['inv'],I*sc['area_port'][:,None]*(1-sc['kap']))
   # source-group envelope on actual continuous surface normals.
   d=np.zeros_like(L);np.maximum.at(d,p['source_inv'],abs(I-L[p['source_inv']]))
   vd,bd=evalnorm(rows,nodes,d,True,rs);total=b+vd+bd
   print('correct case',case,'group volumetric error',err(D,ref),'compression volumetric',err(v,D),'total output relative L2',err(v+prompt,ref+prompt),'transmitted side front/back', [err((v+prompt)[p['ij'][:,0]==k],(ref+prompt)[p['ij'][:,0]==k]) for k in range(2)],'max bound relative row',np.max(total/rs),'viol',np.count_nonzero(abs(v-ref)>total+1e-9),flush=True)
if __name__=='__main__':verify()

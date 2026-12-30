from geometry_kernel import *
from sealed import seal,seal_eval
def capcheck():
 sc=correct_domain('ear',.4);p=normal_ports(sc,2);p['source_count']=np.bincount(p['source_inv'],weights=sc['area_port'],minlength=p['source_M']);K,src=correct_response(sc,p);nodes=normtree(p);mass,dev=stat_tree(K,nodes);rs=K.sum(2).T
 cap=np.stack([np.asarray(x.sum(0)).ravel() for x in src],1)
 rows,st=compressnorm(K,nodes,mass,dev,.05);out,sf,loss=seal(rows,nodes,p,rs,cap)
 for case in ['front','back','rim','pattern','white']:
  _,I=illum(sc,case);L=np.zeros((p['source_M'],3));np.add.at(L,p['source_inv'],I*sc['area_port'][:,None]);L/=p['source_count'][:,None]
  qtrue=np.zeros((sc['N'],3));np.add.at(qtrue,sc['pi'],I*sc['area_port'][:,None]*sc['kap']);u,_=full(sc,qtrue,1e-10);ref=projected(sc,p,u);D=np.einsum('cij,jc->ic',K,L);v,b=seal_eval(out,nodes,L,sf,loss)
  prompt=np.zeros_like(ref);np.add.at(prompt,p['inv'],I*sc['area_port'][:,None]*(1-sc['kap']))
  d=np.zeros_like(L);np.maximum.at(d,p['source_inv'],abs(I-L[p['source_inv']]));vd,bd=seal_eval(out,nodes,d,sf,loss);total=b+vd+bd
  print('capped corrected',case,'raw output L2',err(v+prompt,ref+prompt),'component bound violations',np.count_nonzero(abs(v-ref)>total+1e-9),'global escape/input max',(v+prompt).sum(0).max()/max((I*sc['area_port'][:,None]).sum(0)),flush=True)
if __name__=='__main__':capcheck()

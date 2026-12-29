import json,numpy as np
D=json.load(open('fixture.json'))['rows'];N=json.load(open('native.json'));S=json.load(open('solutions.json'))['rows'];SS=json.load(open('seam_solutions.json'));bad=0;total=0;maxrise=0
for row,native,sol in zip(D,N,S):
    if row['family']!=6:continue
    p=np.array(native['vertices']);P=np.einsum('pbij,vj->vpbi',np.array(native['rot']),p)+np.array(native['trans'])[None]
    truth=np.array(row['q'])/65535;target=np.einsum('vpbi,vb->vpi',P,truth)
    pairs=np.array(row['links'])
    a=np.einsum('vpbi,vb->vpi',P,np.array(sol['q'][0])/65535);b=np.einsum('vpbi,vb->vpi',P,np.array(SS[row['seed']]['q'][0])/65535)
    e0=np.sum((a-target)**2,-1);e1=np.sum((b-target)**2,-1)
    diff=e1[pairs[:,0]]+e1[pairs[:,1]]-e0[pairs[:,0]]-e0[pairs[:,1]]
    bad+=np.sum(diff>1e-13);total+=diff.size;maxrise=max(maxrise,diff.max())
print('actual quantized averaged duplicate pair sum SSE comparisons',total,'regressions >1e-13',bad,'max rise m²',maxrise)
assert bad==0

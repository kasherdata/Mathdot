import numpy as np,json
D=json.load(open('fixture.json'))['rows'];N=json.load(open('native.json'));S=json.load(open('solutions.json'))['rows'];rows=[];leak=[];l1=[]
for d,t,s in zip(D,N,S):
    if not s['accepted']:continue
    t=np.array(t);truth=np.array(d['truth_q'])/65535;tar=np.einsum('pbi,b->pi',t,truth)+np.array(d['noise'])
    if d['family']==5:tar[6:]=np.einsum('pbi,b->pi',t[6:],np.array(d['shift_q'])/65535)
    pred=np.array(s['pred'])[[0,5]];rows.append(np.sum((pred[:,9:]-tar[9:])**2,-1))
    q=np.array(s['q'])[[0,5]]/65535;leak.append(q[:,truth[:d['n']]==0].sum(1));l1.append(abs(q-truth[:d['n']]).sum(1)+truth[d['n']])
print('accepted',len(rows),'heldout RMS mm',np.sqrt(np.mean(rows,axis=(0,2)))*1000,'mean leakage',np.mean(leak,0),'mean weight L1',np.mean(l1,0))

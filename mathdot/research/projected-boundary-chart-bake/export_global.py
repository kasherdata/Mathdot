import numpy as np,json,struct
for k in ['carved','torus','lobes']:
 for R in [8]:
  q=np.load(f'{k}.{R}.chartsao.npz',allow_pickle=True);P=q['P'];N=q['N'];C=q['charts'];H=json.load(open(k+'.hierarchy.json'))
  with open(f'{k}.{R}.global.bin','wb')as f:
   def i(n):f.write(struct.pack('<i',n))
   def arr(a,d):f.write(np.asarray(a,dtype=d).tobytes())
   def tri(t):i(len(t));arr(t,'<i4')
   i(len(P));arr(P,'<f8');arr(N,'<f8');arr(np.fromfile(k+'.ao',dtype='<f4'),'<f8');i(len(C))
   for c in C:
    tri(c['s']);tri(c['t']);i(R if 'tex'in c else 0)
    if 'tex'in c:
     arr(c['B'].T,'<f8');arr(c['o'],'<f8');arr(c['bounds'],'<f8');arr([c['zlo'],c['zhi']],'<f8');i(len(c['b']));arr(c['b'],'<i4');arr(c['tex'],'u1')
   G=json.load(open(k+'.global.json'));i(len(G))
   for x in G:tri(np.array(x).reshape(-1,3))


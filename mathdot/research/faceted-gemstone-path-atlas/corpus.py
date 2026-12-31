# Deterministic cloud CPU ray corpus generation from actual traced path states.
import sys,struct
src=open(sys.argv[3]).read().split('ALL=[]')[0]
exec(src)
rng=np.random.default_rng(701)
for ci,(cut,ior,phase) in enumerate([((.52,.37),2.42,0.),((.68,.43),1.76,.57)]):
 P=gem.planes(cut);G=certify(cut,P);table=octmap(P,64)
 rows=[]
 for theta in [-.105,.065,.145]:
  hit,o,d,n,prev=rays(theta,64,1,P,phase)
  for lam in LAM:
   tr,refl,F,valid=gem.refraction(d,n,1/gem.ior(lam,ior),1,gem.ior(lam,ior));W=1-F;pos=o+tr*EPS*4;dr=tr;idx=np.arange(len(o));margin=prev.copy()
   for step in range(48):
    t,j,safe=full(pos,dr,P)
    # uniformly sample up to 250 actual rays at each depth
    ids=rng.choice(len(pos),min(250,len(pos)),replace=False)
    rows.append(np.column_stack([pos[ids],dr[ids],margin[ids],j[ids],t[ids]]))
    point=pos+t[:,None]*dr;n2=P[j,:3]
    trans,refl,R,ok=gem.refraction(dr,-n2,gem.ior(lam,ior),gem.ior(lam,ior),1)
    W[idx]*=R;keep=W[idx]>1e-9;idx=idx[keep];dr=refl[keep];pos=point[keep]+dr*EPS*4;margin=safe[keep]
    if not len(idx):break
 rows=np.concatenate(rows);fname=OUT+f'/corpus{ci}.bin'
 with open(fname,'wb') as f:
  f.write(struct.pack('<iiii2d',len(P),G['maxe'],64,len(rows),*cut))
  f.write(np.asarray(P,dtype='<f8').tobytes())
  f.write(np.asarray(G['axes'],dtype='<i4').tobytes())
  f.write(np.asarray(G['en'],dtype='<f8').tobytes());f.write(np.asarray(G['eb'],dtype='<f8').tobytes())
  f.write(np.asarray(G['valid'],dtype='u1').tobytes());f.write(table.tobytes());f.write(np.asarray(rows,dtype='<f8').tobytes())
 print(ci,len(rows),fname)

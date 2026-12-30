import numpy as np,json,ast,sys
from pathlib import Path
from math import ceil
from witness import *
import witness as WIT
def groups(active,mode):
 if mode=='product3':
  return [g for g in [[x for x in active if x in (0,1,2)],[x for x in active if x in (3,4)],[x for x in active if x in (5,6,7,8)]] if g]
 return WIT.groups(active,mode)
def candidate(M,base,active,cfg,shift=1,exact_alpha=False):
 # native ASTC base M1..tail; residual predicts from *native* level L+1, never recursively.
 kind,s,groupmode,K,b,levels=cfg;levels=max(shift,min(levels,len(M)-2))
 C=[x[0] for x in base];Out=[None]*shift+[x.copy() for x in C];G=groups(active,groupmode);base_bytes=sum(x[1] for x in base)
 pred=[R.resize(C[max(0,l+1-shift)],len(M[l])) for l in range(levels)]
 residual=[M[l]-pred[l] for l in range(levels)]
 binary_a=[bool(8 in active and np.all((M[l][:,:,8]==0)|(M[l][:,:,8]==1))) for l in range(levels)]
 # If alpha is binary at every encoded level, exact mask replaces its residual group.
 if exact_alpha:binary_a=[False]*levels;G=[list(filter(lambda x:x!=8,g)) for g in G];G=[g for g in G if g]
 if all(binary_a):G=[list(filter(lambda x:x!=8,g)) for g in G];G=[g for g in G if g]
 meta=16+16*len(base)+16*levels;dict_bytes=0;stream_bytes=0;mask_bytes=0;reads=0;maxerr=0;train_loss=0.;test_loss=0.;train_count=0;test_count=0;decode=[]
 for g in G:
  w=np.tile(R.W[g],s*s);A=[blocks(residual[l],s,g) for l in range(levels)]
  Tmask=[checker(len(M[l]),s) for l in range(levels)];train=np.concatenate([a[t] for a,t in zip(A,Tmask)],0)
  if kind=='vq':Cb,Tab=train_vq(train,w,K,b)
  else:Cb,Tab=train_dct(train,s,len(g),w,b);K=s*s
  cb,tb,m=stored_group(Cb,Tab,s,len(g),kind);dict_bytes+=m
  kb=int(np.log2(K));Kamp=(1<<(b-1))-1
  for l,(a,t) in enumerate(zip(A,Tmask)):
   if kind=='vq':D,ci,ii=assign_vq(a,Cb,Tab,w)
   else:D,ci,ii=assign_dct(a,Cb,Tab,s,len(g),w)
   fields=[]
   for j in range(len(a)):
    if kb:fields.append((ci[j],kb))
    for q in np.atleast_1d(ii[j]):fields.append((q+Kamp,b))
   pay=pack_fields(fields);stream_bytes+=len(pay)+16 # level/group address metadata
   E=((a-D)*w)**2
   train_loss+=float(E[t].sum());test_loss+=float(E[~t].sum());train_count+=int(E[t].size);test_count+=int(E[~t].size)
   decode.append((l,g,D,pay,cb,tb,kind,K))
   # Independent random queries from packed index, amplitude table, and dictionary bytes.
   rnd=np.random.default_rng(l+len(g)*7+s*10)
   for j in rnd.integers(0,len(a),128):
    for p in [0,s*s-1,int(rnd.integers(0,s*s))]:
     q=random_decode_group(pay,cb,tb,None,g,s,K,b,kind,int(j),p)
     maxerr=max(maxerr,float(np.max(abs(q-D[j,p*len(g):(p+1)*len(g)]))));reads+=1
 for l in range(levels):
  Q=pred[l].copy()
  for ll,g,D,pay,cb,tb,kind,K in decode:
   if ll==l:Q[:,:,g]+=unblocks(D,len(M[l]),s,len(g))
  # Exact binary level alpha bit plane when applicable (random access local bit).
  if binary_a[l]:
   mask=pack_fields([(int(v),1) for v in M[l][:,:,8].ravel()]);mask_bytes+=len(mask)+4
   q=np.array([extract(mask,j,1) for j in range(len(M[l])**2)]).reshape(len(M[l]),len(M[l]))
   assert np.array_equal(q,M[l][:,:,8]);Q[:,:,8]=q
  # Source globally exact constants restored (only channels that app can know).
  for c in range(9):
   if c not in active:Q[:,:,c]=M[0][0,0,c]
  Out[l]=np.clip(Q,0,1)
 if exact_alpha:
  for l,A in enumerate(M):
   N=4**l;counts=np.rint(A[:,:,8]*N).astype(int);assert np.array_equal(counts/N,A[:,:,8]);b_a=2*l+1
   payload=pack_fields([(int(q),b_a) for q in counts.ravel()]);mask_bytes+=len(payload)+4
   q=np.array([extract(payload,j*b_a,b_a) for j in range(counts.size)]).reshape(counts.shape);assert np.array_equal(q,counts);Out[l][:,:,8]=q/N
 assert maxerr<1e-12
 return Out,{'bytes':base_bytes+meta+dict_bytes+stream_bytes+mask_bytes,'base_bytes':base_bytes,'metadata_bytes':meta,'dictionary_bytes':dict_bytes,'stream_bytes':stream_bytes,'alpha_mask_bytes':mask_bytes,'random_reads':reads,'decode_max_abs':maxerr,'train_residual_rmse':float(np.sqrt(train_loss/max(train_count,1))),'heldout_residual_rmse':float(np.sqrt(test_loss/max(test_count,1))),'groups':G,'base_shift':shift,'exact_alpha_chain':exact_alpha}

def local_tile_pass(M,Q,BC_half):
 passed=0;total=0;worst={'normal_p99':0,'rough':0,'metal':0,'ao':0,'rgb':0,'shade':0,'alpha_class':0}
 for l,(A,B) in enumerate(zip(M,Q)):
  n=len(A);s=min(n,16);ref=R.resize(BC_half[max(0,l-1)],n)
  for y in range(0,n,s):
   for x in range(0,n,s):
    t=A[y:y+s,x:x+s];m=R.metrics(t,B[y:y+s,x:x+s],R.ANGLES_T);r=R.metrics(t,ref[y:y+s,x:x+s],R.ANGLES_T)
    ok=m['alpha_class']==0 and m['normal_p99']<=max(2,1.2*r['normal_p99']) and m['shade']<=max(.01,1.1*r['shade']) and all(m[k]<=max(.02,1.1*r[k]) for k in ['rgb','rough','metal','ao'])
    total+=1;passed+=ok
    for k in worst:worst[k]=max(worst[k],m[k])
 return {'local_pass':passed,'local_total':total,'local_all_pass':passed==total,'worst_tile_metrics':worst}
def evaluate2(name,A,old):
 M=R.chain(A);opaque=bool(np.all(A[:,:,8]==1));binary_alpha=not opaque and bool(np.all((A[:,:,8]==0)|(A[:,:,8]==1)))
 const=A[0,0];act=np.union1d(np.where(np.ptp(A.reshape(-1,9),axis=0)>1e-12)[0],np.where(abs(const-R.fmt(const)/255)>1e-12)[0]).tolist()
 if not act:act=[0]
 B=[R.bc(a,opaque) for a in M];AST={bs:[R.astc(a,bs,opaque) for a in M] for bs in [4,6,8]}
 rng=np.random.default_rng(1937);uv=rng.random((4096,2));lod=rng.uniform(0,4,4096);target=R.tri(M,uv,lod)
 base=old['baseline'];res={}
 # Rerun finalists under each rate budget, including best global-heldout or best point candidate.
 shortlist=set()
 for budget in [base['BC-half']['bytes'],base['BC-full']['bytes']//2,base['ASTC8']['bytes'],base['ASTC6']['bytes']]:
  options=[(k,v) for k,v in old['candidates'].items() if v['bytes']<=budget]
  selected=[(k,v) for k,v in options if v['point_gate_vs_BC_half'] and v['trilinear_gate_vs_BC_half']]
  for o in [options,selected]:
   if o:shortlist.add(min(o,key=lambda a:a[1]['trilinear']['shade'])[0])
 for key in sorted(shortlist):
  bs=int(key.split('-',1)[0]);cfg=ast.literal_eval(key.split('-',1)[1]);Q,I=candidate(M,AST[bs][1:],act,cfg)
  P,T=R.metrics(A,Q[0],R.ANGLES_V),R.metrics(target,R.tri(Q,uv,lod),R.ANGLES_V)
  res[key]={'point':P,'trilinear':T,**I,**local_tile_pass(M,Q,[v[0] for v in B[1:]]),'point_gate_vs_BC_half':quality(P,base['BC-half']['point']),'trilinear_gate_vs_BC_half':quality(T,base['BC-half']['trilinear'])}
 # Non-recursive quarter-resolution base, product groups split color/normal/ORM.
 new=[('vq',2,'joint',64,4,2),('vq',2,'product3',16,3,2),('vq',4,'product3',16,4,2),('vq',4,'product3',32,4,2),('vq',4,'joint',32,4,2),('dct',4,'product3',16,4,2)]
 trials=[(bs,cfg,2,False) for bs in [6,8] for cfg in new]+[(bs,cfg,1,False) for bs in [6,8] for cfg in new if cfg[2]=='product3']
 if binary_alpha:
  for bs in [6,8]:
   for shift in [1,2]:
    for cfg in [('vq',2,'joint',32,4,2),('vq',4,'product3',16,4,2),('vq',4,'product3',32,4,2),('dct',4,'product3',16,4,2)]:
     trials.append((bs,cfg,shift,True))
 opaque_ast={}
 for bs,cfg,shift,alpha in trials:
  if alpha and bs not in opaque_ast:opaque_ast[bs]=[R.astc(a,bs,True) for a in M]
  native=opaque_ast[bs] if alpha else AST[bs]
  Q,I=candidate(M,native[shift:],act,cfg,shift,alpha);P,T=R.metrics(A,Q[0],R.ANGLES_V),R.metrics(target,R.tri(Q,uv,lod),R.ANGLES_V)
  key=f'{bs}-shift{shift}-alpha{alpha}-{cfg}';res[key]={'point':P,'trilinear':T,**I,**local_tile_pass(M,Q,[v[0] for v in B[1:]]),'point_gate_vs_BC_half':quality(P,base['BC-half']['point']),'trilinear_gate_vs_BC_half':quality(T,base['BC-half']['trilinear'])}
 return {'baseline':base,'candidates':res}
if __name__=='__main__':
 old={}
 for n in ['first','adverse','public1','public2']:
  for line in (HERE/(n+'.txt')).read_text().splitlines():
   if line.startswith('ROW='):old.update(json.loads(line[4:]))
 out={}
 for name,A in R.fixtures():
  if name not in old or (len(sys.argv)>1 and not any(k in name for k in sys.argv[1:])):continue
  D=evaluate2(name,A,old[name]);out[name]=D
  print(name,[(k,v['bytes'],v['local_pass'],round(v['trilinear']['shade'],5),v['point_gate_vs_BC_half'],v['trilinear_gate_vs_BC_half']) for k,v in D['candidates'].items() if v['bytes']<=D['baseline']['BC-full']['bytes']//2],flush=True)
  print('ROW='+json.dumps({name:D}),flush=True)
 print('RESULTS='+json.dumps(out))

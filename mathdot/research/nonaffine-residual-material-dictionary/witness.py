import numpy as np, json, struct
from pathlib import Path
from math import ceil
import reference as R
HERE=Path(__file__).resolve().parent
def pack_fields(fields):
 bit=0;word=0
 for v,b in fields:
  assert 0<=int(v)<(1<<b);word|=int(v)<<bit;bit+=b
 return word.to_bytes(ceil(bit/32)*4,'little')
def extract(data,offset,bits):
 j=(offset//32)*4;sh=offset%32
 q=int.from_bytes(data[j:j+4],'little')>>sh
 if sh+bits>32:q|=int.from_bytes(data[j+4:j+8],'little')<<(32-sh)
 return q&((1<<bits)-1)
def blocks(a,s,channels):
 n=len(a);D=len(channels)
 return a[:,:,channels].reshape(n//s,s,n//s,s,D).transpose(0,2,1,3,4).reshape(-1,s*s*D)
def unblocks(B,n,s,D):
 return B.reshape(n//s,n//s,s,s,D).transpose(0,2,1,3,4).reshape(n,n,D)
def checker(n,s):
 g=n//s;y,x=np.mgrid[:g,:g];return ((x+y)%2==0).ravel()
def table_fit(alpha,b):
 # signed code [-K,K], zero preserved; 16-bit magnitude table, training only.
 K=(1<<(b-1))-1;v=np.abs(alpha.ravel());v=v[v>1e-8]
 if not len(v):return np.zeros(K+1,dtype=np.float16)
 x=np.quantile(v,np.linspace(.05,1,K))
 # Scalar Lloyd on magnitude distribution, with zero as fixed level.
 for _ in range(8):
  q=np.concatenate(([0.],x));idx=np.argmin(abs(v[:,None]-q[None,:]),axis=1)
  for j in range(1,K+1):
   if np.any(idx==j):x[j-1]=v[idx==j].mean()
  x.sort()
 return np.concatenate(([0.],x)).astype(np.float16)
def quant_amp(a,table):
 x=np.abs(a);q=table.astype(float);j=np.searchsorted(q,x,side='left');j=np.clip(j,0,len(q)-1);i=np.maximum(j-1,0)
 z=np.where(abs(q[i]-x)<=abs(q[j]-x),i,j);z=np.where(a<0,-z,z)
 return z.astype(np.int16),np.sign(z)*q[np.abs(z)]
def train_vq(A,weights,K,b):
 # Canonical sign with largest magnitude residual component. Unit max norm shape;
 # scale-squared weighted Lloyd; codebook stored SNORM8, independent checkerboard holdout.
 peak=np.max(abs(A),axis=1);j=np.argmax(abs(A),axis=1);sgn=np.where(A[np.arange(len(A)),j]<0,-1,1)
 Y=A/np.maximum(peak[:,None],1e-14)*sgn[:,None]*weights
 ww=peak**2
 # deterministic weighted farthest first, fixed K even if duplicate patterns.
 C=[Y[np.argmax(ww)].copy()];err=((Y-C[0])**2).sum(1)
 for _ in range(1,K):
  i=np.argmax(err*ww);C.append(Y[i].copy());err=np.minimum(err,((Y-C[-1])**2).sum(1))
 C=np.array(C)
 for _ in range(8):
  d=((Y*Y).sum(1)[:,None]+(C*C).sum(1)[None,:]-2*Y@C.T);idx=d.argmin(1)
  for j in range(K):
   q=idx==j
   if q.any() and ww[q].sum()>1e-20:C[j]=(Y[q]*ww[q,None]).sum(0)/ww[q].sum()
 C=C/weights;C/=np.maximum(np.max(abs(C),axis=1,keepdims=True),1e-12)
 C=np.clip(np.rint(C*127),-127,127).astype(np.int8)
 P=C.astype(float)/127*weights;X=A*weights
 dot=X@P.T;den=np.maximum((P*P).sum(1),1e-12)
 i=np.argmax(dot**2/den,axis=1);scale=dot[np.arange(len(A)),i]/den[i]
 table=table_fit(scale,b)
 return C,table
def assign_vq(A,C,T,weights):
 P=C.astype(float)/127*weights;X=A*weights;dot=X@P.T;den=np.maximum((P*P).sum(1),1e-12)
 idx,alpha=quant_amp(dot/den,T);err=-2*alpha*dot+alpha**2*den;ci=err.argmin(1);ii=idx[np.arange(len(A)),ci];a=alpha[np.arange(len(A)),ci]
 D=C[ci].astype(float)/127*a[:,None]
 return D,ci,ii
def dct_basis(s):
 y,x=np.mgrid[:s,:s];p=[]
 for ky in range(s):
  for kx in range(s):
   v=np.cos(np.pi*(2*y+1)*ky/(2*s))*np.cos(np.pi*(2*x+1)*kx/(2*s));v/=np.max(abs(v));p.append(v.ravel())
 return np.clip(np.rint(np.array(p)*127),-127,127).astype(np.int8)
def train_dct(A,s,G,weights,b):
 P=dct_basis(s);X=A.reshape(-1,s*s,G);Q=P.astype(float)/127;den=(Q*Q).sum(1)
 proj=np.einsum('npg,kp->nkg',X,Q)/den[None,:,None]
 # one shared spatial basis per group, independent channel amplitudes
 score=(proj**2*den[None,:,None]*weights.reshape(s*s,G)[0]**2).sum(-1)
 idx=score.argmax(1);alpha=proj[np.arange(len(A)),idx]
 return P,table_fit(alpha,b)
def assign_dct(A,P,T,s,G,weights):
 X=A.reshape(-1,s*s,G);Q=P.astype(float)/127;den=(Q*Q).sum(1)
 proj=np.einsum('npg,kp->nkg',X,Q)/den[None,:,None];qi,alpha=quant_amp(proj,T)
 dots=proj*den[None,:,None];err=((alpha**2*den[None,:,None]-2*alpha*dots)*weights.reshape(s*s,G)[0]**2).sum(-1);ci=err.argmin(1);ii=qi[np.arange(len(A)),ci];a=alpha[np.arange(len(A)),ci]
 D=(Q[ci,:,None]*a[:,None,:]).reshape(len(A),-1)
 return D,ci,ii
def groups(active,mode):
 if mode=='joint':return [active]
 if mode=='product':
  return [g for g in [[x for x in active if x not in (3,4)],[x for x in active if x in (3,4)]] if g]
 if mode=='independent':return [[i] for i in active]
 raise ValueError(mode)
def stored_group(C,T,s,G,kind):
 # 16 B descriptor for codebook/table offsets, sizes, channel mask supplied by material.
 cb=C.tobytes();cb+=bytes((-len(cb))%4);tb=T.astype('<f2').tobytes();tb+=bytes((-len(tb))%4)
 return cb,tb,len(cb)+len(tb)+16
def random_decode_group(payload,cb,tb,model,channels,s,K,b,kind,block,pix):
 nchan=len(channels);kb=int(np.log2(K));fields=kb+b*(1 if kind=='vq' else nchan);o=block*fields
 ci=extract(payload,o,kb) if kb else 0;Kamp=(1<<(b-1))-1
 C=np.frombuffer(cb,np.int8)
 T=np.frombuffer(tb[:2*(Kamp+1)],'<f2').astype(float)
 if kind=='vq':
  q=extract(payload,o+kb,b)-Kamp;alpha=np.sign(q)*T[abs(q)]
  return C[(ci*s*s+pix)*nchan:(ci*s*s+pix+1)*nchan].astype(float)/127*alpha
 else:
  q=np.array([extract(payload,o+kb+i*b,b)-Kamp for i in range(nchan)])
  return float(C[ci*s*s+pix])/127*np.sign(q)*T[np.abs(q)]
def candidate(M,base,active,cfg):
 # native ASTC base M1..tail; residual predicts from *native* level L+1, never recursively.
 kind,s,groupmode,K,b,levels=cfg;levels=min(levels,len(M)-2)
 C=[x[0] for x in base];Out=[None]+[x.copy() for x in C];G=groups(active,groupmode);base_bytes=sum(x[1] for x in base)
 pred=[R.resize(C[l],len(M[l])) for l in range(levels)]
 residual=[M[l]-pred[l] for l in range(levels)]
 binary_a=[bool(8 in active and np.all((M[l][:,:,8]==0)|(M[l][:,:,8]==1))) for l in range(levels)]
 # If alpha is binary at every encoded level, exact mask replaces its residual group.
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
 assert maxerr<1e-12
 return Out,{'bytes':base_bytes+meta+dict_bytes+stream_bytes+mask_bytes,'base_bytes':base_bytes,'metadata_bytes':meta,'dictionary_bytes':dict_bytes,'stream_bytes':stream_bytes,'alpha_mask_bytes':mask_bytes,'random_reads':reads,'decode_max_abs':maxerr,'train_residual_rmse':float(np.sqrt(train_loss/max(train_count,1))),'heldout_residual_rmse':float(np.sqrt(test_loss/max(test_count,1))),'groups':G}
def quality(P,B):
 # Whole-material held-out gates; source alpha exactly at point. Metric relative BC-half
 # or full ASTC, with small explicit floors, no claim local worst-case/screenshot parity.
 return P['alpha_class']==0 and P['normal_p99']<=max(2,1.1*B['normal_p99']) and all(P[c]<=max(.02,1.1*B[c]) for c in ['rgb','rough','metal','ao']) and P['shade']<=max(.007,1.1*B['shade'])
def evaluate(name,A):
 M=R.chain(A);opaque=bool(np.all(A[:,:,8]==1))
 const=A[0,0];act=np.union1d(np.where(np.ptp(A.reshape(-1,9),axis=0)>1e-12)[0],np.where(abs(const-R.fmt(const)/255)>1e-12)[0]).tolist()
 if not act:act=[0]
 B=[R.bc(a,opaque) for a in M];AST={bs:[R.astc(a,bs,opaque) for a in M] for bs in [4,6,8]}
 rng=np.random.default_rng(1937);uv=rng.random((4096,2));lod=rng.uniform(0,4,4096);target=R.tri(M,uv,lod)
 def stat(C,nb,shift=0,meta=None):
  P=R.resize(C[0],len(A)) if shift else C[0]
  o={'bytes':nb,'point':R.metrics(A,P,R.ANGLES_V),'trilinear':R.metrics(target,R.tri(C,uv,np.maximum(lod-shift,0)),R.ANGLES_V)}
  if meta:o.update(meta)
  return o
 base={'BC-full':stat([x[0] for x in B],sum(x[1] for x in B)),'BC-half':stat([x[0] for x in B[1:]],sum(x[1] for x in B[1:]),1)}
 for bs,V in AST.items():base['ASTC'+str(bs)]=stat([x[0] for x in V],sum(x[1] for x in V))
 # Base-only lower resolution proxy and direct base mip interpolation.
 for bs in [6,8]:
  V=AST[bs][1:];base['ASTC'+str(bs)+'-half']=stat([x[0] for x in V],sum(x[1] for x in V),1)
 modes=[('vq',2,'joint',32,4,1),('vq',2,'joint',64,4,2),('vq',2,'product',16,3,1),('vq',2,'product',32,4,2),('vq',4,'joint',32,4,1),('vq',4,'product',16,4,2),('vq',4,'product',32,4,2),('dct',4,'product',16,4,2),('dct',4,'independent',16,4,2),('dct',2,'product',4,3,1)]
 cand={}
 for bs in [8,6]:
  for cfg in modes:
   Q,info=candidate(M,AST[bs][1:],act,cfg);o=stat(Q,info['bytes'],meta=info)
   o['point_gate_vs_BC_half']=quality(o['point'],base['BC-half']['point'])
   o['trilinear_gate_vs_BC_half']=quality(o['trilinear'],base['BC-half']['trilinear'])
   # Train/heldout residual patterns separate; heldout light/UV metrics from both.
   cand[str(bs)+'-'+str(cfg)]=o
 return {'active':act,'opaque':opaque,'baseline':base,'candidates':cand}
if __name__=='__main__':
 import sys
 out={}
 for name,A in R.fixtures():
  if len(sys.argv)>1 and not any(k in name for k in sys.argv[1:]):continue
  D=evaluate(name,A);out[name]=D
  print(name,[(k,v['bytes'],round(v['trilinear']['shade'],5)) for k,v in D['baseline'].items()],flush=True)
  print('cand',sorted([(k,v['bytes'],round(v['point']['normal_p99'],2),round(v['trilinear']['shade'],5),v['point_gate_vs_BC_half'],v['trilinear_gate_vs_BC_half']) for k,v in D['candidates'].items()],key=lambda x:x[1]),flush=True)
  print('ROW='+json.dumps({name:D}),flush=True)
 print('RESULTS='+json.dumps(out))

import numpy as np,json,glob
from study import *
def integers(arrs):
 # Exact represented IEEE binary inputs: common denominator 2^K.
 flat=[float(x).as_integer_ratio()for a in arrs for x in np.asarray(a).ravel()]
 K=max(d.bit_length()-1 for n,d in flat);vals=[n<<(K-(d.bit_length()-1))for n,d in flat];out=[];i=0
 for a in arrs:
  n=np.asarray(a).size;out.append(np.array(vals[i:i+n],dtype=object).reshape(np.asarray(a).shape));i+=n
 return K,out
def exact_oblique(P,k,mu=.0625):
 K,(R,K0,D)=integers([P,k,np.array([W,H,mu])]);S=1<<K
 X=R[...,0]*S-K0[0]*R[...,2];Y=R[...,1]*S-K0[1]*R[...,2];w,h,m=D
 bad=0;zeros=0;minimum=1.;first=None
 for i in range(N):
  for j in range(N):
   for tri in [0,1]:
    if tri==0:
     xu=X[i+1,j]-X[i,j];yv=Y[i+1,j+1]-Y[i+1,j];xv=X[i+1,j+1]-X[i+1,j];yu=Y[i+1,j]-Y[i,j]
    else:
     xu=X[i+1,j+1]-X[i,j+1];yv=Y[i,j+1]-Y[i,j];xv=X[i,j+1]-X[i,j];yu=Y[i+1,j+1]-Y[i,j+1]
    a=2*N*h*xu-2*w*h*m;d=2*N*w*yv-2*w*h*m;b=N*(w*xv+h*yu)
    good=a>0 and d>0 and a*d>b*b
    if not good:
     bad+=1
     if first is None:first=[i,j,tri]
 return dict(exact_mu_threshold=mu,triangles=2*N*N,exact_spd_fail=bad,first=first,certified=(bad==0))
def exact_error(P,Q,F):
 K,(A,B)=integers([P,Q]);S=1<<K
 a=A.reshape(-1,3);b=B.reshape(-1,3);e=a-b
 pos_fail=sum(156250000*sum(x*x for x in row)>S*S for row in e)
 def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
 def dot(a,b):return sum(x*y for x,y in zip(a,b))
 normfail=0;deg=0
 for i,j,k in F:
  p=cross(a[j]-a[i],a[k]-a[i]);q=cross(b[j]-b[i],b[k]-b[i]);pp=dot(p,p);qq=dot(q,q);pq=dot(p,q)
  if not pp or not qq:deg+=1
  if pq<=0 or 1000000*pq*pq<998783*pp*qq:normfail+=1
 return dict(vertices=len(a),triangles=len(F),exact_pos_fail=int(pos_fail),exact_normal_fail=normfail,degenerate=deg,certified=bool(not pos_fail and not normfail and not deg))
def decodecheck(q,b):
 if b==0:return
 mod=(1<<b)-1;raw=np.frombuffer(bits(q,b),np.uint8);x=np.unpackbits(raw,bitorder='little')[:q.size*b].reshape(-1,b)
 z=(x.astype(np.int64)@(1<<np.arange(b))).reshape(q.shape)
 assert np.array_equal(z,q.astype(np.int64)&mod)
 raw=np.frombuffer(pred(q,b),np.uint8);x=np.unpackbits(raw,bitorder='little')[:q.size*b].reshape(-1,b);z=(x.astype(np.int64)@(1<<np.arange(b))).reshape(q.shape)
 if q.ndim>=2:z=np.cumsum(np.cumsum(z,axis=1),axis=0)&mod
 else:z=np.cumsum(z)&mod
 assert np.array_equal(z,q.astype(np.int64)&mod)
def run():
 data={}
 for fn in ['study.jsonl','ornate.jsonl']:
  for l in open(fn):
   a=json.loads(l);data.setdefault(a['kind'],[]).append(a)
 for kind,rows in data.items():
  z=np.load(kind+'.npz');P=z['P'];F=z['F'];k=z['k'];u,v,B,D,_,_,_=source(kind)
  # Automatic constant oblique director from author highpoly data (affine tangential offset allowed).
  X=np.stack([np.ones_like(u),u,v,D[...,2]],-1);fit=np.linalg.lstsq(X.reshape(-1,4),D[...,:2].reshape(-1,2),rcond=1e-10)[0];ka=fit[-1].astype(np.float32).astype(float)
  print(json.dumps(dict(kind=kind,method='source_author',**exact_oblique(P,k))),flush=True)
  print(json.dumps(dict(kind=kind,method='source_auto',k=ka.tolist(),**projection(P,ka),**exact_oblique(P,ka))),flush=True)
  good=[a for a in rows if a.get('eligible')]
  chosen=set()
  for family in ['director','vector','fullpos','pca','svd','scalar']:
   candidates=[a for a in good if a['method'].startswith(family)]
   if candidates:
    chosen.add(min(candidates,key=lambda a:a['raw'])['method']);chosen.add(min(candidates,key=lambda a:a['zlib'])['method'])
  for name in sorted(chosen):
   Q=z[name];a=exact_error(P,Q,F);g=exact_oblique(Q,k)
   print(json.dumps(dict(kind=kind,method=name,errors=a,oblique=g)),flush=True)
   assert a['certified'] and g['certified']
  for bits0 in [4,6,8,10,12,16]:
   for a in [D[...,0],D,D[1:64,1:64,:2],D[...,2].reshape(-1)]:
    if a.ndim==1:a=a[:,None]
    _,q,s=qs(a,bits0);decodecheck(q,bits0)
 print(json.dumps(dict(codec_roundtrip_cases=len(data)*6*4,pass_all=True)),flush=True)
if __name__=='__main__':run()

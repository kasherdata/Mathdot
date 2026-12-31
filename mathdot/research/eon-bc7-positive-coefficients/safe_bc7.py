"""Offline conservative BC7 mode-6 encoder from the public Direct3D bit format.
It writes ordinary BC7_UNORM blocks. Hardware decoder only; no custom runtime decoder.
Public Microsoft BC7 format/mode reference. Original constrained endpoint/index search.
"""
from bc7 import *
W=np.array([0,4,9,13,17,21,26,30,34,38,43,47,51,55,60,64],dtype=np.int32)
def palette(a,b):
 return ((64-W[None,:,None])*a[:,None,:]+W[None,:,None]*b[:,None,:]+32)//64
def parityfloor(a,p):
 return np.clip(2*np.floor((a-p)/2)+p,p,254+p).astype(np.int32)
def encode_block_batch(Q,weight):
 # Q float target codes <=255. We never round target upward.
 n=len(Q);lo=Q.min(1);hi=Q.max(1)
 besterr=np.sum((Q*weight)**2,axis=(1,2))
 bestA=np.zeros((n,3),np.int32);bestB=bestA.copy();bestI=np.zeros((n,16),np.int32);bestP=np.zeros_like(bestA[:,0]);bestR=bestP.copy()
 def candidate(A,B):
  nonlocal besterr,bestA,bestB,bestI,bestP,bestR
  for p in [0,1]:
   a=parityfloor(A,p)
   for r in [0,1]:
    b=parityfloor(B,r)
    pal=palette(a,b)
    delta=Q[:,:,None,:]-pal[:,None,:,:]
    ok=np.all(delta>=-1e-12,axis=-1)
    e=np.sum((delta*weight)**2,axis=-1);e[~ok]=np.inf
    i=np.argmin(e,axis=-1)
    err=e[np.arange(n)[:,None],np.arange(16)[None,:],i].sum(1)
    choose=err<besterr
    besterr[choose]=err[choose];bestA[choose]=a[choose];bestB[choose]=b[choose]
    bestI[choose]=i[choose];bestP[choose]=p;bestR[choose]=r
 candidate(lo,hi)
 # Strong binary and anti-correlated directions: choose actual endpoint pairs at projection extremes.
 idx=np.arange(n)
 for v in [Q[:,:,0],Q[:,:,1],Q[:,:,2],np.sum(Q*weight,axis=2)]:
  a=Q[idx,np.argmin(v,axis=1)];b=Q[idx,np.argmax(v,axis=1)]
  candidate(a,b);candidate(lo,b)
 # Unconstrained weighted least squares from selected interpolation positions, then per-channel
 # uniform endpoint shift by the largest positive error. Re-evaluate all indices with exact integer predicate.
 for _ in range(2):
  w=W[bestI].astype(float)/64;u=1-w
  aa=np.sum(u*u,axis=1);bb=np.sum(w*w,axis=1);ab=np.sum(u*w,axis=1);det=aa*bb-ab*ab
  ru=np.sum(Q*u[:,:,None],axis=1);rw=np.sum(Q*w[:,:,None],axis=1)
  a=(ru*bb[:,None]-rw*ab[:,None])/np.maximum(det[:,None],1e-20)
  b=(rw*aa[:,None]-ru*ab[:,None])/np.maximum(det[:,None],1e-20)
  a=np.where(det[:,None]>1e-12,a,lo);b=np.where(det[:,None]>1e-12,b,hi)
  pred=a[:,None,:]*u[:,:,None]+b[:,None,:]*w[:,:,None]
  delta=np.maximum(0,np.max(pred-Q,axis=1))
  candidate(a-delta-.5,b-delta-.5)
  candidate(a,b)
 # Anchor texel index omits high bit; reverse endpoints if needed (symmetric palette weights).
 flip=bestI[:,0]>=8
 A=np.where(flip[:,None],bestB,bestA);B=np.where(flip[:,None],bestA,bestB)
 p=np.where(flip,bestR,bestP);r=np.where(flip,bestP,bestR);I=np.where(flip[:,None],15-bestI,bestI)
 decoded=palette(A,B)[np.arange(n)[:,None],I]
 assert np.max(decoded-Q)<=1e-10
 data=[]
 for a,b,e,f,i in zip(A,B,p,r,I):
  # Mode 6: unary mode prefix (7 bits), endpoints in component-major order, unique pbits, indexes.
  bits=64;pos=7
  for x,y in zip(np.r_[a,254+e],np.r_[b,254+f]):
   bits|=(int(x)//2)<<pos;pos+=7
   bits|=(int(y)//2)<<pos;pos+=7
  bits|=int(e)<<pos;pos+=1;bits|=int(f)<<pos;pos+=1
  assert i[0]<8
  for k,x in enumerate(i):
   bits|=int(x)<<pos;pos+=3 if k==0 else 4
  assert pos==128
  data.append(bits.to_bytes(16,'little'))
 return b''.join(data),decoded
def encode(A,scale):
 n=len(A);P=repad(A/scale*255)
 size=len(P)
 Q=P.reshape(size//4,4,size//4,4,3).transpose(0,2,1,3,4).reshape(-1,16,3)
 parts=[];dec=[]
 weight=scale/max(scale.max(),1e-30)
 for v in range(0,len(Q),128):
  d,x=encode_block_batch(Q[v:v+128],weight)
  parts.append(d);dec.append(x)
 data=b''.join(parts);decode=np.concatenate(dec).reshape(size//4,size//4,4,4,3).transpose(0,2,1,3,4).reshape(size,size,3)
 independent=dds_decode(data,size)[...,:3]
 assert np.array_equal(decode,independent),np.max(abs(decode-independent))
 return data,decode[:n,:n].astype(float)/255*scale
def run_safe(engine,write=False):
 exact,packed,gates,scales,targets,inputs=build_levels()
 # Actual native baseline again for native BC7 EON comparison. Separate engine codec remains strongest reference.
 with tempfile.TemporaryDirectory() as d:
  root=Path(d);(root/'project.godot').write_text('[application]\nconfig/name="Native BC7"\n')
  shutil.copyfile(Path(__file__).with_name('codec.gd'),root/'codec.gd')
  raw,bits=encode_pass(root,inputs,engine,'std')
 Dv=decode_values(raw,scales,targets);Ds=Dv.copy();safe_bytes={};over=0;blocks=0;choices={}
 # Replace every coefficient mip by independently verified componentwise lower BC7 payload.
 for j,name in enumerate(NAMES):
  maxloss=0;worst=0
  for n in ['U','m','T']:
   for k in range(LEVELS):
    key=f'{j}-{n}-{k}';A=targets[key]
    data,P=encode(A,scales[j,n]);safe_bytes[key]=data;blocks+=len(data)//16
    over+=np.count_nonzero(P>A+1e-12);maxloss=max(maxloss,np.max(A-P));worst=max(worst,np.max(P-A));Ds[key]=P
  print('SAFE_CODEC',name,'max coefficient loss',maxloss,'max overshoot',worst,flush=True)
 print('SAFE_CODEC blocks',blocks,'decoded channel overshoot',over,'packed bytes',sum(len(v) for v in safe_bytes.values()),flush=True)
 V0=build_decoded(Dv);V1=build_decoded(Ds);rng=np.random.default_rng(337);viol=0
 keynames=['half9','nativeBC9','safeBC9','safeBC9_margin1','ordinaryRGBA','ordinarySplit','ordinaryUncompressed','half6','bc6']
 for j,name in enumerate(NAMES):
  for lod in [0.,.4,1.2,2.5,4.1,6.5,7.,-1.]:
   R=[];P=[];loss=[]
   for i in range(64 if lod>=0 else 256):
    t=i/64*2*PI;uv=np.array([.44+.63*np.sin(.45*t+.1),.32+.71*np.cos(.51*t+.24)])
    V=direction(np.array(.04+.91*(.5+.5*np.sin(t+.2))),np.array(.6+t*.8));L=direction(np.array(.03+.94*(.5+.5*np.cos(t*.9))),np.array(t*.6));z=lod
    if lod<0:
     uv=rng.uniform(-2,3,2);z=rng.uniform(0,7);V=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)));L=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)))
    uv=uv.astype(np.float32).astype(float);z=float(np.float32(z));V=V.astype(np.float32).astype(float);L=L.astype(np.float32).astype(float)
    O={n:sample(exact[n][j],uv,z) for n in TEX};A={n:sample(V0[n][j],uv,z) for n in TEX};B={n:sample(V1[n][j],uv,z) for n in TEX};H={n:sample(packed[n][j],uv,z) for n in TEX}
    C=B.copy()
    for n in ['U','m','T']:C[n]=np.maximum(0,C[n]-scales[j,n]/255)
    split=A.copy();split['base']=np.r_[A['c'][:3],sample(V0['r'][j],uv,z)[0]]
    fn=lambda X,physical=False:evaluate_sample(X,V,L,False,True,gates[j]<=.001,physical)[:,:3]
    ref=fn(O,True)[0];safe=fn(B,True)[0];viol+=np.count_nonzero(safe>ref+1e-12)
    p=np.array([fn(H)[0],fn(A)[0],fn(B)[0],fn(C)[0],fn(A)[2],fn(split)[2],fn(O)[2],fn(H)[1],fn(A)[1]])
    R.append(ref);P.append(p)
   R,P=np.array(R),np.array(P);n=lambda a,b:np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-30)
   print('SAFE_PROFILE',name,lod,'L2',dict(zip(keynames,[n(P[:,k],R) for k in range(len(keynames))])),
    'motion',dict(zip(keynames,[n(np.diff(P[:,k],axis=0),np.diff(R,axis=0)) for k in range(len(keynames))])) if lod>=0 else {},flush=True)
 print('SAFE same weight directional exact h brightness violations',viol,flush=True)
 # White furnace under exact and published angular h, 512 actual filtered queries.
 j=NAMES.index('white');T=[]
 for i in range(512):
  uv=rng.uniform(-2,3,2);z=rng.uniform(0,7);V=direction(np.array((i%64)/63),np.array(.7));L=np.array([0.,1.,0.])
  A={n:sample(V0[n][j],uv,z) for n in TEX};B={n:sample(V1[n][j],uv,z) for n in TEX}
  T.append([evaluate_sample(A,V,L,True,True,True,False)[0,:3],evaluate_sample(B,V,L,True,True,True,False)[0,:3],evaluate_sample(B,V,L,True,True,True,True)[0,:3]])
 T=np.array(T);print('SAFE white furnace 512 nativeBC9/safeBC9/safe exact min',T.min((0,2)),'max',T.max((0,2)),flush=True)
 if write:
  out=Path('bc7-safe-generated');out.mkdir(exist_ok=True)
  for n in MAPS:
   (out/(n+'.bc7')).write_bytes(b''.join(safe_bytes.get(f'{j}-{n}-{k}',bits[f'{j}-{n}-{k}']) for j in range(len(NAMES)) for k in range(LEVELS)))
  (out/'metadata.json').write_text(json.dumps({'scales':{f'{j}-{n}':v.tolist() for (j,n),v in scales.items()},'size':SIZE,'levels':LEVELS,'names':NAMES},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--godot',default='godot');p.add_argument('--write',action='store_true');a=p.parse_args();run_safe(a.godot,a.write)

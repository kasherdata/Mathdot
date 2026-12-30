import numpy as np,json,struct,zlib,subprocess,time
N=64;B=8
def cube():
 coords=[];lookup={};faces=[];tri=[]
 for axis in range(3):
  for sign in [-1,1]:
   other=[a for a in range(3) if a!=axis];ids=np.empty((N+1,N+1),int)
   for i in range(N+1):
    for j in range(N+1):
     c=[0,0,0];c[axis]=sign*N;c[other[0]]=2*i-N;c[other[1]]=2*j-N;t=tuple(c)
     if t not in lookup:lookup[t]=len(coords);coords.append(t)
     ids[i,j]=lookup[t]
   faces.append(ids)
   a=np.array(coords[ids[0,0]]);b=np.array(coords[ids[1,0]]);c=np.array(coords[ids[1,1]])
   rev=np.cross(c-a,b-a)[axis]*sign>0
   for i in range(N):
    for j in range(N):
     a,b,c,d=ids[i,j],ids[i+1,j],ids[i,j+1],ids[i+1,j+1]
     tri.extend([(a,b,d),(a,d,c)] if rev else [(a,d,b),(a,c,d)])
 return np.array(coords),np.array(faces),np.array(tri)
COORD,FACE,F=cube()
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-30)
D=unit(COORD.astype(float))
def geometry(kind,seed):
 x,y,z=D.T;th=np.arctan2(y,x);ph=np.arccos(z);rng=np.random.default_rng(300+seed)
 if kind=='armor':
  radial=1+.035*np.cos(14*th)*np.sin(ph)**6 + .055*np.exp(-((z-.36)/.07)**2)+.04*np.exp(-((z+.35)/.08)**2)
  radial+=.022*np.sin(11*x+9*z+seed)*np.cos(13*y-2*z)
  radial-=.05*np.exp(-((x-.65-.04*seed)/.13)**2-((y-.42)/.18)**2-((z-.58)/.17)**2)
  P=D*radial[:,None]*np.array([.22,.145,.26]);P[:,0]+=.012*y*z;P[:,1]+=.009*x*z*z
 elif kind=='sculpt':
  radial=1+.1*np.sin(5*x+4*y)*np.cos(6*z+seed)+.045*np.cos(15*x+12*z)*np.sin(12*y)
  P=D*radial[:,None]*np.array([.2,.18,.22]);P[:,0]+=.018*np.sin(4*y+z)*x;P[:,2]+=.012*np.sin(9*x*y+z)
 elif kind=='fold':
  radial=1+.15*np.sin(7*x+seed)*np.cos(6*y-2*z)+.06*np.tanh(5*np.sin(14*z+3*x))
  P=D*radial[:,None]*np.array([.23,.16,.20]);P[:,1]+=.025*np.sin(7*x+z)*x
 elif kind=='rough_safe':
  radial=1+.012*rng.normal(size=len(D));P=D*radial[:,None]*np.array([.22,.18,.23])
 else:
  radial=1+.02*rng.normal(size=len(D));P=D*radial[:,None]*np.array([.22,.18,.23]);P+=rng.normal(scale=.001,size=P.shape)
 P=P.astype(np.float32).astype(float)
 return P
def facen(P):
 # Godot clockwise outward.
 return unit(np.cross(P[F[:,2]]-P[F[:,0]],P[F[:,1]]-P[F[:,0]]))
def smoothn(P):
 cross=np.cross(P[F[:,2]]-P[F[:,0]],P[F[:,1]]-P[F[:,0]])
 n=np.zeros_like(P)
 for i in range(3):np.add.at(n,F[:,i],cross)
 return unit(n)
def quant(P,bits):
 lo=P.min(0).astype(np.float32);extent=(P.max(0)-lo).astype(np.float32)
 q=np.clip(np.rint((P-lo)/extent*((1<<bits)-1)),0,(1<<bits)-1).astype(np.int64)
 dec=(lo+q.astype(np.float32)/np.float32((1<<bits)-1)*extent).astype(float)
 return q,dec,lo,extent
def quality(P,Q):
 n=facen(P);m=facen(Q);a=np.degrees(np.arctan2(np.linalg.norm(np.cross(n,m),axis=1),np.sum(n*m,axis=1)))
 return float(np.linalg.norm(P-Q,axis=1).max()),float(a.max()),float(np.quantile(a,.95))
def predictor(q,mode):
 # q shape [B+1,B+1,3]; support at 0,B or 0,B/2,B.
 t=np.arange(B+1,dtype=np.int64)
 if mode==1:
  w=np.stack([B-t,t],1);c=q[np.ix_([0,B],[0,B])];den=B*B
 else:
  m=B//2;w=np.stack([2*(t-m)*(t-B),-4*t*(t-B),2*t*(t-m)],1);c=q[np.ix_([0,m,B],[0,m,B])];den=B**4
 n=np.einsum('ia,jb,abc->ijc',w,w,c)
 assert np.max(np.abs(n))<2**31
 return (n+den//2)//den
def sw(r):
 out=[]
 for j in range(3):
  a=int(r[...,j].min());b=int(r[...,j].max())
  if a==b==0:out.append(0);continue
  for w in range(1,33):
   if a>=-(1<<(w-1)) and b<(1<<(w-1)):out.append(w);break
 return out
def payload(r,width):
 bit=0;count=0;by=bytearray()
 for v in r.reshape(-1,3):
  for j,w in enumerate(width):
   if not w:continue
   bit|=(int(v[j])&((1<<w)-1))<<count;count+=w
   while count>=8:by.append(bit&255);bit>>=8;count-=8
 if count:by.append(bit&255)
 by.extend(b'\0'*((-len(by))%4));return bytes(by)
def unpack(by,width,num,signed):
 p=0;buf=int.from_bytes(by,'little');out=np.zeros((num,3),np.int64)
 for i in range(num):
  for j,w in enumerate(width):
   if w:
    r=(buf>>p)&((1<<w)-1);p+=w
    if signed and r&(1<<(w-1)):r-=1<<w
    out[i,j]=r
 return out
def encode(q,bits,allowed,lo,extent):
 # one packed residual stream per face patch; internal boundaries owned by next patch except final row/column.
 # Duplicated cube-face seams in streams are byte overhead; all decoded integer positions equal canonical global ID.
 controls_step=B//2 if 2 in allowed else B
 control=q[FACE[:,::controls_step,::controls_step]].astype('<u2')
 meta=bytearray();data=bytearray();decoded=np.full((6,N+1,N+1,3),-1,np.int64);modes=[0]*3;maxwidth=0
 for f in range(6):
  for a in range(0,N,B):
   for b in range(0,N,B):
    u=B+int(a+B==N);v=B+int(b+B==N)
    Q=q[FACE[f,a:a+B+1,b:b+B+1]]
    opts=[(0,[bits if np.any(Q[:u,:v,k]) else 0 for k in range(3)],Q[:u,:v])]
    for mode in allowed:
     r=Q-predictor(Q,mode);r=r[:u,:v];opts.append((mode,sw(r),r))
    mode,width,r=min(opts,key=lambda x:((u*v*sum(x[1])+31)//32*4,x[0]))
    by=payload(r,width)
    meta.extend(struct.pack('<IBBBB',len(data),*width,mode));data.extend(by)
    modes[mode]+=1;maxwidth=max(maxwidth,*width)
 # Independent decoder uses only actual packed bytes and control lattice, not source q.
 k=0
 for f in range(6):
  for a in range(0,N,B):
   for b in range(0,N,B):
    u=B+int(a+B==N);v=B+int(b+B==N)
    off,wx,wy,wz,mode=struct.unpack_from('<IBBBB',meta,8*k);k+=1
    end=struct.unpack_from('<I',meta,8*k)[0] if k<len(meta)//8 else len(data)
    resid=unpack(data[off:end],[wx,wy,wz],u*v,mode!=0).reshape(u,v,3)
    if mode:
     step=B if mode==1 else B//2;grid=np.arange(0,B+1,step)
     C=np.zeros((B+1,B+1,3),np.int64)
     C[np.ix_(grid,grid)]=control[f][np.ix_((a+grid)//controls_step,(b+grid)//controls_step)]
     resid+=predictor(C,mode)[:u,:v]
    decoded[f,a:a+u,b:b+v]=resid
 assert np.array_equal(decoded,q[FACE])
 # Closed seam and every shared canonical ID identical.
 seam=0
 cache={}
 for f in range(6):
  for i in range(N+1):
   for j in range(N+1):
    if i in [0,N] or j in [0,N]:
     ix=FACE[f,i,j];r=tuple(decoded[f,i,j])
     if ix in cache:assert cache[ix]==r;seam+=1
     else:cache[ix]=r
 stream=struct.pack('<IIII',N,B,controls_step,bits)+lo.astype('<f4').tobytes()+extent.astype('<f4').tobytes()+control.tobytes()+bytes(meta)+bytes(data)+b'\0'*4
 return dict(bytes=len(stream),control_bytes=control.nbytes,meta_bytes=len(meta),payload_bytes=len(data)+4,mode_counts=modes,maxwidth=maxwidth,compressed_zlib=len(zlib.compress(stream,9)),seam_duplicates=seam),stream
def codec_file(name,q,bits,tri):
 used=np.unique(tri);remap=np.full(len(q),-1,int);remap[used]=np.arange(len(used));u=q[used]
 if bits<=10:
  data=(u[:,0]|(u[:,1]<<bits)|(u[:,2]<<(2*bits))).astype('<u4').tobytes();stride=4
 else:
  data=np.column_stack([u,np.zeros(len(u),int)]).astype('<u2').tobytes();stride=8
 fn=name+'.codec';open(fn,'wb').write(struct.pack('<III',len(used),stride,tri.size)+data+remap[tri].astype('<u4').tobytes())
 s=subprocess.check_output(['./codec',fn],text=True)
 vals=[x.split() for x in s.splitlines()]
 return dict(verts=len(used),stride=stride,canonical_vertex=int(vals[0][2]),canonical_index=int(vals[0][3]),optimized_vertex=int(vals[1][2]),optimized_index=int(vals[1][3]))
if __name__=='__main__':
 for kind in ['armor','sculpt','fold','rough','rough_safe']:
  for seed in range(2):
   P=geometry(kind,seed);n=smoothn(P)
   print(json.dumps(dict(kind=kind,seed=seed,positions=P.tolist(),normals=n.tolist(),indices=F.ravel().tolist())))

# CPU fixture generator. Run from the original vector study directory (see README).
import os,json,sys,struct,zlib,hashlib
import numpy as np
from study import *
from globaldir import globaldir,decode_float32
from guard import exact_error,exact_oblique
from render import native,geomnormal,camera,transform,codec
OUT=sys.argv[1] if len(sys.argv)>1 else 'fixture-assets'
os.makedirs(OUT,exist_ok=True)
def packed(q,b):return bits(q,b)
def unpack(p,b,shape):
 if not b:return np.zeros(shape,np.int32)
 a=np.unpackbits(np.frombuffer(p,np.uint8),bitorder='little')[:np.prod(shape)*b].reshape(-1,b)
 q=a.astype(np.int32)@(1<<np.arange(b,dtype=np.int32));return np.where(q >= (1<<(b-1)),q-(1<<b),q).reshape(shape)
def stream(parts,meta,path):
 p=b''.join(packed(q,b) for q,b in parts)+meta
 open(path,'wb').write(p)
 off=0;out=[]
 for q,b in parts:
  n=(q.size*b+7)//8;r=unpack(p[off:off+n],b,q.shape);assert np.array_equal(q,r);out.append(r);off+=n
 return p,out,np.frombuffer(p[off:],dtype='<f4').copy()
def global_stream(u,v,D,k,hb,b):
 X,sz,par=globaldir(u,v,D,hb,b);hq,hs,c,I,s=par
 path=f'{OUT}/{k}.global.bin'
 p,(Q,R),m=stream([(hq,hb),(I,b)],hs.astype('<f4').tobytes()+c.astype('<f4').tobytes()+s.astype('<f4').tobytes(),path);assert len(p)==sz['raw']
 result=decode_float32(u,v,(Q,m[0],m[1:19].reshape(9,2),R,m[19:]),hb,b)
 return result,len(p),sz['zlib']
def chart_stream(u,v,D,k,b):
 h,hq,hs=qs(D[...,2],16);xy=D[...,:2];edge=np.ones((M,M),bool)
 for i in [0,N//2]:
  for j in [0,N//2]:edge[i+1:i+N//2,j+1:j+N//2]=False
 _,edgeI,es=qs(xy[edge].reshape(-1,1,2),16,np.max(abs(xy),axis=(0,1)).astype(np.float32))
 parts=[(hq,16),(edgeI.reshape(-1,2),16)];meta=[hs.astype('<f4').tobytes(),es.astype('<f4').tobytes()]
 for i in [0,N//2]:
  for j in [0,N//2]:
   sl=(slice(i,i+N//2+1),slice(j,j+N//2+1));U=u[sl];V=v[sl]
   c=np.linalg.lstsq(design(U,V,D[sl][...,2]).reshape(-1,9),xy[sl].reshape(-1,2),rcond=1e-10)[0].astype(np.float32).astype(float)
   E=design(U,V,h[sl])@c;r=xy[sl][1:-1,1:-1]-E[1:-1,1:-1];_,I,s=qs(r,b)
   parts.append((I,b));meta.extend([c.astype('<f4').tobytes(),s.astype('<f4').tobytes()])
 p,Z,m=stream(parts,b''.join(meta),f'{OUT}/{k}.chart.bin')
 out=np.zeros_like(D);H=Z[0].astype(float)*m[0]/32767;out[...,2]=H;out[edge,:2]=Z[1].astype(float)*m[1:3]/32767
 j0=2
 for i in [0,N//2]:
  for j in [0,N//2]:
   sl=(slice(i+1,i+N//2),slice(j+1,j+N//2));o=3+(j0-2)*20
   p0=design(u[sl],v[sl],H[sl])@m[o:o+18].reshape(9,2)
   if b:p0+=Z[j0].astype(float)*m[o+18:o+20]/((1<<(b-1))-1)
   out[sl][:,:,:2]=p0;j0+=1
 X,st=candidate(u,v,D,b);assert np.max(abs(X-out))<1e-12 and len(p)==st['raw']
 return out,len(p),st['zlib']
def write_mesh(k,lab,p,n,f,out):
 path=f'{OUT}/{k}.{lab}.meshbin';p=np.asarray(p,np.float32).reshape(-1,3);n=np.asarray(n,np.float32).reshape(-1,3);f=np.asarray(f,np.uint32).reshape(-1,3)
 with open(path,'wb')as a:
  a.write(struct.pack('<II',len(p),len(f)));a.write(p.astype('<f4').tobytes());a.write(n.astype('<f4').tobytes());a.write(f[:,[0,2,1]].astype('<u4').tobytes())
 row=dict(method=lab,vertices=len(p),triangles=len(f),expanded_file_bytes=os.path.getsize(path),position_normal_index_proxy=24*len(p)+12*len(f),index16_proxy=24*len(p)+6*len(f))
 out.append(row);return p,n,f
def run(k):
 u,v,B,D,P,F,ob=source(k);Nn,_=geomnormal(P,F);hb=12;rb=0 if k=='ornate' else 4;rows=[]
 G,gsize,gzip=global_stream(u,v,D,k,hb,rb);Q=(B.astype(np.float32)+G).astype(float);C,csize,czip=chart_stream(u,v,D,k,rb);C=B+C
 for V in (Q,C):
  assert exact_error(P,V,F)['certified'] and exact_oblique(V,ob)['certified']
 models={}
 def add(lab,V,source_raw=None,source_zip=None):
  n,_=geomnormal(V,F);models[lab]=write_mesh(k,lab,V,n,F,rows);rows[-1].update(source_raw=source_raw,source_zlib=source_zip,**metrics(P,V,F))
 add('ref',P);add('global',Q,gsize,gzip);add('chart',C,csize,czip)
 # Match raw compact source bytes, preserving true dense-grid topology for direct/SVD.
 for b in [4,5,6,7,8,10,12,16]:
  X,z=gridpack(D,b)
  if z['raw']<=gsize: direct=(X,z,b)
  if b==12:add('vector12',B+X,z['raw'],z['zlib'])
 X,z,b=direct;add('vector_budget',B+X,z['raw'],z['zlib'])
 rank=max(1,gsize//(M*4*2));X,z=svd(D,rank,16);add('svd_budget',B+X,z['raw'],z['zlib'])
 # actual native meshoptimizer simplification, explicit byte cost model 16B vertex+6B tri.
 target=max(512,int(gsize/14));p,n,f=native(P,Nn,F,target,k+'.fixture_native')
 while len(p)*16+len(f)*6>gsize and target>512:
  target=max(512,int(target*.9));p,n,f=native(P,Nn,F,target,k+'.fixture_native')
 models['native_budget']=write_mesh(k,'native_budget',p,n,f,rows);rows[-1].update(source_raw=len(p)*16+len(f)*6,source_zlib=None)
 # actual meshopt codec position buffer as prior pinned test; expanded dense normal buffers not included in codec size.
 X,z=fullpos(P,16);add('meshopt_q16',X,codec(P),None)
 for ci in range(4):
  for fr,t in enumerate(np.linspace(0,1,4)):
   eye,Z=camera(t,ci)
   with open(f'{OUT}/{k}.{ci}.{fr}.txt','w')as f:
    f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,Z.ravel()))+'\n')
    for lab,A in models.items():
     p,n,T=transform(A,t);f.write(f'{lab} {len(p)} {len(T)}\n');np.savetxt(f,np.c_[p,n],fmt='%.10g');np.savetxt(f,T[:,[0,2,1]],fmt='%d')
 return rows
results={k:run(k)for k in ('ornate','ornate_chip')}
print(json.dumps(results,indent=2))
open(f'{OUT}/manifest.json','w').write(json.dumps(results,indent=2))

import numpy as np, json, struct, hashlib, sys, os
from study import *
from globaldir import decode_float32
from guard import exact_error,exact_oblique
root=sys.argv[1];out=sys.argv[2];os.makedirs(out,exist_ok=True)
def read_bits(p,b,n):
 if b==0:return np.zeros(n,np.int32)
 x=np.unpackbits(np.frombuffer(p,np.uint8),bitorder='little')[:b*n].reshape(n,b)
 q=x.astype(np.int32)@(1<<np.arange(b,dtype=np.int32));return np.where(q >= (1<<(b-1)),q-(1<<b),q)
def write(n,b):
 open(os.path.join(out,n),'wb').write(b)
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def wordstream(q,hb):
 q=np.asarray(q,np.uint32).flatten()
 v=((q[:,None]>>np.arange(hb,dtype=np.uint32))&1).astype(np.uint8)
 p=np.packbits(v.ravel(),bitorder='little').tobytes()
 padded=p+b'\0'*((-len(p))%1024);w=np.frombuffer(padded,dtype='<u4')
 # model exact shader word shifts including crossing words
 idx=np.arange(q.size)*hb;offset=idx%32;word=idx//32
 a=w[word].astype(np.uint64)>>offset.astype(np.uint64);cross=(offset+hb)>32
 a[cross]|=w[word[cross]+1].astype(np.uint64)<<(32-offset[cross]).astype(np.uint64)
 assert np.all((a&((1<<hb)-1))==q)
 return padded,int(np.sum(cross))
def oct_encode(n):
 a=n/np.sum(abs(n),axis=-1,keepdims=True);o=a[:,:2].copy();neg=a[:,2]<0
 o[neg]=(1-abs(o[neg,::-1]))*np.where(o[neg]>=0,1,-1)
 q=np.rint((o*.5+.5)*255).astype(np.uint8);z=q.astype(np.float32)/np.float32(255)*2-1
 a=np.c_[z,1-np.sum(abs(z),axis=-1)];neg=a[:,2]<0
 a[neg,:2]=(1-abs(a[neg,:2][:,::-1]))*np.where(a[neg,:2]>=0,1,-1)
 return q,unit(a)
def normal_ring(P):
 Q=P.astype(np.float32);n=np.zeros_like(Q);U,V=np.indices((M,M));ring=[(1,0),(1,1),(0,1),(-1,0),(-1,-1),(0,-1)]
 es=[];valid=[]
 for i,j in ring:
  u=U+i;v=V+j;ok=(u>=0)&(v>=0)&(u<N+1)&(v<N+1);valid.append(ok);a=np.zeros_like(Q);a[ok]=Q[u[ok],v[ok]]-Q[ok];es.append(a)
 for j in range(6):
  k=(j+1)%6;ok=valid[j]&valid[k];n[ok]+=np.cross(es[j][ok],es[k][ok])
 return unit(n).reshape(-1,3)
def ang(a,b):
 a=unit(a.astype(float));b=unit(b.astype(float));z=np.degrees(np.arccos(np.clip(np.sum(a*b,axis=1),-1,1)))
 return dict(p95=float(np.percentile(z,95)),max=float(z.max()))
def run(k):
 u,v,B,D,P,F,ob=source(k);nref,_=geomnormal(P,F)
 raw=open(os.path.join(root,k+'.global.bin'),'rb').read();b=0 if k=='ornate' else 4;nn=M*M;hbytes=(nn*12+7)//8;rbytes=(nn*2*b+7)//8
 hq=read_bits(raw[:hbytes],12,nn).reshape(M,M);r=read_bits(raw[hbytes:hbytes+rbytes],b,nn*2).reshape(M,M,2)
 meta=np.frombuffer(raw[hbytes+rbytes:],dtype='<f4');scale=meta[0];c=meta[1:19].reshape(9,2);rs=meta[19:21]
 q=(hq&4095).astype(np.uint32)
 if b:q|=(((r[...,0]&15)<<12)|((r[...,1]&15)<<16)).astype(np.uint32)
 tex,cross=wordstream(q,12+2*b)
 regular=q.astype('<u2').tobytes() if b==0 else q.astype('<u4').tobytes()
 # packed result from exact previously archived payload, same arithmetic as shader
 d=decode_float32(u,v,(hq,scale,c,r,rs),12,b);V=(B.astype(np.float32)+d).astype(float)
 # shader base recomputes from q, not uploaded B. Model F32 terms.
 uv=np.stack([u,v],-1).astype(np.float32);base=np.concatenate([(uv-.5)*np.array([W,H],np.float32),np.zeros((M,M,1),np.float32)],-1)
 V=(base+d).astype(float)
 assert exact_error(P,V,F)['certified'] and exact_oblique(V,ob)['certified']
 nr=normal_ring(V);ng,_=geomnormal(V,F);qnormal,no=oct_encode(ng)
 # Strong conventional high quality direct texture half float RGBAH (8 bytes/texel).
 direct=np.concatenate([D,np.zeros((M,M,1))],-1).astype('<f2')
 vd=(base+direct[...,:3].astype(np.float32)).astype(float)
 nd=normal_ring(vd);dp=metrics(P,vd,F)
 # Store actual dense float32 mesh and baseline for native Godot predecoded path.
 row=dict(kind=k,packed=write(k+'.packed.rgba8',tex),regular=write(k+'.regular',regular),cross_vertices=cross,bits=12+2*b,coeff=c.tolist(),scale=float(scale),residual_scale=rs.tolist(),source_file_bytes=len(raw),normal=write(k+'.normal.rg8',qnormal.tobytes()),direct=write(k+'.direct.rgba_half',direct.tobytes()),position=metrics(P,V,F),area_normal_shader_vs_model=ang(nr,ng),area_normal_vs_reference=ang(nr,nref),oct_vs_model=ang(no,ng),oct_vs_reference=ang(no,nref),ordinary_half_position=dp,ordinary_half_normal_vs_ref=ang(nd,nref))
 return row
rows=[run(k) for k in ['ornate','ornate_chip']]
open(os.path.join(out,'manifest.json'),'w').write(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))

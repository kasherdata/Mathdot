import numpy as np, json, os,sys
from study import *
from globaldir import decode_float32
from guard import exact_error,exact_oblique
from scipy.optimize import minimize_scalar
ROOT=sys.argv[1];OUT=sys.argv[2];os.makedirs(OUT,exist_ok=True)
def read_bits(p,b,n):
 if not b:return np.zeros(n,np.int32)
 x=np.unpackbits(np.frombuffer(p,np.uint8),bitorder='little')[:b*n].reshape(n,b)
 q=x.astype(np.int32)@(1<<np.arange(b,dtype=np.int32));return np.where(q>=(1<<(b-1)),q-(1<<b),q)
def packed_input(k):
 u,v,B,D,P,F,ob=source(k);raw=open(os.path.join(ROOT,k+'.global.bin'),'rb').read();b=0 if k=='ornate' else 4;nn=M*M;hbytes=(nn*12+7)//8;rbytes=(nn*2*b+7)//8
 hq=read_bits(raw[:hbytes],12,nn).reshape(M,M);r=read_bits(raw[hbytes:hbytes+rbytes],b,nn*2).reshape(M,M,2);meta=np.frombuffer(raw[hbytes+rbytes:],dtype='<f4')
 scale=meta[0];c=meta[1:19].reshape(9,2);rs=meta[19:21]
 d=decode_float32(u,v,(hq,scale,c,r,rs),12,b)
 uv=np.stack([u,v],-1).astype(np.float32)
 base=np.concatenate([(uv-.5)*np.array([W,H],np.float32),np.zeros((M,M,1),np.float32)],-1)
 V=(base+d).astype(float);assert exact_error(P,V,F)['certified'] and exact_oblique(V,ob)['certified']
 q=(hq&4095).astype(np.uint32)
 if b:q|=(((r[...,0]&15)<<12)|((r[...,1]&15)<<16)).astype(np.uint32)
 return u,v,d[...,2],P,V,F,ob,c,q,meta,b
def angle(a,b):
 a=unit(a.astype(float));b=unit(b.astype(float));return np.degrees(np.arccos(np.clip(np.sum(a*b,axis=-1),-1,1)))
def summary(ref,decoded,n):
 a=angle(ref,n);b=angle(decoded,n);return dict(source_rms=float(np.sqrt(np.mean(a*a))),source_p95=float(np.percentile(a,95)),source_max=float(a.max()),decoded_p95=float(np.percentile(b,95)),decoded_max=float(b.max()),count_over_2=int(np.count_nonzero(a>2)))
def quant(a,bu,bv,limited):
 a=a.astype(np.float32);lo=np.min(a,axis=0) if limited else np.array([-1,-1],np.float32);hi=np.max(a,axis=0) if limited else np.array([1,1],np.float32);hi=np.maximum(hi,np.nextafter(lo,np.full_like(lo,np.float32(np.inf))))
 qmax=np.array([(1<<bu)-1,(1<<bv)-1],np.float32)
 q=np.clip(np.rint((a-lo)/(hi-lo)*qmax),0,qmax).astype(np.uint32);z=(q.astype(np.float32)/qmax)*(hi-lo)+lo
 return q,z,lo,hi
def oct_encode(n):
 a=n/np.sum(abs(n),axis=-1,keepdims=True);o=a[:,:2].copy();neg=a[:,2]<0
 o[neg]=(1-abs(o[neg,::-1]))*np.where(o[neg]>=0,1,-1)
 return o
def oct_decode(z):
 a=np.c_[z,1-np.sum(abs(z),axis=-1)];neg=a[:,2]<0
 a[neg,:2]=(1-abs(a[neg,:2][:,::-1]))*np.where(a[neg,:2]>=0,1,-1)
 return unit(a)
def basis(axis):
 z=unit(np.array(axis,float));x=unit(np.cross([0,1,0]if abs(z[1])<.99 else [1,0,0],z));y=np.cross(z,x);return np.stack([x,y,z],1).astype(np.float32)
def chart_encode(n,R,kind):
 a=n@R
 if kind=='hemioct':return a[:,:2]/np.sum(abs(a),axis=-1,keepdims=True)
 if kind=='lambert':return a[:,:2]/np.sqrt(np.maximum(1+a[:,2,None],1e-12))
 if kind=='stereo':return a[:,:2]/np.maximum(1+a[:,2,None],1e-12)
 if kind=='oct':return oct_encode(a)
 raise ValueError(kind)
def chart_decode(z,R,kind):
 if kind=='hemioct':a=unit(np.c_[z,1-np.sum(abs(z),axis=-1)])
 elif kind=='lambert':
  rr=np.sum(z*z,axis=-1);a=unit(np.c_[z*np.sqrt(np.maximum(2-rr[:,None],0)),1-rr])
 elif kind=='stereo':
  rr=np.sum(z*z,axis=-1);a=unit(np.c_[2*z,1-rr]/(1+rr[:,None]))
 else:a=oct_decode(z)
 return unit(a@R.T)
def effective_frame(u,v,h,c):
 u=u.astype(np.float32).ravel();v=v.astype(np.float32).ravel();h=h.astype(np.float32).ravel()
 C=c[3]+c[4]*u[:,None]+c[5]*v[:,None]+c[6]*(u*v)[:,None]+c[7]*(u*u)[:,None]+c[8]*(v*v)[:,None]
 Du=c[1]+h[:,None]*(c[4]+c[6]*v[:,None]+2*c[7]*u[:,None])
 Dv=c[2]+h[:,None]*(c[5]+c[6]*u[:,None]+2*c[8]*v[:,None])
 a=np.c_[Du+np.array([W,0],np.float32),np.zeros_like(u)]
 b=np.c_[Dv+np.array([0,H],np.float32),np.zeros_like(u)]
 d=np.c_[C,np.ones_like(u)]
 return a,b,d
def derivative_decode(a,b,d,s):
 return unit(np.cross(a+d*s[:,0,None],b+d*s[:,1,None]))
def run(k):
 u,v,h,P,V,F,ob,c,code,meta,rb=packed_input(k);ref,_=geomnormal(P,F);n,_=geomnormal(V,F);rows=[];best={}
 def add(label,bu,bv,nn,params,qs):
  row=dict(kind=k,method=label,bu=bu,bv=bv,**summary(ref,n,nn))
  rows.append(row)
  if bu+bv not in best or row['source_max']<best[bu+bv][0]['source_max']:best[bu+bv]=(row,params,qs,nn)
 R=basis([ob[0],ob[1],1])
 # Actual hemisphere margin and source validity
 hemi=n@R[:,2];print(json.dumps(dict(kind=k,method='axis_guard',min_dot=float(hemi.min()),count_nonpositive=int(np.count_nonzero(hemi<=0)))),flush=True)
 # Ordinary global oct and hemisphere-local adaptive coordinate mappings with all bit splits.
 for total in [10,12,14,16,18,20]:
  for bu in range(max(4,total-12),min(12,total-4)+1):
   bv=total-bu
   for label,r in [('oct',np.eye(3,dtype=np.float32)),('hemioct',R),('lambert',R),('stereo',R)]:
    z=chart_encode(n,r,label)
    for limited in [False,True]:
     Q,x,lo,hi=quant(z,bu,bv,limited);nn=chart_decode(x,r,label)
     add(label+('_bounds'if limited else ''),bu,bv,nn,dict(chart=label,basis=r.tolist(),lo=lo.tolist(),hi=hi.tolist()),Q)
 # Analytic Jacobian exact effective gradients; even residual data's normals are represented as slopes if d dot n>0.
 a,b,d=effective_frame(u,v,h,c);den=np.sum(n*d,axis=-1)
 print(json.dumps(dict(kind=k,method='effective_guard',den_min=float(den.min()),den_max=float(den.max()),count_nonpositive=int(np.sum(den<=0)))),flush=True)
 s=-np.stack([np.sum(n*a,axis=-1),np.sum(n*b,axis=-1)],-1)/den[:,None]
 H=np.gradient(h,1/N,1/N,edge_order=1);actual=np.stack(H,-1).reshape(-1,2)
 for lab,z in [('effective_exact',s),('analytic_central',actual)]:
  nn=derivative_decode(a,b,d,z);print(json.dumps(dict(kind=k,method=lab,**summary(ref,n,nn))),flush=True)
 for total in [10,12,14,16,18,20]:
  for bu in range(max(4,total-12),min(12,total-4)+1):
   bv=total-bu
   for typ,grad in [('effective',s),('analytic',actual)]:
    for scale in [0.03,.1,.3,1.,3.,10.]:
     z=np.arcsinh(grad/scale)
     Q,x,lo,hi=quant(z,bu,bv,True);nn=derivative_decode(a,b,d,np.sinh(x)*scale)
     add(typ+'_asinh_'+str(scale),bu,bv,nn,dict(chart=typ,scale=scale,lo=lo.tolist(),hi=hi.tolist()),Q)
 # Exact source normal vs strongest RG8 ordinary storage baseline, packed one-fetch bit allocation.
 for row in rows: print(json.dumps(row),flush=True)
 for total in [12,14,16,18,20]:
  row,params,Q,nn=best[total];print(json.dumps(dict(kind=k,method='best',total=total,**{x:y for x,y in row.items()if x not in ('kind','method')},chosen=row['method'],params=params)),flush=True)
  if total+(12+rb*2)<=32:
   q=code.ravel().astype(np.uint32)|(Q[:,0]<<(12+rb*2))|(Q[:,1]<<(12+rb*2+row['bu']))
   q.astype('<u4').tofile(os.path.join(OUT,k+'.'+str(total)+'.rgba8'))
   with open(os.path.join(OUT,k+'.'+str(total)+'.json'),'w')as f:json.dump(dict(row=row,params=params,meta=meta.tolist(),posbits=12+rb*2),f)
   assert np.array_equal((q>>(12+rb*2))&((1<<row['bu'])-1),Q[:,0]) and np.array_equal(q>>(12+rb*2+row['bu']),Q[:,1])
 return best
if __name__=='__main__':
 for k in ['ornate','ornate_chip']:run(k)

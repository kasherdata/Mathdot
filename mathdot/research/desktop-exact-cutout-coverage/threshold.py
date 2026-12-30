"""Threshold stress and exact 8-bit fractional-weight model. No GPU or native sampler claim."""
import sys,runpy,json
from pathlib import Path
import numpy as np
P=Path(sys.argv[1]).resolve();sys.argv=['main.py','library',str(P)]
g=runpy.run_path(str(P/'main.py'));R=g['R'];N=128
rng=np.random.default_rng(515)
def targeted(M):
 uv=[];lod=[]
 for l in range(7):
  A=M[l][:,:,8];n=len(A)
  p=rng.integers(0,n,(10000,2));x,y=p.T;v=rng.random(len(x)).astype(np.float32).astype(float)
  a=A[y,x]*(1-v)+A[(y+1)%n,x]*v;b=A[y,(x+1)%n]*(1-v)+A[(y+1)%n,(x+1)%n]*v
  ok=(abs(b-a)>1e-9)&((a-.5)*(b-.5)<=0)
  f=np.divide(.5-a,b-a,out=np.zeros_like(a),where=abs(b-a)>1e-9)
  ok&=(f>=0)&(f<=1)
  u=(x[ok]+.5+f[ok])/n;w=(y[ok]+.5+v[ok])/n
  u=u.astype(np.float32);w=w.astype(np.float32)
  for t in [u,np.nextafter(u,np.float32(-np.inf)),np.nextafter(u,np.float32(np.inf))]:
   uv.append(np.stack((t,w),-1));lod.append(np.full(len(t),l,np.float32))
 # Trilinear crossing solve in lod across adjacent mip levels, near f32 tie.
 p=rng.random((20000,2)).astype(np.float32);l=rng.integers(0,7,len(p));a=R.tri(M,p,l)[:,8];b=R.tri(M,p,l+1)[:,8]
 ok=(abs(b-a)>1e-9)&((a-.5)*(b-.5)<=0);f=np.divide(.5-a,b-a,out=np.zeros_like(a),where=abs(b-a)>1e-9);ok&=(f>=0)&(f<=1)
 h=(l[ok]+f[ok]).astype(np.float32)
 for q in [h,np.nextafter(h,np.float32(-np.inf)),np.nextafter(h,np.float32(np.inf))]:uv.append(p[ok]);lod.append(q)
 return np.concatenate(uv),np.concatenate(lod)
def accum(M,uv,lod):
 uv=np.asarray(uv,np.float32);lod=np.clip(np.asarray(lod,np.float32),0,7);L=np.floor(lod).astype(int);z=np.floor((lod-L.astype(np.float32))*np.float32(256)+np.float32(.5)).astype(np.uint64)
 A=np.zeros(len(uv),np.uint64);B=A.copy();points=[]
 def one(l,v):
  n=N>>l;w=v*np.float32(n)-np.float32(.5);i=np.floor(w).astype(int);f=np.floor((w-i.astype(np.float32))*np.float32(256)+np.float32(.5)).astype(np.uint64)
  fx,fy=f.T;x=i[:,0]%n;y=i[:,1]%n;x1=(x+1)%n;y1=(y+1)%n;C=np.rint(M[l][:,:,8]*(4**l)).astype(np.uint64)
  q=C[y,x]*(256-fx)*(256-fy)+C[y,x1]*fx*(256-fy)+C[y1,x]*(256-fx)*fy+C[y1,x1]*fx*fy
  assert q.max(initial=0)<=2**30
  return q*np.uint64(1<<(14-2*l))
 for l in range(8):
  m=L==l
  if m.any():A[m]=one(l,uv[m]);B[m]=one(min(7,l+1),uv[m])
 # Emulate two uint32 products with umulExtended, then exact carry. Max value <=2^38.
 a=A*(256-z);b=B*z;al=a&0xffffffff;bl=b&0xffffffff;lo=(al+bl)&0xffffffff;carry=(lo<al).astype(np.uint64);hi=(a>>32)+(b>>32)+carry
 ans=(hi<<32)|lo
 assert np.array_equal(ans,a+b)
 assert ans.max(initial=0)<=2**38
 jj=np.random.default_rng(7).integers(0,len(A),min(4096,len(A)))
 for j in jj:assert int(ans[j])==int(A[j])*(256-int(z[j]))+int(B[j])*int(z[j])
 return ans
out={}
for k in g['MASKS'][:-1]:
 M=R.chain(g['source'](k));uv,lod=targeted(M)
 a,b=g['float32_alpha'](M,uv,lod);bad=(a>=.5)!=(b>=.5);unc=abs(a-.5)<=2e-6
 u=np.concatenate((uv,g['UV'].astype(np.float32)));l=np.concatenate((lod,g['LOD'].astype(np.float32)));p=accum(M,u,l)
 common=2**38;truth=R.tri(M,u.astype(float),l.astype(float))[:,8];approx=p.astype(float)/common
 # The exact integer result is exact for *declared fixed weights* only, not continuous truth.
 # Aniso eight taps, same fixed coordinate convention; sum fits 41 bits.
 samples=[];tc=[];D=g['D'];U=g['UV'].astype(np.float32);L=g['LOD'].astype(np.float32)
 for t in (np.arange(8)+.5)/8-.5:
  q=U+(t*D*(2**L*8/N)[:,None]).astype(np.float32);samples.append(accum(M,q,L));tc.append(R.tri(M,q.astype(float),L.astype(float))[:,8])
 s=np.sum(samples,axis=0,dtype=np.uint64);assert s.max(initial=0)<=2**41
 ts=np.mean(tc,axis=0);an=s.astype(float)/(8*common)
 d={'targeted_queries':len(uv),'float32_max_abs':float(np.max(abs(a.astype(float)-b),initial=0)),'float32_class_mismatches':int(bad.sum()),'float32_mismatches_outside_diagnostic_band':int(np.sum(bad&~unc)),'target_near_half_continuous_2e-6':int(np.sum(abs(b-.5)<=2e-6)),'fixed_queries':len(p),'fixed_int_model_mismatches':0,'fixed_max_abs_vs_continuous':float(np.max(abs(approx-truth))),'fixed_class_mismatches_vs_continuous':int(np.sum((p>=2**37)!=(truth>=.5))),'fixed_random_only_class_mismatches_vs_continuous':int(np.sum((p[-4096:]>=2**37)!=(truth[-4096:]>=.5))),'fixed_aniso8_queries':len(an),'fixed_aniso8_class_mismatches_vs_continuous':int(np.sum((s>=2**40)!=(ts>=.5))),'fixed_aniso8_max_abs_vs_continuous':float(np.max(abs(an-ts)))}
 out[k]=d;print(k,d,flush=True)
(P/'threshold-stress.json').write_text(json.dumps(out,indent=2))

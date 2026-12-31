"""Float32 post-sampler arithmetic diagnostic (not actual GPU arithmetic/FMA)."""
from generate import *
f=np.float32
def calc(C,V,L):
 V=V.astype(f);L=L.astype(f);C={k:a.astype(f) for k,a in C.items()}
 al=f(AL);d=f(D);pi=f(PI)
 def h(mu):
  x=f(1)-np.clip(mu,f(0),f(1))
  return max(f(0),al-x*(f(.0571085289)+x*(f(.491881867)+x*(f(-.332181442)+x*f(.0714429953)))))
 S=f(np.dot(V,L)-V[1]*L[1]);S=S/max(V[1],L[1],f(1e-7)) if S>0 else S
 H=h(L[1])*h(V[1]);m=C['m'][:3];u=C['U'][:3];t=C['T'][:3];c=C['c'][:3];b=C['base']
 K32=lambda c,m:m*(c-d*m)/(d*(f(1)-d*m))
 mu=L[1]/pi;m0=b[:3]*b[3]/(f(1)+al*b[3])
 exact=(u+m*(f(1)+S)+t*H)*mu
 six=(np.maximum(c-al*m,f(0))+m*S+K32(c,m)*H)*mu
 ordinary=(b[:3]*(f(1)/(f(1)+al*b[3]))+m0*S+K32(b[:3],m0)*H)*mu
 fd90=b[3]*(f(1)+np.dot(V,L))-f(.5)
 fn=lambda x:(f(1)-x)**f(5)
 native=b[:3]*(f(1)+fd90*fn(V[1]))*(f(1)+fd90*fn(L[1]))*mu
 return np.stack([exact,six,ordinary,native])
def run():
 raw,exact,packed,gates=build();rng=np.random.default_rng(991);errs=[]
 for j in range(len(NAMES)):
  for i in range(448):
   uv=rng.uniform(-2,3,2).astype(f).astype(float);lod=float(f(rng.uniform(0,7)))
   V=direction(np.array(rng.uniform(.00001,1)),np.array(rng.uniform(0,2*PI))).astype(f).astype(float);L=direction(np.array(rng.uniform(.00001,1)),np.array(rng.uniform(0,2*PI))).astype(f).astype(float)
   C={n:sample(packed[n][j],uv,lod,'nearest') for n in TEX}
   ref=evaluate_sample(C,V,L,False,True,True,False)[:,:3]
   P=calc(C,V,L);errs.append(np.max(abs(P-ref)))
 print('F32 post sample',len(errs),'max abs',max(errs),'p99',np.percentile(errs,99),'over .00010',np.count_nonzero(np.array(errs)>.00010))
if __name__=='__main__':run()

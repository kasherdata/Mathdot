"""Independent direct base-level footprint and float32 post-sampler arithmetic checks."""
from fixture_data import *
def direct_weight(uv,lod):
 W=np.zeros((SIZE,SIZE));k=int(np.floor(lod));t=lod-k
 for level,wl in [(k,1-t),(min(k+1,LEVELS-1),t)]:
  block=2**level;n=SIZE//block;p=(uv%1)*n-.5;i=np.floor(p).astype(int);w=p-i
  for yy in [0,1]:
   for xx in [0,1]:
    bx=((i[0]+xx)%n)*block;by=((i[1]+yy)%n)*block
    wt=(w[0] if xx else 1-w[0])*(w[1] if yy else 1-w[1])*wl/(block*block)
    W[by:by+block,bx:bx+block]+=wt
 return W
f=np.float32
def eval32(B,c,V,L,furnace):
 B=f(B);c=c.astype(f);V=V.astype(f);L=L.astype(f);al=f(AL);d=f(D);pi=f(PI)
 def h(mu):
  x=f(1)-np.clip(mu,f(0),f(1))
  return max(f(0),al-x*(f(.0571085289)+x*(f(.491881867)+x*(f(-.332181442)+x*f(.0714429953)))))
 m=c*B;T=m/d if np.all(c==f(1)) else m*(c-d*m)/(d*(f(1)-d*m));ho=h(V[1])
 if furnace:
  hm=al-f(2)*(f(.0571085289)/f(6)+f(.491881867)/f(12)-f(.332181442)/f(20)+f(.0714429953)/f(30))
  return c-m*ho+T*ho*hm
 S=f(np.dot(V,L)-V[1]*L[1]);S=S/max(V[1],L[1],f(1e-7)) if S>0 else S
 return (c+m*(S-al)+T*h(L[1])*ho)*L[1]/pi
def run():
 Dc=decode(read_archive());_,ideal=inputs();rng=np.random.default_rng(131);errors=[];cert=0;max_direct=0;max_gate=0
 for j,r in enumerate(get_maps()):
  for i,color in enumerate(COLORS):
   c=np.array(color);M=components(r,np.broadcast_to(c,(SIZE,SIZE,3)))['T'];T=mips(M);bound=gate_bound(r,c)
   for k in range(32):
    uv=rng.uniform(-2,3,2);lod=rng.uniform(0,7);V=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)));L=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)))
    S,hi,ho=angular_model(V,L,h_exact);A=1/(1+AL*r);B=r*A;avg=1-D*B
    mi=B*hi;mo=B*ho;rho_ms=c*c*avg[...,None]/(1-c*(1-avg[...,None]))
    P=c*(A+B*S)[...,None]+rho_ms*(mi*mo/np.maximum(1e-30,1-avg))[...,None]
    W=direct_weight(uv,lod);direct=np.sum(W[...,None]*P,axis=(0,1))*L[1]/PI
    b=sample(ideal[j,'B'],uv,lod)[0]
    got=reference(b,sample(T,uv,lod),c,V,L,False);max_direct=max(max_direct,np.max(abs(direct-got)))
    err=np.max(abs(eval_single(b,c,V,L,False,True)-direct));max_gate=max(max_gate,err);cert+=int(err>bound+1e-12)
 print('direct base expansion 480 max closure',max_direct,'bound violations',cert,'max compact projected',max_gate)
 for j in range(3):
  for k in range(1024):
   uv=rng.uniform(-2,3,2).astype(f).astype(float);lod=float(f(rng.uniform(0,7)))
   V=direction(np.array(rng.uniform(.00001,1)),np.array(rng.uniform(0,2*PI))).astype(f).astype(float)
   L=direction(np.array(rng.uniform(.00001,1)),np.array(rng.uniform(0,2*PI))).astype(f).astype(float)
   c=np.array(COLORS[k%5],dtype=f).astype(float);r=sample(Dc[j,'r'],uv,lod,'nearest')[0];b=sample(Dc[j,'B'],uv,lod,'nearest')[0]
   B0=f(r)/(f(1)+f(AL)*f(r));B1=f(b)*f(BSCALE)
   e=np.array([eval_single(r/(1+AL*r),c,V,L,False),eval_single(b*BSCALE,c,V,L,False)])
   a=np.array([eval32(B0,c,V,L,False),eval32(B1,c,V,L,False)])
   errors.append(np.max(abs(e-a)))
 print('float32 post sampler',len(errors),'max abs',max(errors),'p99',np.percentile(errors,99),'over .00012',np.count_nonzero(np.array(errors)>.00012))
if __name__=='__main__':run()

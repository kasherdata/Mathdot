"""Conservative quantization of nonnegative EON basis; no extra shader divide."""
from closure import *
def floorhalf(x):
 h=x.astype(np.float16);return np.where(h.astype(float)>x,np.nextafter(h,np.float16(0)),h).astype(float)
def run():
 z,w=np.polynomial.legendre.leggauss(256);u=(z+1)/2;w=w/2
 v=np.linspace(0,1,257);S=np.sqrt(1-u*u)[None,:]*np.sqrt(1-v*v)[:,None]*(1/np.maximum(u[None,:],v[:,None])-1)/PI
 H=np.column_stack([np.ones(len(v)), S@(2*w*u), h_exact(v)*D]);Hpos=H.copy();Hpos[:,1]+=1
 rng=np.random.default_rng(771);mx=np.zeros(2);mn=np.ones(2);er=np.zeros(2)
 for i in range(1000):
  rr=rng.random(64);ww=rng.random(64);ww/=ww.sum()
  C=sum(t*coef(r,np.ones(3)) for t,r in zip(ww,rr));Cpos=C.copy();Cpos[0]-=Cpos[1]
  for j,T in enumerate([H@C.astype(np.float16).astype(float),Hpos@floorhalf(Cpos)]):
   mx[j]=max(mx[j],T.max());mn[j]=min(mn[j],T.min());er[j]=max(er[j],np.max(abs(T-H@C)))
 print('white half mixture 1000 profiles normal/positive floor max',mx,'min',mn,'max quant error',er)
 L=direction(rng.random(4096),rng.uniform(0,2*PI,4096));V=direction(rng.random(4096),rng.uniform(0,2*PI,4096));F=basis(V,L);P=F.copy();P[:,1]+=1
 M=[];viol=0
 for i in range(700):
  rr=rng.random(64);rho=rng.random((64,3));w=rng.random(64);w/=w.sum()
  C=sum(t*coef(r,c) for t,r,c in zip(w,rr,rho));Cpos=C.copy();Cpos[0]-=Cpos[1]
  R=evaluate(C,F)*L[:,1,None];A=evaluate(floorhalf(Cpos),P)*L[:,1,None]
  viol+=np.count_nonzero(A>R+1e-14);M.append(norm(A,R))
 print('floor half colored 700 mixtures',len(L)*700,'positive direction violations',viol,'median',np.median(M),'max',max(M))
if __name__=='__main__':run()

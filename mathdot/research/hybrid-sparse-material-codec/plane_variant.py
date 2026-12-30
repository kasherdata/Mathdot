import numpy as np, json
from math import ceil
import witness as w
old_choices=w.choices;old_decode=w.decode_payload
w.MODE[('plane',3)]=10;w.MODE[('plane',4)]=11
w.INV.update({10:('plane',3),11:('plane',4)})
def fit(X,weights,s,b):
 K=(1<<(b-1))-1;D=X.shape[1]
 y,x=np.mgrid[:s,:s];xyz=np.column_stack((np.ones(s*s),(2*x.ravel()-(s-1))/max(1,s-1),(2*y.ravel()-(s-1))/max(1,s-1)))
 coeff=np.linalg.lstsq(xyz,X,rcond=None)[0];mu=w.fmt(coeff[0])/255;P=np.clip(np.rint(coeff[1:]*127),-127,127)/127
 resid=X-(mu+xyz[:,1:]@P);_,_,V=np.linalg.svd(resid*weights,full_matrices=False);v=V[0]/weights;z=(resid*weights)@(v*weights);B=np.clip(np.rint(v*np.max(abs(z))*127),-127,127)/127
 grid=np.arange(-K,K+1);best=None
 for j in range(4):
  base=mu+xyz[:,1:]@P;Q=np.clip(base[:,None,:]+grid[None,:,None]/K*B[None,None,:],0,1)
  err=(((X[:,None,:]-Q)*weights)**2).sum(-1);ix=err.argmin(-1);loss=err[np.arange(len(X)),ix].sum()
  if best is None or loss<best[0]:best=(loss,mu.copy(),P.copy(),B.copy(),grid[ix].copy(),Q[np.arange(len(X)),ix].copy())
  A=np.column_stack((xyz,grid[ix]/K));C=np.linalg.lstsq(A,X,rcond=None)[0]
  mu=w.fmt(C[0])/255;P=np.clip(np.rint(C[1:3]*127),-127,127)/127;B=np.clip(np.rint(C[3]*127),-127,127)/127
 _,mu,P,B,q,Q=best
 pm=np.rint(mu*255).astype(np.uint8);pb=np.rint(np.vstack((P,B))*127).astype(np.int8)
 # Exact rational certificate for actual points: denominator 255*127*K*(s-1);
 # coordinate signed numerators x,y, quantized latent q.
 d=max(1,s-1);U=np.column_stack((2*x.ravel()-(s-1),2*y.ravel()-(s-1))).astype(np.int64)
 num=pm.astype(np.int64)*127*K*d+255*K*(U@pb[:2].astype(np.int64))+255*d*q[:,None]*pb[2].astype(np.int64)
 safe=bool(np.all(num>=0)&np.all(num<=255*127*K*d))
 h=pm.tobytes()+pb.tobytes()+bytes([int(safe)]);h+=bytes((-len(h))%4);return Q,h+w.pack_bits(q+K,b),safe
def choices(T,act,const,A4,A8,dim,s,x,y):
 C=old_choices(T,act,const,A4,A8,dim,s,x,y)
 if s>=4:
  X=T.reshape(-1,9)[:,act]
  for b in (3,4):
   Q,p,safe=fit(X,w.W[act],s,b)
   C.append(w.candidate(T,act,const,('plane',b),Q,p,safe))
 return C
def decode(p,mode,s,D,pix):
 if mode[0]!='plane':return old_decode(p,mode,s,D,pix)
 b=mode[1];K=(1<<(b-1))-1;hw=ceil((4*D+1)/4)*4
 mu=np.frombuffer(p[:D],np.uint8)/255;P=np.frombuffer(p[D:4*D],np.int8).reshape(3,D)/127
 y,x=divmod(pix,s);q=w.read_bits(p[hw:],pix*b,b)-K
 z=np.array([(2*x-(s-1))/max(1,s-1),(2*y-(s-1))/max(1,s-1),q/K])
 return np.clip(mu+z@P,0,1)
w.choices=choices;w.decode_payload=decode
if __name__=='__main__':
 import sys
 out={}
 for name,A in w.fixtures():
  if len(sys.argv)>1 and not any(k in name for k in sys.argv[1:]):continue
  R=w.run_fixture(name,A);out[name]=R
  print(name,[(m,None if x is None else (x['bytes'],round(x['trilinear']['shade'],5),x['modecounts'])) for m,x in R['hybrid'].items() if 'strict' in m],flush=True)
  print('ROW='+json.dumps({name:R}),flush=True)
 print('RESULTS='+json.dumps(out))

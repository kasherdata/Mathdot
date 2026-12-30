from response import *
def local_amp(sc,p):
 T=np.zeros((2,p['M'],3))
 for side in range(2):
  q=p['source']@(p['ij'][:,0]==side).astype(float)
  for ch in range(3):
   u=spsolve(sc['Az'][ch],q);T[side,:,ch]=p['out'][ch]@u
 return T
def map3(p,L):
 X=np.zeros(tuple(p['shape'])+(L.shape[1],));X[tuple(p['ij'].T)]=L;return X
def radial(d,h,kind):
 n=max(1,int(np.ceil(10*d/h)));n=min(n,2*max(20,20))
 x=np.arange(-n,n+1)*h;r=np.hypot(x[:,None],x[None,:])
 if kind=='burley':
  q=np.where(r>0,(np.exp(-r/d)+np.exp(-r/(3*d)))*h*h/(8*np.pi*d*np.maximum(r,1e-20)),0)
  a=h/np.sqrt(np.pi);q[n,n]=1-.25*np.exp(-a/d)-.75*np.exp(-a/(3*d))
 else:
  # strong 3-Gaussian profile, support widths 1:2:4. Rescale middle width.
  q=sum(w*np.exp(-r*r/(2*(d*k)**2))*h*h/(2*np.pi*(d*k)**2) for w,k in [(.45,.5),(.35,1.),(.20,2.5)])
 return q/q.sum()
def blur(A,mask,d,h,kind):
 k=radial(d,h,kind);den=np.maximum(1e-20,fftconvolve(mask.astype(float),k,mode='same'));return np.maximum(0,fftconvolve(A/den,k,mode='same'))*mask
def profilefit(sc,p,K,T,kind,train):
 mask=map3(p,np.ones((p['M'],1)))[...,0]>0;T0=np.stack([map3(p,T[s]) for s in range(2)]);h=sc['h']*2
 params=np.zeros((2,2,3))
 for src in range(2):
  for dst in range(2):
   for ch in range(3):
    a=[];b=[]
    for L in train:
     Ls=L.copy();Ls[p['ij'][:,0]!=src]=0;D=np.einsum('cij,jc->ic',K,Ls);A=map3(p,L)[src,:,:,ch]*T0[src,dst,:,:,ch];B=map3(p,D)[dst,:,:,ch]
     a.append(A);b.append(B)
    def loss(x):
     d=np.exp(x);return sum(np.linalg.norm(blur(A,mask[dst],d,h,kind)-B)**2 for A,B in zip(a,b))
    opt=minimize_scalar(loss,bounds=(np.log(.08),np.log(4.0)),method='bounded');params[src,dst,ch]=np.exp(opt.x)
 return params
def predict(sc,p,T,L,params,kind,order='local-first'):
 mask=map3(p,np.ones((p['M'],1)))[...,0]>0;T0=np.stack([map3(p,T[s]) for s in range(2)]);X=map3(p,L);Y=np.zeros_like(X);h=sc['h']*2
 for src in range(2):
  for dst in range(2):
   for ch in range(3):
    if order=='local-first':
     A=X[src,:,:,ch]*T0[src,dst,:,:,ch];Y[dst,:,:,ch]+=blur(A,mask[dst],params[src,dst,ch],h,kind)
    else:
     A=blur(X[src,:,:,ch],mask[src],params[src,dst,ch],h,kind);Y[dst,:,:,ch]+=A*T0[src,dst,:,:,ch]*mask[dst]
 return Y[tuple(p['ij'].T)]
def main():
 for kind in ['ear','posed','wax']:
  sc=domain(kind,.4);p=ports(sc,2);K=response(sc,p);T=local_amp(sc,p);nodes=tree(p);rows,st=compress(K,nodes,.025)
  train=[grouped(sc,p,c)[0] for c in ['front','back','white']];fits={k:profilefit(sc,p,K,T,k,train) for k in ['burley','gauss']}
  print('profile',kind,'fitted scales',fits,'mean groups',st[:,0].mean(),flush=True)
  for case in ['front','back','rim','pattern','white']:
   L,q,I=grouped(sc,p,case);u,it=full(sc,q);ref=projected(sc,p,u);D=np.einsum('cij,jc->ic',K,L);v,b=evalcomp(rows,nodes,L)
   for k,params in fits.items():
    a=predict(sc,p,T,L,params,k);b2=predict(sc,p,T,L,params,k,'blur-first');print(kind,case,k,'local-first error vs dense/actual',err(a,D),err(a,ref),'blur-first',err(b2,D),err(b2,ref),'reduced kernel',err(v,D),err(v,ref),'uniform group error',err(D,ref),'energy relative',a.sum(0)/np.maximum(1e-20,D.sum(0)),flush=True)
if __name__=='__main__':main()

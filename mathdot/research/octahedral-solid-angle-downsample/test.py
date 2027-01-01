import numpy as np, math, time
from numpy.polynomial.legendre import leggauss
def direction(u,v,b):
 x=(u-.5)*2/b;y=(v-.5)*2/b
 mx=abs(x)>=1;my=abs(y)>=1
 x=2*np.clip(x,-1,1)-x;y=2*np.clip(y,-1,1)-y
 x=np.where(my,-x,x);y=np.where(mx,-y,y)
 z=1-abs(x)-abs(y);t=np.maximum(-z,0)
 x=x-t*np.sign(x);y=y-t*np.sign(y)
 l=np.sqrt(x*x+y*y+z*z)
 return x/l,y/l,z/l,1/l**3
def colors(x,y,z,phase):
 a=.7*x+.5*y+.509901951*z
 c=.8*x-.6*y
 s=x*np.cos(phase)+z*np.sin(phase)
 return np.stack([np.ones_like(x),.5+.4*z,.5+.45*np.sin(12*s+6*y),.02+8*np.exp(220*(a-1)),.5+.45*np.sin(75*c+11*s),.025+2*np.exp(-400*(s-.45)**2),.15+.7*(s+.2*y>.1),.1+2*np.exp(12*(a-1))],axis=-1)
def points(n):return np.meshgrid((np.arange(n)+.5)/n,(np.arange(n)+.5)/n)
def sample(src,u,v):
 n=src.shape[0];fx=u*n-.5;fy=v*n-.5
 ix=np.floor(fx).astype(int);iy=np.floor(fy).astype(int);dx=(fx-ix)[...,None];dy=(fy-iy)[...,None]
 a,b=np.clip(ix,0,n-1),np.clip(ix+1,0,n-1);c,d=np.clip(iy,0,n-1),np.clip(iy+1,0,n-1)
 return (src[c,a]*(1-dx)+src[c,b]*dx)*(1-dy)+(src[d,a]*(1-dx)+src[d,b]*dx)*dy
def integrate(n,b,phase,order,src=None):
 nodes,weights=leggauss(order);u,v=points(n);acc=np.zeros((n,n,8));area=np.zeros((n,n))
 for i,x in enumerate(nodes):
  for j,y in enumerate(nodes):
   uu=u+x/(2*n);vv=v+y/(2*n);a,c,d,J=direction(uu,vv,b);W=weights[i]*weights[j]*J
   f=colors(a,c,d,phase) if src is None else sample(src,uu,vv)
   area+=W;acc+=f*W[...,None]
 return acc/area[...,None],area/(n*n*b*b)
def variants(src,n,b,child_area):
 u,v=points(n);s=[];ww=[];jj=[]
 for y in [-.375,.375]:
  for x in [-.375,.375]:
   uu=u+x/n;vv=v+y/n
   _,_,z,J=direction(uu,vv,b);s.append(sample(src,uu,vv));ww.append(1/(abs(z)+1)**3);jj.append(J)
 s=np.array(s);ww=np.array(ww);jj=np.array(jj)
 def combine(w):return np.sum(s*w[...,None],axis=0)
 w0=.5*ww/np.sum(ww,axis=0)+.125;w1=.5*jj/np.sum(jj,axis=0)+.125;w2=jj/np.sum(jj,axis=0)
 out=[combine(w0),combine(w1),combine(w2)]
 if src.shape[0]==2*n:
  a=child_area.reshape(n,2,n,2);h=src.reshape(n,2,n,2,8)
  out+=[h.mean(axis=(1,3)),np.sum(h*a[...,None],axis=(1,3))/np.sum(a,axis=(1,3))[...,None]]
 return out
def stats(out,ref,area,mask):
 # only unique square center (exclude mirrored padding); boundary fraction separately below
 d=(out-ref)[mask];w=area[mask];
 if not len(w):return np.full(8,np.nan),np.full(8,np.nan)
 return np.sqrt(np.sum(w[:,None]*d*d,axis=0)/sum(w)),np.sum(w[:,None]*d,axis=0)/sum(w)
def formatv(a):return ' '.join(f'{x:.6g}' for x in a)
if __name__=="__main__":
 print('channels const dipole moderate sun stripe ring step broad')
 for src_n,dst_n,b in [(320,160,.8),(80,40,.8),(20,10,.8),(10,5,.8),(5,2,.8),(160,80,.5),(96,40,.8333333333333334)]:
  print('stage',src_n,dst_n,'border_scale',b)
  for phase in [.127,1.183]:
   u,v=points(src_n);x,y,z,J=direction(u,v,b);src=colors(x,y,z,phase)
   # source center reference and area weights; use GL 8 and 16 for independent convergence (fold-aligned integrals not exact)
   _,child_area=integrate(src_n,b,phase,6)
   ref,area=integrate(dst_n,b,phase,16)
   low,_=integrate(dst_n,b,phase,8)
   u,v=points(dst_n)
   mask=(abs(u-.5)<b/2)&(abs(v-.5)<b/2)
   if not mask.any():continue
   baselines=variants(src,dst_n,b,child_area)
   # integrate the actual sampled bilinear signal as separate strong representable reference 
   recon,_=integrate(dst_n,b,phase,12,src=src)
   names=['source-shifted','exact-J-mixed-shifted','exact-J-shifted','center-uniform','center-area']
   print(' phase',phase,'unique_cells',mask.sum(),'area',area[mask].sum(),'quadrature_RMSE',formatv(stats(low,ref,area,mask)[0]))
   for name,out in list(zip(names,baselines))+[('bilinear-box-oracle',recon)]:
    e,bias=stats(out,ref,area,mask);er,_=stats(out,recon,area,mask)
    seam=(abs(abs(u-.5)+abs(v-.5)-b/2)<2/dst_n)&mask
    se,_=stats(out,ref,area,seam)
    pad=~mask
    pe,_=stats(out,ref,area,pad)
    print(name,'rmse',formatv(e),'signed_bias',formatv(bias),'bilin_rmse',formatv(er),'fold_rmse',formatv(se),'padding_rmse',formatv(pe))

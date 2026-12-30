from model import *
def rowprops(E,I):
 X,Y=coord(E,len(I));m=I.sum(1);mx=(I*X).sum(1)/np.maximum(m,1e-20);sx=np.sqrt(np.maximum(1e-6,(I*(X-mx[:,None])**2).sum(1)/np.maximum(m,1e-20)));M,mu,c=props(E,I)
 # rows outside support use global moments; low-support row smooths to prevent extreme scale.
 good=m>1e-5*m.max();mx=np.where(good,mx,mu[0]);sx=np.where(good,sx,np.sqrt(c[0,0]))
 return mx,np.clip(sx,E.radius/len(I),E.radius)
def bilinear(E,I,x,y):
 n=len(I);ix=(x/E.radius+1)*n/2-.5;iy=(y/E.radius+1)*n/2-.5
 return map_coordinates(I,[iy,ix],order=1,mode='constant',cval=0)
def warp(E,I,J,t,mode='global',renorm=False):
 if t<=0:return I.copy()
 if t>=1:return J.copy()
 X,Y=coord(E,len(I));a,ma,ca=props(E,I);b,mb,cb=props(E,J)
 sa=np.sqrt(np.maximum(np.diag(ca),.0001));sb=np.sqrt(np.maximum(np.diag(cb),.0001));mt=(1-t)*ma+t*mb;st=(1-t)*sa+t*sb
 ya=(Y-mt[1])*sa[1]/st[1]+ma[1];yb=(Y-mt[1])*sb[1]/st[1]+mb[1]
 if mode=='row':
  ra,xa=rowprops(E,I);rb,xb=rowprops(E,J)
  yy=coord(E,len(I))[1][:,0];p=np.interp(ya[:,0],yy,ra);q=np.interp(yb[:,0],yy,rb);u=np.interp(ya[:,0],yy,xa);v=np.interp(yb[:,0],yy,xb)
  m=(1-t)*p+t*q;s=(1-t)*u+t*v
  x1=(X-m[:,None])*u[:,None]/s[:,None]+p[:,None];x2=(X-m[:,None])*v[:,None]/s[:,None]+q[:,None]
  da=(u/s*sa[1]/st[1])[:,None];db=(v/s*sb[1]/st[1])[:,None]
 else:
  x1=(X-mt[0])*sa[0]/st[0]+ma[0];x2=(X-mt[0])*sb[0]/st[0]+mb[0];da=np.prod(sa/st);db=np.prod(sb/st)
 z=(1-t)*bilinear(E,I,x1,ya)*da+t*bilinear(E,J,x2,yb)*db
 if renorm:z*=((1-t)*a+t*b)/max(1e-20,z.sum())
 return z
def quantile_points(E,I,U):
 n=len(I);# piecewise constant row/cell probability over square, nonnegative
 P=I/np.maximum(I.sum(),1e-20);m=P.sum(1);cdf=np.r_[0,np.cumsum(m)];cdf[-1]=1.
 j=np.minimum(np.searchsorted(cdf,U[:,0],side='right')-1,n-1);fy=(U[:,0]-cdf[j])/np.maximum(m[j],1e-20);cx=np.c_[np.zeros(n),np.cumsum(P,axis=1)/np.maximum(m[:,None],1e-20)];cx[:,-1]=1.
 i=np.empty(len(U),int);fx=np.empty(len(U))
 for k in np.unique(j):
  ids=np.flatnonzero(j==k);ix=np.minimum(np.searchsorted(cx[k],U[ids,1],side='right')-1,n-1);i[ids]=ix;fx[ids]=(U[ids,1]-cx[k,ix])/np.maximum(cx[k,ix+1]-cx[k,ix],1e-20)
 return np.c_[i+fx,j+fy]*2*E.radius/n-E.radius
def qwarp(E,I,J,t,U):
 n=len(I);a=quantile_points(E,I,U);b=quantile_points(E,J,U);Q=(1-t)*a+t*b;w=np.full(len(U),((1-t)*I.sum()+t*J.sum())*(2*E.radius/n)**2/len(U))
 return splat(E,Q,w,n,blur=.0)
def interp(E,A,B,t,mode):
 return (1-t)*A+t*B if mode=='linear' else warp(E,A,B,t,'row' if mode.startswith('row') else 'global',mode.endswith('norm'))
def runatlas():
 E=eye();n=96;soft=1.;angles=np.r_[np.arange(0,81,2.5),85.]
 data={}
 for i,th in enumerate(angles):
  A,f=image(E,float(th),seed=51,pow2=19,n=n,soft=soft);data[float(th)]=A
 # independent reference at all non-anchor queries (same higher count).
 m=mask(E,n);R={}
 query=[2.5,5.,7.5,12.5,15.,17.5,22.5,25.,27.5,32.5,35.,37.5,42.5,45.,47.5,52.5,55.,57.5,62.5,65.,67.5,72.5,75.,77.5,82.5]
 for t in query:
  R[t]=image(E,t,seed=212,pow2=19,n=n,soft=soft)[0]
 data[82.5]=image(E,82.5,seed=51,pow2=19,n=n,soft=soft)[0]
 for step in [20,10,5]:
  anchors=sorted(set(np.arange(0,81,step).astype(float).tolist()+[85.]))
  out={k:[] for k in ['linear','global','globalnorm','row','rownorm','quantile']};fl={k:[] for k in out};U=qmc.Sobol(2,scramble=True,seed=109).random_base2(19)
  for t in query:
   if t in anchors:continue
   a=max(q for q in anchors if q<t);b=min(q for q in anchors if q>t);w=(t-a)/(b-a);A=data[a];B=data[b];ref=R[t]
   baseline=[]
   for k in out:
    v=qwarp(E,A,B,w,U) if k=='quantile' else interp(E,A,B,w,k)
    out[k].append(rel(v,ref,m));fl[k].append(abs(v[m].sum()/ref[m].sum()-1));baseline.append(out[k][-1])
   floor=rel(data[t],ref,m)
   print('atlas',step,t,'noise floor',round(floor,5),'errors',np.round(baseline,5),'flux errors',np.round([fl[k][-1] for k in out],5),flush=True)
  print('atlas summary',step,'anchors',len(anchors),'mean/max errors',[(k,np.mean(v),max(v)) for k,v in out.items()],'mean/max flux',[(k,np.mean(v),max(v)) for k,v in fl.items()],flush=True)
if __name__=='__main__':runatlas()

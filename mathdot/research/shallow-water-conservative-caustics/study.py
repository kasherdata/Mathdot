import numpy as np, json, io,base64, math
from scipy.ndimage import gaussian_filter
from PIL import Image,ImageDraw
ETA=1/1.333
L=4.0
N=64
# wave tuples (amplitude, integer mode x/y, temporal phase speed, phase)
WAVES=[
[],
[(.065,2,0,1.1,.2),(.025,0,3,-.8,.9)],
[(.09,3,0,1.4,.2),(.06,0,3,-1.1,1.3),(.035,2,2,.7,.5)],
[(.12,3,0,1.4,.2),(.07,0,4,-1.1,1.3),(.06,2,3,.7,.5),(.025,5,-2,.9,1.7)]
]
def hfun(x,y,waves,time):
    h=np.zeros_like(x);p=np.zeros_like(x);q=np.zeros_like(x)
    for a,kx,ky,om,ph in waves:
      kx=kx*2*np.pi/L;ky=ky*2*np.pi/L
      t=kx*x+ky*y+om*time+ph
      h+=a*np.sin(t);p+=a*kx*np.cos(t);q+=a*ky*np.cos(t)
    return h,p,q
def mapping(x,y,waves,time,depth,d=(0,0,-1),absorb=.035):
    h,p,q=hfun(x,y,waves,time); scale=np.sqrt(1+p*p+q*q); nx=-p/scale;ny=-q/scale;nz=1/scale
    c=-(d[0]*nx+d[1]*ny+d[2]*nz)
    ct=np.sqrt(np.maximum(0,1-ETA*ETA*(1-c*c)))
    beta=ct-ETA*c
    rx=ETA*d[0]-beta*nx;ry=ETA*d[1]-beta*ny;rz=ETA*d[2]-beta*nz
    path=(h+depth)/np.maximum(-rz,1e-12)
    F=((ETA*c-ct)/np.maximum(ETA*c+ct,1e-12))**2/2+((c-ETA*ct)/np.maximum(c+ETA*ct,1e-12))**2/2
    weight=np.maximum(0,c*scale)*(1-F)*np.exp(-absorb*path)
    return x+rx*path,y+ry*path,weight
def central_fast(x,y,waves,time,depth):
    h,p,q=hfun(x,y,waves,time);u=p*p+q*q
    g=(1-ETA*ETA)/(1+ETA*np.sqrt(1+(1-ETA*ETA)*u))
    return x+(h+depth)*g*p,y+(h+depth)*g*q
def central_paraxial(x,y,waves,time,depth):
    h,p,q=hfun(x,y,waves,time)
    return x+(h+depth)*(1-ETA)*p,y+(h+depth)*(1-ETA)*q
def grid(K,offset=.5):
    x=(np.arange(K)+offset)*L/K
    return np.meshgrid(x,x)
def histogram(x,y,w,K=N):
    px=(x%L)*K/L;py=(y%L)*K/L
    ids=np.floor(py).astype(int)*K+np.floor(px).astype(int)
    return np.bincount(ids.ravel(),weights=w.ravel(),minlength=K*K).reshape(K,K)
def cic(x,y,w,K=N):
    px=(x%L)*K/L-.5;py=(y%L)*K/L-.5
    x0=np.floor(px).astype(int);y0=np.floor(py).astype(int);u=px-x0;v=py-y0
    a=np.zeros(K*K)
    for dx,dy,ww in [(0,0,(1-u)*(1-v)),(1,0,u*(1-v)),(0,1,(1-u)*v),(1,1,u*v)]:
      idx=((y0+dy)%K*K+(x0+dx)%K).ravel()
      a+=np.bincount(idx,weights=(w*ww).ravel(),minlength=K*K)
    return a.reshape(K,K)
def reference(waves,time,dep,d=(0,0,-1),M=1024):
    x,y=grid(M);a,b,w=mapping(x,y,waves,time,dep,d)
    return histogram(a,b,w)*(N/M)**2
def clip(poly,axis,bound,greater):
    if len(poly)==0:return []
    out=[]
    old=poly[-1]; oi=old[axis]>=bound if greater else old[axis]<=bound
    for cur in poly:
      ci=cur[axis]>=bound if greater else cur[axis]<=bound
      if oi!=ci:
        t=(bound-old[axis])/(cur[axis]-old[axis]);pt=(old[0]+t*(cur[0]-old[0]),old[1]+t*(cur[1]-old[1]))
        out.append(pt)
      if ci:out.append(cur)
      old=cur;oi=ci
    return out
def area(poly):
    if len(poly)<3:return 0.
    # translated polygon avoids cancellation at high coordinate
    a=poly[0];z=0.
    for i in range(1,len(poly)-1):
      b=poly[i];c=poly[i+1]
      z+=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    return abs(z)*.5
def tri_splat(im,tri,energy):
    # input vertices in pixel coordinates, integrated energy units
    A=area(tri)
    if A<1e-12:
      # exact degenerate support is lower-dimensional: use explicit segment/point rule.
      # synthetic test does not rely on this emergency fallback.
      center=np.mean(tri,axis=0);im[int(np.floor(center[1]))%N,int(np.floor(center[0]))%N]+=energy
      return 1,0.
    xmin=int(math.floor(min(q[0] for q in tri)));xmax=int(math.floor(max(q[0] for q in tri)))
    ymin=int(math.floor(min(q[1] for q in tri)));ymax=int(math.floor(max(q[1] for q in tri)))
    vals=[];total=0.
    for x in range(xmin,xmax+1):
      xp=clip(clip(tri,0,x,True),0,x+1,False)
      for y in range(ymin,ymax+1):
        a=area(clip(clip(xp,1,y,True),1,y+1,False))
        if a>0:
          vals.append((y%N,x%N,a));total+=a
    # independent area audit; normalize only after complete overlap accounting.
    if total>0:
      for y,x,a in vals: im[y,x]+=energy*a/total
    return len(vals),abs(total/A-1)
def mesh(waves,time,dep,K,d=(0,0,-1),fast=False):
    z=np.arange(K+1)*L/K;xx,yy=np.meshgrid(z,z)
    a,b,w=mapping(xx,yy,waves,time,dep,d);P=np.stack((a,b),axis=-1)*N/L
    if fast:
      af,bf=central_fast(xx,yy,waves,time,dep);P=np.stack((af,bf),axis=-1)*N/L
    out=np.zeros((N,N));mass=0.;err=0;counts=0;fold=0
    for y in range(K):
      for x in range(K):
        for idx in [[(y,x),(y,x+1),(y+1,x+1)],[(y,x),(y+1,x+1),(y+1,x)]]:
          tri=[tuple(P[i]) for i in idx]; E=sum(w[i] for i in idx)/3*(N/K)**2/2
          cross=(tri[1][0]-tri[0][0])*(tri[2][1]-tri[0][1])-(tri[1][1]-tri[0][1])*(tri[2][0]-tri[0][0])
          fold+=cross<0
          n,e=tri_splat(out,tri,E);counts+=n;err=max(err,e);mass+=E
    return out,[mass,float(out.sum()),counts,err,int(fold)]
def metric(a,b):
    return [float(np.linalg.norm(a-b)/max(1e-15,np.linalg.norm(b))),float(np.mean(abs(a-b))/max(1e-15,np.mean(b))),float(a.sum()/b.sum()-1),float(np.max(abs(a-b)))]
def oracle_template(template,truth):
    # Physically uncorrelated artistic map, with oracle integer translation
    # and contrast fitted to this very target. Mean exactly matched.
    t=template-template.mean();r=truth-truth.mean()
    corr=np.fft.ifft2(np.fft.fft2(r)*np.conj(np.fft.fft2(t))).real
    iy,ix=np.unravel_index(corr.argmax(),corr.shape)
    p=np.roll(t,(iy,ix),(0,1));coef=max(0,np.sum(p*r)/max(1e-30,np.sum(p*p)))
    return np.maximum(0,truth.mean()+coef*p)
def filtered(a,sigma=.7): return gaussian_filter(a,sigma,mode='wrap')
def test():
  rows=[]
  for case,waves in enumerate(WAVES):
    # oracle starts from actual pattern at depth=.8,t=0; not a poor random texture.
    template=filtered(reference(waves,0,.8))
    for time,dep in [(0,.8),(.29,.8),(.58,.8),(.29,.4),(.29,1.3)]:
      ref=reference(waves,time,dep);ref2=reference(waves,time,dep,M=512)
      q=filtered(ref);q2=filtered(ref2)
      control=oracle_template(template,q); row=dict(case=case,time=time,depth=dep,ref512=metric(q2,q),template=metric(control,q),folds=[])
      for k in [16,32,64]:
        x,y=grid(k);a,b,w=mapping(x,y,waves,time,dep)
        pts=histogram(a,b,w)*(N/k)**2;ptc=cic(a,b,w)*(N/k)**2
        m,stats=mesh(waves,time,dep,k)
        row['folds'].append([k,metric(filtered(pts),q),metric(filtered(ptc),q),metric(filtered(m),q),stats])
      rows.append(row)
  print(json.dumps(dict(rows=rows)))
if __name__=='__main__':test()

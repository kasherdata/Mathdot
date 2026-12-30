# Length of the bent grass blade, and the share of light that the cloth sheen reflects.
import numpy as np
# grass: length of centerline
P=np.array([.11270167,.5,.88729833]);W=np.array([5,8,5])/18
def mid(s,a):
    at=s[:,None]*P; t=a*at*(3-3*at+at*at); return np.stack([s*(np.sin(t)@W),s*(np.cos(t)@W)],1)
for a in (.25,.6,1.2,1.5):
    s=np.linspace(0,1,4001);c=mid(s,a);L=np.linalg.norm(np.diff(c,axis=0),axis=1).sum()
    t=a*s*(3-3*s+s*s);fine=np.stack([np.cumsum(np.sin(t)),np.cumsum(np.cos(t))],1)/4000
    d=np.gradient(c,s,axis=0);ang=np.degrees(np.abs(np.arctan2(d[:,0],d[:,1])-t)).max()
    print('bend',a,'length',round(L,5),'pos err',np.abs(c-fine)[10:].max().round(5),'angle err deg',ang.round(3))
# sheen: reflected share for a white sheen
rng=np.random.default_rng(0);n=400000
for f in (.2,.35,.5,.7,1):
  r=[]
  for nv in (.005,.02,.05,.1,.2,.4,.7,1):
    v=np.array([np.sqrt(1-nv*nv),0,nv]);z=rng.random(n);ph=rng.random(n)*2*np.pi;q=np.sqrt(1-z*z)
    l=np.stack([q*np.cos(ph),q*np.sin(ph),z],1);h=l+v;h/=np.linalg.norm(h,axis=1)[:,None]
    i=1/f;D=(2+i)*np.maximum(1-h[:,2]**2,1e-5)**(i/2)/(2*np.pi);b=D*z/(4*(z+nv-z*nv));r.append(b.mean()*2*np.pi)
  print('sheen',f,np.round(r,3))

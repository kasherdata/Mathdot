from study import *

def rnm(a,b):
    # Rodrigues shortest rotation from up to normal a applied to b.
    v=np.stack((-a[:,1],a[:,0],np.zeros(len(a))),-1)
    cross=np.cross(v,b)
    return b+cross+np.cross(v,cross)/(1+a[:,2,None])
def standard_weight(A,B,z,transition=.006,bias=.015):
    w=expit(z)
    score=(B-A)+bias*(2*w-1)
    s=np.clip(.5+score/(2*transition),0,1);s=s*s*(3-2*s)
    den=w*s+(1-w)*(1-s)
    return np.divide(w*s,np.maximum(den,1e-30))
def comparators():
  data=[];eps=1e-7
  for amp in [.002,.008,.02]:
    for off in [0,.012]:
      for W in [.005,.02,.08]:
        ph=.71;y=rng.uniform(-.5,.5,4096);mx=.065*np.sin(2*np.pi*2*y)+.019*np.sin(2*np.pi*5*y+ph);x=mx+rng.uniform(-6,6,len(y))*W
        A,B,ga,gb,z,gz=fields(x,y,amp,off,W,ph);w,p,c=weights(A,B,z,.005)
        ref=normal(grad_ref(x,y,amp,off,W,.005,ph))
        # endpoint-correct faded RNM both orders; RNM is fundamentally overlay not material union.
        a=normal((1-p[:,None])*ga);b=normal(p[:,None]*gb)
        r1=rnm(a,b);r2=rnm(b,a)
        P=standard_weight(A,B,z)
        def hs(x,y):
          aa,bb,g1,g2,zz,gz=fields(x,y,amp,off,W,ph)
          return aa+standard_weight(aa,bb,zz)*(bb-aa)
        gstd=np.stack(((hs(x+eps,y)-hs(x-eps,y))/(2*eps),(hs(x,y+eps)-hs(x,y-eps))/(2*eps)),-1)
        refstd=normal(gstd)
        ns=normal((1-P[:,None])*ga+P[:,None]*gb)
        rs=rnm(normal((1-P[:,None])*ga),normal(P[:,None]*gb))
        data.append([amp,off,W,float(angle(r1,ref).mean()),float(angle(r1,ref).max()),float(angle(r2,ref).mean()),float(angle(r2,ref).max()),float(angle(r1,r2).max()),float(angle(ns,refstd).mean()),float(angle(ns,refstd).max()),float(angle(rs,refstd).mean()),float(angle(rs,refstd).max())])
  print(json.dumps(data))
comparators()

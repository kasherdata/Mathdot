from study import *

def bilinear(t,x,y):
    N=t.shape[0];u=np.clip(x*(N-1),0,N-1);v=np.clip(y*(N-1),0,N-1)
    i=np.minimum(np.floor(u).astype(int),N-2);j=np.minimum(np.floor(v).astype(int),N-2);p=u-i;q=v-j
    a=t[j,i];b=t[j,i+1];c=t[j+1,i];d=t[j+1,i+1]
    # scalar
    val=(1-p)*(1-q)*a+p*(1-q)*b+(1-p)*q*c+p*q*d
    gx=((1-q)*(b-a)+q*(d-c))*(N-1);gy=((1-p)*(c-a)+p*(d-b))*(N-1)
    return val,np.stack((gx,gy),-1)
def test_bilinear():
  data=[];eps=1e-7
  for N in [17,33,65,129]:
    xx,yy=np.meshgrid(np.linspace(0,1,N),np.linspace(0,1,N));a0,b0,ga0,gb0,z0,gz0=fields(xx-.5,yy-.5,.008,.009,.02,.71)
    normalA=normal(ga0);normalB=normal(gb0)
    i=rng.integers(0,N-1,10000);j=rng.integers(0,N-1,10000);x=(i+rng.uniform(.001,.999,len(i)))/(N-1);y=(j+rng.uniform(.001,.999,len(i)))/(N-1)
    A,ga=bilinear(a0,x,y);B,gb=bilinear(b0,x,y);z,gz=bilinear(z0,x,y)
    w,p,c=weights(A,B,z,.005)
    f=(1-p[:,None])*ga+p[:,None]*gb+c[:,None]*gz
    def H(x,y):return soft_height(bilinear(a0,x,y)[0],bilinear(b0,x,y)[0],bilinear(z0,x,y)[0],.005)
    fd=np.stack(((H(x+eps,y)-H(x-eps,y))/(2*eps),(H(x,y+eps)-H(x,y-eps))/(2*eps)),-1)
    def actual_n(m):
        xy=np.stack([bilinear(m[...,k],x,y)[0] for k in [0,1]],-1)
        nz=np.sqrt(np.maximum(0,1-np.sum(xy*xy,axis=-1)))
        return -xy/np.maximum(nz[:,None],1e-20)
    sa=actual_n(normalA);sb=actual_n(normalB)
    g=(1-p[:,None])*sa+p[:,None]*sb+c[:,None]*gz
    ref=normal(fd);na=angle(normal(f),ref);nb=angle(normal(g),ref)
    data.append([N,float(na.mean()),float(na.max()),float(nb.mean()),float(nb.max())])
  print(json.dumps(data))
test_bilinear()

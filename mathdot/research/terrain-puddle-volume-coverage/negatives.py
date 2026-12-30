from study import *

def minimax(z,seed):
    n,m=z.shape;dist=np.full_like(z,np.inf,dtype=float);dist[seed]=z[seed];q=[(float(z[seed]),*seed)]
    while q:
      d,i,j=heapq.heappop(q)
      if d!=dist[i,j]:continue
      if i==0 or j==0 or i==n-1 or j==m-1:return d,(i,j)
      for x,y in [(i-1,j),(i+1,j),(i,j-1),(i,j+1),(i-1,j-1),(i+1,j+1)]:
        if 0<=x<n and 0<=y<m:
          v=max(d,z[x,y])
          if v<dist[x,y]:dist[x,y]=v;heapq.heappush(q,(float(v),x,y))
def negative_tests():
    rows=[]
    for k in range(10):
      z=basin(k);R=Reservoir(z);seed=np.unravel_index(z.argmin(),z.shape);out,exit=minimax(z,seed)
      rows.append([k,R.low,R.spill,float(out),list(map(int,exit)),R.cap])
    # two identical basins divided by a saddle below the rim; rain only on left.
    N=65;xx,yy=np.meshgrid(np.linspace(-1,1,N),np.linspace(-1,1,N))
    z=.08*((xx*xx-.32)**2+yy*yy)
    # Left half only includes boundary at x=0 saddle; no crossing below saddle.
    left=z[:,:N//2+1];R=Reservoir(z);L=Reservoir(left,width=1.0)
    rain=.4*L.cap;hl=L.exact(rain);hg=R.exact(rain)
    # geometry cells on right half falsely wetted by one global level
    ar,vr=tri(tris(z[:,N//2:]),hg)
    # lower isolated boundary outside enclosing ridge, global min boundary underestimates safe seed spill
    r=np.sqrt(xx*xx+yy*yy);zz=.09*np.minimum(r/.55,1)**2-.12*np.maximum((r-.7)/.7,0)
    seed=np.unravel_index(zz[8:-8,8:-8].argmin(),zz[8:-8,8:-8].shape);seed=(seed[0]+8,seed[1]+8)
    # actual local bowl center is explicitly seeded
    seed=(N//2,N//2);mp,exit=minimax(zz,seed);ridge_min=float(min(zz[0].min(),zz[-1].min(),zz[:,0].min(),zz[:,-1].min()))
    precision=[]
    for altitude in [0,1e3,1e5,1e6,1e7]:
       zz=basin(2)
       pre=(zz.astype(np.float32)).astype(float);bad=((zz+altitude).astype(np.float32).astype(float)-altitude)
       ref=Reservoir(zz);rp=Reservoir(pre);rb=Reservoir(bad)
       precision.append([altitude,float(np.max(abs(pre-zz))),float(np.max(abs(bad-zz))),ref.cap,rp.cap,rb.cap])
    print(json.dumps(dict(basins=rows,two=[L.cap,R.cap,rain,hl,hg,float(vr.sum()*R.area),float(ar.sum()*R.area),comps(z,hg)],ridge=[ridge_min,float(mp)],precision=precision)))
negative_tests()

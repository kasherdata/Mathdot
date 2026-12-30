from study import *

def adaptive(W,t,d,base=8,maxk=64,tol=.12):
    # Samples on the finest possible half-lattice; count unique queried nodes,
    # implement as full precompute for CPU convenience. Runtime would evaluate lazily.
    F=2*maxk;z=np.arange(F+1)*L/F;xx,yy=np.meshgrid(z,z);a,b,w=mapping(xx,yy,W,t,d);p=np.stack((a,b),axis=-1)*N/L
    out=np.zeros((N,N));visited=set();counts=0;mass=0;err=0;leaves=0;folds=0
    def get(y,x):
      visited.add((y,x)); return p[y,x],w[y,x]
    stack=[(y*(F//base),x*(F//base),F//base) for y in range(base) for x in range(base)]
    while stack:
      y,x,k=stack.pop();h=k//2
      v=[get(y,x),get(y,x+k),get(y+k,x+k),get(y+k,x)]
      a,b,c,d2=[j[0] for j in v];wa,wb,wc,wd=[j[1] for j in v]
      m=[get(y,x+h),get(y+h,x+k),get(y+k,x+h),get(y+h,x),get(y+h,x+h)]
      expected=[(a+b)/2,(b+c)/2,(c+d2)/2,(d2+a)/2,(a+c)/2]
      e=max(np.linalg.norm(z[0]-u) for z,u in zip(m,expected))
      ew=max(abs(z[1]-u) for z,u in zip(m,[(wa+wb)/2,(wb+wc)/2,(wc+wd)/2,(wd+wa)/2,(wa+wc)/2]))
      def orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
      det=[orient(a,b,c),orient(a,c,d2)]
      mixed=det[0]*det[1]<=0
      if k>2 and (e>tol or ew>.005 or mixed):
        stack.extend([(y,x,h),(y,x+h,h),(y+h,x,h),(y+h,x+h,h)]);continue
      leaves+=1
      for tri,wt in [([a,b,c],(wa+wb+wc)/3),([a,c,d2],(wa+wc+wd)/3)]:
        E=wt*(N*k/F)**2/2;n,er=tri_splat(out,[tuple(p) for p in tri],E)
        counts+=n;err=max(err,er);mass+=E;folds+=orient(*tri)<0
    return out,[len(visited),leaves,counts,mass,float(out.sum()),err,int(folds)]
def adapt_test():
  out=[]
  for case,W in enumerate(WAVES):
    for t,d in [(0,.8),(.29,.4),(.29,1.3)]:
      r=filtered(reference(W,t,d))
      data=[]
      for tol in [.1,.25,.5]:
        a,stats=adaptive(W,t,d,tol=tol)
        data.append([tol,metric(filtered(a),r),stats])
      out.append([case,t,d,data])
  print(json.dumps(out))
adapt_test()

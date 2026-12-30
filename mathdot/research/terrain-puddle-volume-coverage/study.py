import numpy as np,json,io,base64,math,heapq
from scipy.optimize import brentq
from PIL import Image,ImageDraw
rng=np.random.default_rng(291229)
def tri(z,H):
    # Sort heights; triangle normalized area=1; h and z same local coordinates.
    z=np.sort(np.asarray(z),axis=-1);a,b,c=np.moveaxis(z,-1,0)
    H=np.broadcast_to(H,a.shape);l=b-a;L=c-a;D=c-b;d=H-a
    V=np.zeros_like(d);A=np.zeros_like(d)
    lo=(d>0)&(H<b);m=(d>0)&(H>=b)&(H<c);hi=(d>0)&(H>=c)
    # Positive, scale-normalized ratios avoid cancellation and product overflows.
    dl=d[lo];r1=dl/l[lo];r2=dl/L[lo]
    A[lo]=r1*r2;V[lo]=dl*A[lo]/3
    dm=H[m]-b[m]; lm=l[m];Lm=L[m];Dm=D[m]
    u=lm/Lm;v=dm/Lm;w=dm/Dm
    A[m]=u+v*(2-w)
    V[m]=lm*u/3+dm*(u+v*(1-w/3))
    A[hi]=1;V[hi]=(H[hi]-c[hi])+(L[hi]+D[hi])/3
    return A,V
def naive(z,H):
    z=np.sort(np.asarray(z),axis=-1);a,b,c=np.moveaxis(z,-1,0);H=np.broadcast_to(H,a.shape);A=np.zeros_like(a);V=np.zeros_like(a)
    lo=(H>a)&(H<b);m=(H>a)&(H>=b)&(H<c);hi=(H>a)&(H>=c)
    A[lo]=(H[lo]-a[lo])**2/((b[lo]-a[lo])*(c[lo]-a[lo]));V[lo]=(H[lo]-a[lo])**3/(3*(b[lo]-a[lo])*(c[lo]-a[lo]))
    A[m]=1-(c[m]-H[m])**2/((c[m]-a[m])*(c[m]-b[m]))
    V[m]=H[m]-(a[m]+b[m]+c[m])/3+(c[m]-H[m])**3/(3*(c[m]-a[m])*(c[m]-b[m]))
    A[hi]=1;V[hi]=H[hi]-(a[hi]+b[hi]+c[hi])/3
    return A,V
def clip_ref(z,H):
    # independently clip reference triangle (0,0),(1,0),(0,1) to positive water depth
    depths=H-z
    pts=[(0.,0.,depths[0]),(1.,0.,depths[1]),(0.,1.,depths[2])]
    out=[];old=pts[-1]
    for cur in pts:
      if (old[2]>0)!=(cur[2]>0):
        t=old[2]/(old[2]-cur[2]);out.append((old[0]+t*(cur[0]-old[0]),old[1]+t*(cur[1]-old[1]),0.))
      if cur[2]>0:out.append(cur)
      old=cur
    if len(out)<3:return 0.,0.
    a=out[0];A=0.;V=0.
    for i in range(1,len(out)-1):
      b=out[i];c=out[i+1];area=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
      A+=area;V+=area*(a[2]+b[2]+c[2])/3
    return A,V
def triangle_audit():
    z=rng.uniform(-.15,.15,(10000,3));H=rng.uniform(-.16,.16,len(z))
    stress=[]
    for exponent in range(-15,0):
      d=10.**exponent
      for a in [-1,0,1,1e3]:
        for b,c in [(a+d,a+1),(a,a+1),(a+1,a+1),(a,a),(a+d,a+2*d)]:
          for u in [.0001,.001,.1,.5,.99,1,1.1]:
            stress.append([a,b,c,a+u*(c-a)])
    s=np.array(stress);z=np.vstack((z,s[:,:3]));H=np.r_[H,s[:,3]];ref=np.array([clip_ref(a,h) for a,h in zip(z,H)])
    out=np.stack(tri(z,H),-1);bad=np.stack(naive(z,H),-1)
    # Area and volume errors normalized to reference; very tiny volumes include
    # clipping cancellations, so also report absolute and positive sign.
    e=abs(out-ref);f=abs(bad-ref);mask=ref[:,1]>1e-16
    # FP32 local data: compare exact reference for same represented values, not unavailable precision.
    zr=z.astype(np.float32);hr=H.astype(np.float32);sr=np.array([clip_ref(a.astype(float),float(h)) for a,h in zip(zr,hr)])
    au=np.stack(tri(zr,hr),-1);bu=np.stack(naive(zr,hr),-1)
    return dict(cases=len(z),abs_max=e.max(axis=0).tolist(),naive_abs_max=f.max(axis=0).tolist(),
          stable_negative=int((out<0).sum()),naive_negative=int((bad<0).sum()),stable_rel_volume_max=float(np.max(e[mask,1]/ref[mask,1])),naive_rel_volume_max=float(np.max(f[mask,1]/ref[mask,1])),
          stable_f32_abs=np.nanmax(abs(au-sr),axis=0).tolist(),naive_f32_abs=np.nanmax(abs(bu-sr),axis=0).tolist(),stable_f32_negative=int((au<0).sum()),naive_f32_negative=int((bu<0).sum()),stable_f32_nonfinite=int((~np.isfinite(au)).sum()),naive_f32_nonfinite=int((~np.isfinite(bu)).sum()))
def basin(k,N=33):
    x,y=np.meshgrid(np.linspace(-1,1,N),np.linspace(-1,1,N));r=x*x+y*y
    if k==0:z=.04*r
    elif k==1:z=.045*(.6*x*x+1.5*y*y)+.003*r*np.sin(5*x)*np.sin(6*y)
    elif k==2:z=.045*np.maximum(np.sqrt(r)-.28,0)**2
    elif k==3:z=.03*r+.015*r*r+.005*r*np.sin(7*x+.1)*np.cos(6*y)
    elif k==4:z=.004*r+.15*r*r
    elif k==5:z=.055*((x+.14)**2+(.8*y-.1)**2)+.002*np.sin(3*x)*np.sin(5*y)
    elif k==6:z=.025*r+.003*r*np.sin(12*x)*np.cos(8*y)
    elif k==7:z=.012*np.maximum(abs(x),abs(y))**1.5+.004*r
    elif k==8:z=.065*((x*x-.35)**2+.5*y*y) # two minima disconnected at low fill
    else:z=.06*x+.02*y # open slope
    return z
def tris(z):
    # Same grid diagonal used for geometry and scalar queries
    a=z[:-1,:-1];b=z[:-1,1:];c=z[1:,1:];d=z[1:,:-1]
    return np.stack((np.stack((a,b,c),-1),np.stack((a,c,d),-1)),2)
def interp_grid(z,px,py):
    # local pixel subsample coords [0,1]; actual fixed triangle diagonal top-left to bottom-right.
    a=z[:-1,:-1,None,None];b=z[:-1,1:,None,None];c=z[1:,1:,None,None];d=z[1:,:-1,None,None]
    return np.where(px>=py,a+(b-a)*px+(c-b)*py,a+(d-a)*py+(c-d)*px)
def subcells(z,K):
    u=(np.arange(K)+.5)/K;px,py=np.meshgrid(u,u)
    return interp_grid(z,px[None,None,:,:],py[None,None,:,:])
def comps(z,H):
    # strict wet sublevel connectivity using triangle-edge graph
    n,m=z.shape;wet=z<H;seen=np.zeros_like(wet);count=0;boundary=False;counts=[]
    for i,j in zip(*np.where(wet)):
      if seen[i,j]:continue
      q=[(i,j)];seen[i,j]=True;num=0;touch=False
      while q:
        x,y=q.pop();num+=1;touch|=(x==0 or y==0 or x==n-1 or y==m-1)
        for u,v in [(x-1,y),(x+1,y),(x,y-1),(x,y+1),(x-1,y-1),(x+1,y+1)]:
          if 0<=u<n and 0<=v<m and wet[u,v] and not seen[u,v]:
            seen[u,v]=True;q.append((u,v))
      count+=1;counts.append(num);boundary|=touch
    return int(count),bool(boundary),counts
class Reservoir:
    def __init__(self,z,width=2.,height=2.):
       self.z=z;self.t=tris(z);self.area=(height/(z.shape[0]-1))*(width/(z.shape[1]-1))/2
       self.low=float(z.min());self.spill=float(min(z[0].min(),z[-1].min(),z[:,0].min(),z[:,-1].min()))
       self.cap=self.fun(self.spill)[0]
    def fun(self,h):
       a,v=tri(self.t,h)
       return float(v.sum()*self.area),float(a.sum()*self.area)
    def exact(self,v):
       if self.cap<=0:return self.low
       v=np.clip(v,0,self.cap)
       if v==0:return self.low
       if v==self.cap:return self.spill
       return brentq(lambda h:self.fun(h)[0]-v,self.low,self.spill,xtol=1e-14)
    def table(self,rel):
       # convex chord-tangent bound; exact per-node volume and area from triangle integration.
       nodes={self.low:self.fun(self.low),self.spill:self.fun(self.spill)}
       todo=[(self.low,self.spill)]; worst=0
       while todo:
         a,b=todo.pop();va,Aa=nodes[a];vb,Ab=nodes[b];L=b-a;m=(vb-va)/L
         if Ab<=Aa+1e-15: gap=max(0,(m-Aa)*L)
         else:
           c=np.clip((Ab*L-(vb-va))/(Ab-Aa),0,L);gap=max(0,(m-Aa)*c)
         if gap<=rel*self.cap or L<1e-12:worst=max(worst,gap);continue
         h=(a+b)/2;nodes[h]=self.fun(h);todo.extend([(a,h),(h,b)])
       return np.array([[h,*nodes[h]] for h in sorted(nodes)]),worst
    def bracket(self,v,t):
       if v<=0:return self.low,self.low
       if v>=self.cap:return self.spill,self.spill
       i=np.clip(np.searchsorted(t[:,1],v,side='right')-1,0,len(t)-2)
       a,va,Aa=t[i];b,vb,Ab=t[i+1];lo=a+(v-va)/(vb-va)*(b-a)
       # For convex V, chord is upper, tangents lower; inversion lower and upper.
       hi=min(b,a+(v-va)/Aa if Aa>0 else b,b-(vb-v)/Ab if Ab>0 else b)
       return lo,max(lo,hi)
def study():
    out=[]
    for k in range(10):
      z=basin(k);R=Reservoir(z)
      if R.cap<=1e-15:
        out.append(dict(k=k,cap=R.cap,spill=R.spill,refused='open slope/no retained volume'));continue
      levels=np.r_[np.geomspace(1e-6,.02,15),rng.uniform(.02,.98,45),1.]
      tables=[R.table(a) for a in [1e-3,1e-4,1e-5]]
      data=[];counts=[];maxerr=[]
      ss={n:subcells(z,n) for n in [1,2,4,8,16]}
      for frac in levels:
         v=frac*R.cap;h=R.exact(v);A,V=tri(R.t,h);ref=A.mean(axis=2);comp=comps(z,h)
         methods=[]
         for n,a in ss.items():
           q=np.mean(a<h,axis=(2,3));pv=np.maximum(0,h-a).mean(axis=(2,3)).sum()*R.area*2
           methods.append([n,float(np.mean(abs(q-ref))),float(abs(q.sum()-ref.sum())*2*R.area),float(abs(pv-v)/max(R.cap,1e-30)),float(abs(pv-v)/max(v,1e-30))])
         tdata=[]
         for t,gap in tables:
           lo,hi=R.bracket(v,t);actual=R.fun(lo)[0]
           tdata.append([float(h-lo),float(hi-h),float(hi-lo),float((v-actual)/R.cap),float(gap/R.cap)])
         data.append([float(frac),h,comp,methods,tdata])
      out.append(dict(k=k,cap=R.cap,spill=R.spill,low=R.low,table_counts=[len(t) for t,_ in tables],rows=data))
    print(json.dumps(dict(triangle=triangle_audit(),basins=out)))
if __name__=='__main__':study()

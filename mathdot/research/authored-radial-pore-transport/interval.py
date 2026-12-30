from ring import *
import heapq
def s_interval(rho,t0,t1):
 a,b=slope(rho,np.array([t0,t1]));return min(a,b),max(a,b,maxslope(rho) if t0<=.2<=t1 else 0.)
def D_interval(hz,s0,s1,alpha):
 k=np.sqrt(max(0,1-alpha*alpha));a0,b0=ring_ab(hz,s0);a1,b1=ring_ab(hz,s1);bmin=k*b0;bmax=k*b1
 def f(A,B):
  x=(A-B)*(A+B)
  if x<=0:return np.inf
  r=np.sqrt(x);return 1/r+A/(x*r)
 low=f(1-k*a1,bmin)+f(1+k*a0,bmin)
 high=f(1-k*a0,bmax)+f(1+k*a1,bmax)
 c=alpha*alpha/(4*PI)
 return c*low*np.sqrt(1+s0*s0),c*high*np.sqrt(1+s1*s1)
def certify_D(hz,rho,alpha,rel=.01,cap=4096):
 # Domain requires positive local cosine for all pore normals. Real arithmetic bounds; no directed FP.
 if ring_ab(hz,maxslope(rho))[0]-ring_ab(hz,maxslope(rho))[1]<=0:return None
 def cell(a,b):
  s0,s1=s_interval(rho,a,b);lo,hi=D_interval(hz,s0,s1,alpha);return ((b-a)*lo,(b-a)*hi)
 cells=[(0.,1.)]
 # Refine uniform dyadic cells; simpler predictable offline cost.
 while len(cells)<=cap:
  ranges=np.array([cell(a,b) for a,b in cells]);L,U=ranges.sum(0)
  if (U-L)<=rel*max(L,1e-30):return L,U,len(cells),True
  if 2*len(cells)>cap:return L,U,len(cells),False
  cells=[x for a,b in cells for x in [(a,(a+b)/2),((a+b)/2,b)]]
def run_interval():
 for name in ['fine','medium','oily','deep','needle','flat']:
  E=preset(name);S,W=slope_nodes(E.rho,256);A=W*np.sqrt(1+S*S)
  for a in E.alpha:
   rows=[]
   for t in np.arange(0,86,5):
    z=np.cos(np.deg2rad(t));r=certify_D(z,E.rho,a,.02,2048)
    if r is None:continue
    L,U,n,ok=r;ref=A@ring_D(z,S,a);viol=not (L-1e-9<=ref<=U+1e-9);rows.append([ok,viol,n,(U-L)/max(1e-20,ref)])
   rows=np.array(rows)
   print('radial interval',name,a,'cases',len(rows),'certified',rows[:,0].sum(),'viol',rows[:,1].sum(),'median/max cells',np.median(rows[:,2]),max(rows[:,2]),'mean/max relative width',np.mean(rows[:,3]),max(rows[:,3]),flush=True)
if __name__=='__main__':run_interval()

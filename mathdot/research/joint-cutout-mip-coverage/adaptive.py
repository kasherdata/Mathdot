"""Adaptive joint-LOD threshold with sampled crossing count and continuous cell interval.
Exact-arithmetic multi-affine enclosure; practical F64 margin, not directed rounding proof.
Only explicit repeated periodic masks; no shape recovery or runtime implementation.
"""
import numpy as np,json
from experiment import source,chains,area8,sample,quantile_cut,N
from phase import period
def count_bounds(a,b,t0,t1,q0,q1,target):
 r0=(a+(b-a)*t0-q0).ravel();r1=(a+(b-a)*t1-q1).ravel();M=len(r0)
 start=int(np.sum(r0>=0));end=int(np.sum(r1>=0));cur=int(np.sum((r0>0)|((r0==0)&(r1>=0))))
 lo=min(start,end,cur);hi=max(start,end,cur)
 up=(r0<0)&(r1>0);down=(r0>0)&(r1<0);mask=up|down
 x=-r0[mask]/(r1[mask]-r0[mask]);s=up[mask].astype(np.int32);j=np.argsort(x);x=x[j];s=s[j]
 # Group near-coincident roots conservatively: any ordering and equality from a crossing group.
 if len(x):
  starts=np.r_[0,1+np.flatnonzero(np.diff(x)>1e-10)];ns=np.diff(np.r_[starts,len(x)]);ups=np.add.reduceat(s,starts);downs=ns-ups
  prior=cur+np.r_[0,np.cumsum(ups-downs)[:-1]]
  lo=min(lo,int(np.min(prior-downs)));hi=max(hi,int(np.max(prior+ups)))
 return lo/M,hi/M
def cell_bounds(a,b,t0,t1,q0,q1):
 r0=a+(b-a)*t0-q0;r1=a+(b-a)*t1-q1
 mn=np.minimum(r0,r1);mx=np.maximum(r0,r1)
 # All corners in the union-knot-aligned spatial cell and both endpoints certify all (u,v,t).
 # Periodic duplicate corner at final boundary handled with roll.
 mn=np.minimum.reduce([mn,np.roll(mn,-1,0),np.roll(mn,-1,1),np.roll(np.roll(mn,-1,0),-1,1)])
 mx=np.maximum.reduce([mx,np.roll(mx,-1,0),np.roll(mx,-1,1),np.roll(np.roll(mx,-1,0),-1,1)])
 eps=1e-10
 return float(np.mean(mn>eps)),1-float(np.mean(mx<-eps))
def adaptive(base,chain,l,th=.5,res=256):
 ps=period(base);assert all(p is not None for p in ps) and max(ps)<=32
 # res=256 spans <=32 source texels, dyadic grid includes every fine/coarse texel-centre knot
 # for this power-of-two periodic source. If mip wider than period, constant level is still valid.
 target=area8(base,th);y,x=np.mgrid[:res,:res]
 uv=lambda shift:((x+shift)*ps[1]/(res*N),(y+shift)*ps[0]/(res*N))
 a,b=[sample(chain[k],*uv(.5)) for k in [l,l+1]]
 ac,bc=[sample(chain[k],*uv(0)) for k in [l,l+1]]
 actual0=float(np.mean(a>=th));actual1=float(np.mean(b>=th));tol=max(.01,abs(actual0-target)+.003,abs(actual1-target)+.003)
 q={0.:float(th),1.:float(th)};leaves=[]
 def qt(t):
  v,_=quantile_cut(a+(b-a)*t,target)
  return float(np.float32(np.clip(v,0,1)))
 def work(t0,t1,depth):
  c0,c1=q[t0],q[t1]
  lo,hi=cell_bounds(ac,bc,t0,t1,c0,c1)
  cl,ch=count_bounds(a,b,t0,t1,c0,c1,target)
  err=max(abs(lo-target),abs(hi-target));sample_err=max(abs(cl-target),abs(ch-target))
  if err<=tol or depth==8:
   leaves.append(dict(t0=t0,t1=t1,lo=lo,hi=hi,sample_lo=cl,sample_hi=ch,certain=bool(err<=tol),error_bound=err,sample_error=sample_err));return
  t=(t0+t1)*.5;q[t]=qt(t);work(t0,t,depth+1);work(t,t1,depth+1)
 work(0.,1.,0)
 # Independent finer phased observations, no calibration changes.
 y,x=np.mgrid[:384,:384];u=(x+.319)*ps[1]/(384*N);v=(y+.713)*ps[0]/(384*N)
 av,bv=[sample(chain[k],u,v) for k in [l,l+1]]
 ts=np.array(sorted(q));qs=np.array([q[t] for t in ts]);err=[];old=[]
 for t in np.linspace(0,1,257):
  z=av+(bv-av)*t;cut=np.interp(t,ts,qs);err.append(float(np.mean(z>=cut)-target));old.append(float(np.mean(z>=th)-target))
 return dict(level=l,target=target,tolerance=tol,knots=len(q),certain_segments=sum(x["certain"] for x in leaves),total_segments=len(leaves),max_sample_error=max(x["sample_error"] for x in leaves),max_cell_bound=max(x["error_bound"] for x in leaves),max_observed_error=max(map(abs,err)),baseline_max=max(map(abs,old)),q=[[float(t),float(q[t])] for t in ts],segments=leaves)
def run():
 out={}
 for kind in ["wire","wire_shift"]:
  b=source(kind);c=chains(b,.5,True)["area"]
  out[kind]={str(l):adaptive(b,c,l) for l in [2,3]}
 return out
if __name__=="__main__":print(json.dumps(run(),indent=2))

from study import *

def hermite(t0,t1,h,right_derivative=None):
    a,va,Aa=t0;b,vb,Ab=t1;L=b-a;x=(h-a)/L
    if right_derivative is not None:Aa=right_derivative
    d=vb-va
    return va+L*Aa*x+(3*d-L*(2*Aa+Ab))*x*x+(L*(Aa+Ab)-2*d)*x*x*x
def table_exact(R):
    z=np.unique(np.r_[R.t.ravel(),R.low,R.spill]);z=z[(z>=R.low)&(z<=R.spill)]
    t=np.array([[h,*R.fun(h)] for h in z])
    # at flat full triangle height, derivative jumps: outgoing interval uses RIGHT area.
    flat=np.ptp(R.t,axis=-1)==0;values=R.t[...,0][flat]
    right=t[:,2].copy()
    for h in values:
       i=np.searchsorted(z,h)
       if i<len(z) and z[i]==h:right[i]+=R.area
    return t,right
def invert(t,v,R,right=None):
    if v<=0:return R.low
    if v>=R.cap:return R.spill
    i=int(np.clip(np.searchsorted(t[:,1],v,side='right')-1,0,len(t)-2))
    a,b=t[i],t[i+1]
    aa=right[i] if right is not None else a[2]
    L=b[0]-a[0];d=b[1]-a[1];controls=np.array([aa*L/3,d-(aa+b[2])*L/3,b[2]*L/3])
    # Approximate monotonic guard. If cubic not monotone, fall back lower chord.
    if np.min(controls)<-1e-14*R.cap:
       return a[0]+L*(v-a[1])/d
    lo=a[0];hi=b[0]
    for k in range(45):
      mid=(lo+hi)/2
      if hermite(a,b,mid,aa)<v:lo=mid
      else:hi=mid
    h=(lo+hi)/2
    if right is None:
       l,u=R.bracket(v,t);h=float(np.clip(h,l,u))
    return h
def test_exact():
    rows=[]
    for k in range(9):
      R=Reservoir(basin(k));e,right=table_exact(R)
      tab,gap=R.table(1e-4)
      rr=[]
      for v in np.r_[np.geomspace(1e-10,.02,30),rng.uniform(.02,1,200)]*R.cap:
        h=R.exact(v);h1=invert(e,v,R,right);h2=invert(tab,v,R);h3=invert(e,v,R,None)
        rr.append([h1-h,(R.fun(h1)[0]-v)/R.cap,h2-h,(R.fun(h2)[0]-v)/R.cap,h3-h,(R.fun(h3)[0]-v)/R.cap])
      rows.append([k,len(e),len(tab),np.max(abs(np.array(rr)),axis=0).tolist(),float(np.max(right-e[:,2]))])
    print(json.dumps(rows))
if __name__=='__main__':test_exact()

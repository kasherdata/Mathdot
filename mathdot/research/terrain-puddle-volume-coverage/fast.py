from exact_table import *

def invert_fast(t,v,R,right=None):
    if v<=0:return R.low,0
    if v>=R.cap:return R.spill,0
    i=int(np.clip(np.searchsorted(t[:,1],v,side='right')-1,0,len(t)-2))
    a,b=t[i],t[i+1];aa=right[i] if right is not None else a[2]
    L=b[0]-a[0];d=b[1]-a[1]
    if L<=0 or d<=0:return None,-1
    c1=L*aa;c2=3*d-L*(2*aa+b[2]);c3=L*(aa+b[2])-2*d
    target=v-a[1];lo=0.;hi=1.;u=np.clip(target/d,0,1)
    # extremely shallow first cubic interval exact power shortcut only if lower derivatives absent
    if aa==0 and abs(c2)<=1e-12*max(abs(c3),1e-300) and c3>0:u=np.clip((target/c3)**(1/3),0,1)
    for it in range(1,51):
       y=((c3*u+c2)*u+c1)*u-target
       if abs(y)<=max(1e-14*R.cap,1e-11*v):return a[0]+L*u,it
       if y>0:hi=u
       else:lo=u
       der=(3*c3*u+2*c2)*u+c1
       cand=u-y/max(1e-300,der)
       if not lo<cand<hi:cand=(lo+hi)/2
       u=cand
    return a[0]+L*u,50
def fast_tests():
  rows=[]
  for k in range(9):
    R=Reservoir(basin(k));t,right=table_exact(R);res=[]
    targets=np.r_[np.geomspace(1e-12,.02,40),rng.uniform(.02,.98,960)]*R.cap
    for v in targets:
       h,it=invert_fast(t,v,R,right);flow=R.fun(h)[0]
       res.append([it,abs(flow-v)/R.cap,abs(flow-v)/max(v,1e-300)])
    a=np.array(res)
    rows.append([k,len(t),float(a[:,0].mean()),int(a[:,0].max()),float(a[:,1].max()),float(a[:,2].max())])
    # quantify representation of normalized knots in binary32/binary16
    quant=[]
    for fmt in [np.float32,np.float16]:
      H=R.spill-R.low
      t2=np.c_[(t[:,0]-R.low)/H,t[:,1]/R.cap,t[:,2]*H/R.cap,right*H/R.cap].astype(fmt).astype(float)
      badz=int(np.sum(np.diff(t2[:,0])<=0));badv=int(np.sum(np.diff(t2[:,1])<=0));qb=np.c_[R.low+t2[:,0]*H,t2[:,1]*R.cap,t2[:,2]*R.cap/H]
      ar=t2[:,3]*R.cap/H
      er=[]
      if not(badz or badv):
        for v in targets:
           h,it=invert_fast(qb,v,R,ar);er.append(abs(R.fun(h)[0]-v)/R.cap)
      quant.append([fmt.__name__,badz,badv,float(max(er)) if er else None])
    rows[-1].append(quant)
  print(json.dumps(rows))
if __name__=='__main__':fast_tests()

from fast import *

def time_test():
  rows=[]
  for k in [0,2,3,6]:
    R=Reservoir(basin(k));T,right=table_exact(R);A,gap=R.table(1e-4)
    water=0.;rain_total=0.;loss_total=0.;spill_total=0.;trans=[]
    for j in range(1000):
      # normalized designed storm/dry budget over fixed dt; no hydrodynamic solver
      rain=(.006+.002*np.sin(j*.1))*R.cap if (j//150)%3!=2 else 0.
      # capacity-scaled potential abstraction per step; subtract no more than available.
      loss=(.001+.006*(j//150%3==2))*R.cap
      loss=min(water+rain,loss);pre=water+rain-loss;spill=max(0.,pre-R.cap);water=pre-spill
      rain_total+=rain;loss_total+=loss;spill_total+=spill
      h,it=invert_fast(T,water,R,right);actual=R.fun(h)[0]
      lo,hi=R.bracket(water,A)
      trans.append([abs(water+loss_total+spill_total-rain_total)/R.cap,abs(actual-water)/R.cap,(water-R.fun(lo)[0])/R.cap,it])
    rows.append([k,np.max(np.array(trans),axis=0).tolist(),[rain_total/R.cap,loss_total/R.cap,spill_total/R.cap,water/R.cap]])
  # exact coverage vs discrete footprint for tiny smoothly changing levels.
  temp=[]
  for k in [0,2,3,6]:
    R=Reservoir(basin(k));z=R.z;ss=[subcells(z,n) for n in [1,4,8]];prev=None;res=[]
    for j in range(121):
      h=R.low+(R.spill-R.low)*(.06+.25*(1-np.cos(j*np.pi/120)))
      ex=tri(R.t,h)[0].mean(axis=2);maps=[(p<h).mean(axis=(2,3)) for p in ss]
      if prev is not None:
        de=ex-prev[0];values=[float(np.linalg.norm((p-q)-de)/max(np.linalg.norm(de),1e-30)) for p,q in zip(maps,prev[1])]
        res.append(values)
      prev=(ex,maps)
    temp.append([k,np.mean(res,axis=0).tolist(),np.max(res,axis=0).tolist()])
  print(json.dumps(dict(budget=rows,temporal=temp)))
time_test()

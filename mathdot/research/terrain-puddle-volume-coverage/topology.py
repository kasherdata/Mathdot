from study import *

def topology_all():
  rows=[]
  for k in range(10):
    z=basin(k);R=Reservoir(z)
    h=np.unique(np.r_[z.ravel(),R.low,R.spill]);h=h[(h>=R.low)&(h<=R.spill)]
    q=np.unique(np.r_[h,(h[:-1]+h[1:])/2]);q=q[(q>R.low)&(q<=R.spill)]
    bad=0;opens=0;first=None
    for v in q:
      c,b,counts=comps(z,float(v))
      if c!=1 or b:
        bad+=1;opens+=int(b)
        if first is None:first=[float(v),c,b]
    rows.append([k,len(q),bad,opens,first,R.cap])
  print(json.dumps(rows))
topology_all()

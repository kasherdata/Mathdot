from study import *

def convergence():
  rows=[]
  g=np.geomspace(.0005,1,2048);gv=g[rng.permutation(len(g))]
  for t in [.075,.5,2,8]:
    for w in [.15,.85,1]:
      r=Layer(t,w,1024); a=r.angular(g,gv);q=Layer(t,w,512).angular(g,gv)
      rows.append([t,w,metrics(q[0],a[0]),metrics(q[1],a[1])])
  print(json.dumps(rows))
convergence()

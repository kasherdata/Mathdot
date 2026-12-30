from study import *

def ref2048(W,t,d):
  z=np.arange(1024);result=np.zeros((N,N))
  for u in [.25,.75]:
    for v in [.25,.75]:
      x,y=np.meshgrid((z+u)*L/1024,(z+v)*L/1024)
      a,b,w=mapping(x,y,W,t,d);result+=histogram(a,b,w)*(N/1024)**2/4
  return result
def convergence():
  data=[]
  for k,W in enumerate(WAVES):
    for d in [.4,1.3]:
      a=reference(W,.29,d,M=1024);b=ref2048(W,.29,d)
      data.append([k,d,metric(filtered(a),filtered(b)),metric(a,b)])
  print(json.dumps(data))
convergence()

from study import *

def motion():
  W=WAVES[2];dep=1.3;prev=None;results=[]
  template=filtered(reference(W,0,.8))
  for t in np.arange(12)*.035:
    r=filtered(reference(W,t,dep));x,y=grid(32);a,b,w=mapping(x,y,W,t,dep)
    p=filtered(cic(a,b,w)*(N/32)**2);m=filtered(mesh(W,t,dep,32)[0]);art=oracle_template(template,r)
    frames=[r,p,m,art]
    if prev is not None:
      delta=r-prev[0];results.append([float(t),*[float(np.linalg.norm((frames[i]-prev[i])-delta)/max(1e-20,np.linalg.norm(delta))) for i in [1,2,3]]])
    prev=frames
  print(json.dumps(results))
motion()

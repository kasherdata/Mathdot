from study import *

def lights(rad,tilt=0,n=9):
  center=np.array([np.sin(tilt),0,-np.cos(tilt)]);e1=np.array([np.cos(tilt),0,np.sin(tilt)]);e2=np.array([0,1,0])
  if n==9: ring=[(0,1),(.75,8)]
  else: ring=[(0,1),(.48,8),(.86,16)] # near-uniform radial moments
  out=[]
  for r,k in ring:
    for j in range(k):
      a=2*np.pi*j/k;v=center+np.tan(rad)*r*(np.cos(a)*e1+np.sin(a)*e2);v/=np.linalg.norm(v);out.append(tuple(v))
  return out
def diskref(W,t,dep,rad,tilt,n=9,M=512):
  return sum(reference(W,t,dep,d,M=M) for d in lights(rad,tilt,n))/n
def diskshift(W,t,dep,rad,tilt,n=9,M=512):
  # evaluate central-ray map; for other disk directions include only flat-plane
  # displacement and projected incident cosine ratio, no wave-angle dependence.
  d0=lights(0,tilt)[0];x,y=grid(M);a,b,w=mapping(x,y,W,t,dep,d0)
  flat=mapping(np.array(0.),np.array(0.),[],t,dep,d0)
  out=np.zeros((N,N))
  for d in lights(rad,tilt,n):
    tx,ty,tw=mapping(np.array(0.),np.array(0.),[],t,dep,d)
    out+=histogram(a+tx-flat[0],b+ty-flat[1],w*tw/flat[2])*(N/M)**2/n
  return out
def disk():
  data=[]
  for k,rad,tilt,d in [(1,.00465,0,.8),(2,.00465,0,1.3),(2,.0349,0,1.3),(2,.1396,0,1.3),(3,.1396,0,1.3),(2,.0349,.5236,1.3),(3,.1396,.8,1.3)]:
    W=WAVES[k];r=diskref(W,.29,d,rad,tilt,25,M=512);a=diskref(W,.29,d,rad,tilt,9,M=512);b=diskshift(W,.29,d,rad,tilt,9,M=512);c=reference(W,.29,d,lights(0,tilt)[0],512)
    q=filtered(r)
    data.append([k,rad,tilt,d,metric(filtered(a),q),metric(filtered(b),q),metric(filtered(c),q),metric(b,r)])
  print(json.dumps(data))
disk()

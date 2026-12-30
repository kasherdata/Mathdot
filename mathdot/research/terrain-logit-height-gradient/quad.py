from study import *

def quad_derivative():
  rows=[];ph=.71
  for amp in [.002,.008,.02]:
    for W in [.005,.02,.08]:
      y=rng.uniform(-.5,.5,4096);x=.065*np.sin(2*np.pi*2*y)+.019*np.sin(2*np.pi*5*y+ph)+rng.uniform(-5,5,len(y))*W
      A,B,ga,gb,z,gz=fields(x,y,amp,.012,W,ph);w,p,c=weights(A,B,z,.005)
      ref=normal((1-p[:,None])*ga+p[:,None]*gb+c[:,None]*gz)
      def H(x,y):
        A,B,ga,gb,z,gz=fields(x,y,amp,.012,W,ph);return soft_height(A,B,z,.005)
      base=H(x,y);d=[]
      for e in [.0005,.001,.002,.004,.008]:
        forward=np.stack([(H(x+e,y)-base)/e,(H(x,y+e)-base)/e],-1)
        centered=np.stack([(H(x+e/2,y)-H(x-e/2,y))/e,(H(x,y+e/2)-H(x,y-e/2))/e],-1)
        aa=angle(normal(forward),ref);bb=angle(normal(centered),ref)
        d.append([e,float(aa.mean()),float(aa.max()),float(bb.mean()),float(bb.max())])
      rows.append([amp,W,d])
  print(json.dumps(rows))
quad_derivative()

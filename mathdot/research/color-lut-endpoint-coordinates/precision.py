from study import *

def precision_model():
  x=np.r_[rng.random(100000),np.linspace(0,1,50001),np.arange(256)/255]
  rows=[]
  for n in [17,33,65,256]:
    vals=q(np.linspace(0,1,n),'u8')
    for bits in [4,8,10]:
      for method in ['raw','fixed']:
        p=coord(x,n,method);i=np.floor(p).astype(int);f=p-i
        f=np.round(f*(2**bits))/(2**bits)
        y=vals[i]*(1-f)+vals[np.minimum(i+1,n-1)]*f
        rows.append([n,bits,method,stats(y,x)])
  print(json.dumps(rows))
precision_model()

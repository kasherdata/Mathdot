from study import *

def white_limit():
  mu=np.linspace(0,1,8193)
  rows=[]
  for n in [1.29,1.333,1.4,1.46,1.5,1.65]:
    for tau in [0,.015,.15,.8]:
      for k in [17,33,65,129]:
        x=np.linspace(0,1,k);p=t(x,n,tau).astype(np.float16).astype(float)
        # exact integral of 2*mu times bilinear (here piecewise linear) lookup.
        h=1/(k-1); d=np.diff(p); I=2*np.sum(x[:-1]*p[:-1]*h+(x[:-1]*d+p[:-1]*h)*h/2+d*h*h/3)
        g=1/(n*n*(1-return_fraction(n,tau)))
        v=np.interp(mu,x,p);F=fres(mu,1,n)
        e=F+g*v*I
        capped=F+min(g,1/I)*np.minimum(v,1-F)*I
        rows.append([n,tau,k,float(np.max(e-1)),float(np.max(capped-1)),float(g*I),float(I)])
  print(json.dumps(dict(max_uncapped=max(x[3] for x in rows), max_capped=max(x[4] for x in rows), count_violating=sum(x[3]>1e-10 for x in rows),rows=rows)))
white_limit()

from study import *

# Rank-two non-Lambertian reciprocal substrate negative control.
def negative():
    l,v,h=directions(4096); rec=[]
    n=1.333; tau=.08;rho=.75
    c=np.sqrt(1-1/n**2)
    p=lambda m:2*m*m-1 # zero cosine-weighted mean
    for a in [0,.2,.5,.9,-.5,-.9]:
      # f_sub*pi=rho(1+a p_i p_o), hence positivity, reciprocal, and
      # integral reflectance rho for every incidence. Return operator moments.
      def mom(k):
        fun=lambda m:2*m*float(fres(m,n,1))*np.exp(-2*tau/max(m,1e-30))*p(m)**k
        return quad(fun,0,c,epsabs=1e-11)[0]+quad(fun,c,1,epsabs=1e-11)[0]
      b0,b1,b2=map(mom,[0,1,2])
      mat=np.array([[1-rho*b0,-rho*b1],[-rho*a*b1,1-rho*a*b2]])
      ml=np.sqrt(1-(1-l*l)/n**2); mv=np.sqrt(1-(1-v*v)/n**2)
      cv=np.linalg.solve(mat,rho*np.stack((np.ones_like(l),a*p(ml))))
      ground=(cv[0]+cv[1]*p(mv))*t(l,n,tau)*t(v,n,tau)/(n*n)
      alt=ref(n,tau,rho,l,v)
      rec.append([a,metric(alt,ground)])
    mixed=[]
    for a,b in [(0,.05),(0,.3),(0,1.5),(.1,.9)]:
      q=(ref(n,a,rho,l,v)+ref(n,b,rho,l,v))/2
      naive=ref(n,(a+b)/2,rho,l,v)
      mixed.append([a,b,metric(naive,q)])
    print(json.dumps(dict(rank2=rec,mixed_thickness=mixed)))
negative()

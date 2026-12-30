import numpy as np
from scipy.stats import qmc
U=qmc.Sobol(2,scramble=True,seed=771).random_base2(20)
for r in [.08,.2,.4]:
 a=r*r;t=2*a*a*U[:,0]/(1-(1-a*a)*U[:,0]);q=1-t;rho=np.sqrt(np.maximum(0,t*(2-t)));phi=2*np.pi*U[:,1]
 L=np.column_stack((rho*np.cos(phi),rho*np.sin(phi),q));n=np.maximum(q,0);V=.5/(n+np.sqrt(a*a+(1-a*a)*n*n));F=.04+.96*(1-np.sqrt((1+np.clip(q,-1,1))/2))**5;w=n*V*F
 rv=np.deg2rad(38);d=rv;B=np.array([np.sin(d),0,np.cos(d)]);visible=L@B>=np.cos(rv)
 so=(w@visible)/w.sum()
 for sign in [-1,1]:
  angle=sign*max(.5*a,.002);D=np.array([np.sin(angle),0,np.cos(angle)])
  # angular Gaussian bright environment region, deliberately correlated with visibility
  lobe=np.exp(-np.maximum(0,1-L@D)/(.20*a)**2);env=1+200*lobe
  truth=(w*env)@visible/np.sum(w*env)
  print(r,'bright side',sign,'uniform cap',so,'actual env ratio',truth,'error',abs(so-truth))

from model import *
def check():
 E=eye();n=96
 for th in [0,30,60,75,85]:
  U=qmc.Sobol(4,scramble=True,seed=311).random_base2(20);r=E.A.cap*np.sqrt(U[:,0]);phi=2*np.pi*U[:,1];P=np.c_[r*np.cos(phi),r*np.sin(phi),E.A.sag(r)];D=-lightdirs(th,U[:,2:],1);N=normal_at(E.A,P);w=np.maximum(0,-np.sum(N*D,1))*np.sqrt(1+E.A.grad(r)**2)*np.pi*E.A.cap**2/len(U)
  q,T,v=trace_after(E,P,D);ref=splat(E,q[:,:2],w*T,n);q1,T1,v1=trace_after(E,P,D,'one');one=splat(E,q1[:,:2],w*T1,n);O=splat(E,q1[:,:2],w*T*v1,n)
  # exact two-path visibility as deliberately strong one-interface oracle; no claim cheap.
  m=mask(E,n);print('one optical domain',th,'plain relative',rel(one,ref,m),'oracle valid+T one mapping',rel(O,ref,m),'extra one valid',np.count_nonzero(v1&~v),'missed true',np.count_nonzero(v&~v1),'flux true/plain/oracle', (w*T).sum(),(w*T1).sum(),(w*T*v1).sum(),flush=True)
if __name__=='__main__':check()

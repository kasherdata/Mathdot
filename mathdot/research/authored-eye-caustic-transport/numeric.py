from model import *
def numeric_inter(sag,cap,O,D):
 # parameter interval inside radial cap, independently solve projected cylinder using direct quadratic.
 a=np.sum(D[:,:2]**2,1);b=2*np.sum(O[:,:2]*D[:,:2],1);c=np.sum(O[:,:2]**2,1)-cap*cap
 disc=b*b-4*a*c;s=np.sqrt(np.maximum(0,disc));t0=np.divide(-b-s,2*a,out=np.full(len(a),-np.inf),where=a>1e-20);t1=np.divide(-b+s,2*a,out=np.full(len(a),np.inf),where=a>1e-20)
 lo=np.maximum(1e-8,t0);hi=np.minimum(40.,t1);valid=(disc>=0)&(hi>lo+1e-10)&((a>1e-20)|(c<=0))
 def fun(t):
  P=O+t[:,None]*D;return P[:,2]-sag(np.linalg.norm(P[:,:2],axis=1))
 f=fun(lo);found=np.zeros(len(a),bool);u=lo.copy();v=hi.copy();last=lo.copy()
 for i in range(1,257):
  t=lo+(hi-lo)*i/256;g=fun(t);ok=valid&~found&(f>=0)&(g<=0);u[ok]=last[ok];v[ok]=t[ok];found|=ok;f=g;last=t
 for i in range(48):
  m=(u+v)/2;g=fun(m);u=np.where(g>=0,m,u);v=np.where(g<0,m,v)
 t=(u+v)/2;P=O+np.where(found,t,0)[:,None]*D;return P,found
def numeric_normal(sag,P):
 r=np.linalg.norm(P[:,:2],1) if False else np.linalg.norm(P[:,:2],axis=1);e=1e-5;d=(sag(r+e)-sag(np.maximum(0,r-e)))/(r+e-np.maximum(0,r-e));return unit(np.c_[-d[:,None]*P[:,:2]/np.maximum(r,1e-20)[:,None],np.ones(len(r))])
def numeric_snell(D,N,n0,n1):
 ci=np.clip(-np.sum(D*N,1),-1,1);theta=np.arccos(ci);s=n0/n1*np.sin(theta);ok=(ci>0)&(s<=1);tt=np.arcsin(np.clip(s,0,1));Tan=D+ci[:,None]*N;L=np.sin(tt)[:,None]*unit(Tan)-np.cos(tt)[:,None]*N
 # independent Fresnel angles, limiting normal incidence formula.
 co=np.cos(tt);r1=np.divide(np.sin(theta-tt),np.sin(theta+tt),out=np.full(len(ci),(n0-n1)/(n0+n1)),where=abs(np.sin(theta+tt))>1e-9)**2
 r2=np.divide(np.tan(theta-tt),np.tan(theta+tt),out=np.full(len(ci),(n0-n1)/(n0+n1)),where=abs(np.tan(theta+tt))>1e-9)**2
 return unit(L),np.where(ok,np.maximum(0,1-(r1+r2)*.5),0.),ok
def numeric_trace(E,P,D):
 N=numeric_normal(E.A.sag,P);L,T,v=numeric_snell(D,N,1,E.n1);Q,ok=numeric_inter(E.B.sag,E.B.cap,P,L);N2=numeric_normal(E.B.sag,Q);D2,T2,v2=numeric_snell(L,N2,E.n1,E.n2);sag=lambda r:-E.depth+E.bow*(r/E.radius)**2
 R,v3=numeric_inter(sag,E.radius,Q,D2);ok&=v&v2&v3;return R,T*T2,ok
def check():
 for kind in ['standard','shallow','steep','extreme']:
  E=eye(kind);U=qmc.Sobol(4,scramble=True,seed=261).random_base2(12);r=E.A.cap*np.sqrt(U[:,0]);ph=2*np.pi*U[:,1];P=np.c_[r*np.cos(ph),r*np.sin(ph),E.A.sag(r)]
  for th in [0,40,70,85]:
   D=-lightdirs(th,U[:,2:],1.5);Q,T,v=trace_after(E,P,D);R,T2,v2=numeric_trace(E,P,D);ok=v&v2
   # also independent light-plane first surface; common valid and differences
   L=-D;X=unit(np.cross(np.eye(3)[np.argmin(abs(L),axis=1)],L));Y=np.cross(L,X);cap=E.A.cap+4
   O=18*L+(U[:,0,None]-.5)*(2*cap)*X+(U[:,1,None]-.5)*(2*cap)*Y
   p1,a=inter(E.A,O,D);p2,b=numeric_inter(E.A.sag,E.A.cap,O,D);ab=a&b
   print('numeric',kind,th,'after common',ok.sum(),'mismatch',np.count_nonzero(v!=v2),'xymax',np.max(np.linalg.norm(Q[ok]-R[ok],axis=1),initial=0.),'Fresnel max',np.max(abs(T[ok]-T2[ok]),initial=0.),'front common',ab.sum(),'front mismatch',np.count_nonzero(a!=b),'front max',np.max(np.linalg.norm(p1[ab]-p2[ab],axis=1),initial=0.),flush=True)
if __name__=='__main__':check()

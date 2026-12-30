from curved import *
from scipy.special import eval_legendre
def shell_ports(S,R,mu,N=100000,seed=84,cap=1500,mode='full'):
 # concentric spherical enamel shell, Lambertian core. Source injected at north pole under directional illumination.
 assert 0<S.T<R
 rng=np.random.default_rng(seed);Ri=R-S.T;p=np.zeros((N,3));p[:,2]=R;d=np.zeros_like(p);F0,cz=fres(mu,1/S.eta)
 d[:]=[np.sqrt(1-mu*mu)/S.eta,0,-cz]
 if mode=='bottom':
  p[:,2]=Ri;d=lambert(rng,N,1.);F0=0.
 w=np.full(N,1-F0);m=np.zeros(N,int);s=np.zeros(N,int);esc=np.zeros(N,bool);bottom=np.zeros(N,bool);exitmu=np.zeros(N);alive=np.arange(N);bad=0
 for event in range(cap):
  if not len(alive):break
  ix=alive;pos=p[ix];di=d[ix];b=np.sum(pos*di,axis=1);pp=np.sum(pos*pos,axis=1)
  do=b*b-(pp-R*R);ti=b*b-(pp-Ri*Ri)
  outer=-b+np.sqrt(np.maximum(0,do));inner=-b-np.sqrt(np.maximum(0,ti));inner=np.where((ti>=0)&(inner>1e-8),inner,np.inf)
  outer=np.maximum(0,outer);tt=np.minimum(outer,inner);free=rng.exponential(1/S.ss,len(ix)) if S.ss>0 else np.full(len(ix),np.inf)
  vol=free<tt;dist=np.where(vol,free,tt);p[ix]+=dist[:,None]*d[ix];w[ix]*=np.exp(-S.sa*dist)
  j=ix[vol];s[j]+=1;d[j]=scatter(d[j],rng,S.g,S.mix)
  top=ix[~vol&(outer<=inner)];low=ix[~vol&(inner<outer)]
  if len(top):
   n=unit(p[top]);p[top]=n*R;co=np.sum(d[top]*n,axis=1);bad+=int(np.sum(co<=0));F,ct=fres(np.maximum(0,co),S.eta);re=rng.random(len(top))<F
   out=top[~re];esc[out]=True;exitmu[out]=ct[~re];d[out]=S.eta*(d[out]-co[~re,None]*n[~re])+ct[~re,None]*n[~re]
   d[top[re]]=d[top[re]]-2*co[re,None]*n[re]
  if len(low):
   n=unit(p[low]);p[low]=n*Ri
   if mode=='full':m[low]+=1;d[low]=local_lambert(rng,n)
   else:bottom[low]=True
  alive=ix[~(esc[ix]|bottom[ix])]
 unresolved=w[alive].sum()/N if len(alive) else 0.
 return dict(p=p,d=d,w=w,order=m,scatter=s,escape=esc,bottom=bottom,exitmu=exitmu,unresolved=unresolved,N=N,direct=F0,bad=bad)

def mode_coeff(Q,R,which,lmax,rho=1.):
 sel=Q['escape'] if which=='top' else Q['bottom']
 c=np.clip(Q['p'][sel,2]/R,-1,1);w=Q['w'][sel]*rho**Q['order'][sel]
 return np.array([np.sum(w*eval_legendre(l,c))/Q['N'] for l in range(lmax+1)])
def run_spherical():
 S=preset(1,1);lim=16
 for R in [15.,5.,2.]:
  A=shell_ports(S,R,1.,100000,seed=51,mode='black');B=shell_ports(S,R,1.,180000,seed=81,mode='bottom')
  C=shell_ports(S,R,1.,120000,seed=151,mode='full');D=shell_ports(S,R,1.,120000,seed=351,mode='full')
  t=mode_coeff(A,R-S.T,'bottom',lim);b=mode_coeff(A,R,'top',lim);r=mode_coeff(B,R-S.T,'bottom',lim);u=mode_coeff(B,R,'top',lim)
  print('spherical ports',R,'l=0 T/B/R/U',t[0],b[0],r[0],u[0],'max|r_l|',max(abs(r)),'unfinished',A['unresolved'],B['unresolved'],C['unresolved'],flush=True)
  for rho in [.15,.75,.93]:
   E=mode_coeff(C,R,'top',lim,rho);Y=mode_coeff(D,R,'top',lim,rho);P=b+rho*t*u/(1-rho*r);sub=P-b
   # Positive Poisson cap convolution on sphere has powers q^l. Match first moment and test higher modes.
   q=np.clip(sub[1]/max(1e-20,sub[0]),-.999,.999);approx=b+sub[0]*q**np.arange(lim+1)
   for k in [4,8,16]:
    f=slice(0,k+1);rel=lambda a:np.linalg.norm((a-E)[f])/max(1e-20,np.linalg.norm(E[f]))
    print('spherical feedback',R,rho,k,'energy truth/factor',E[0],P[0],'factor/Poisson/MC L2',rel(P),rel(approx),rel(Y),'first modes truth/pred',np.round(E[:5],6),np.round(P[:5],6),flush=True)
if __name__=='__main__':run_spherical()

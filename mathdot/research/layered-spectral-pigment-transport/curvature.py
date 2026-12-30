from spectral import *
def gaussian_bounds(lo,hi,c,w):
 points=[lo,hi]+[p for p in [c,c-w,c+w,c-w*np.sqrt(3),c+w*np.sqrt(3)] if lo<=p<=hi]
 p=np.array(points);x=(p-c)/w;g=np.exp(-.5*x*x)
 return min(gauss(np.array([lo,hi]),c,w)),max(abs(x*g/w)),max(abs((x*x-1)*g/(w*w)))
def abs_bounds(lo,hi,params):
 m,b,o=params
 mmlo=(hi/550.)**(-3.3);mprime=3.3*(lo/550.)**(-3.3)/lo;msecond=3.3*4.3*(lo/550.)**(-3.3)/lo**2
 z0=np.zeros(3);z1=np.zeros(3)
 for amp,c,w in [(3.6,415,17),(.95,542,9),(1.1,577,9),(.15,490,35)]:z0+=amp*np.array(gaussian_bounds(lo,hi,c,w))
 for amp,c,w in [(3.2,430,19),(1.2,555,20),(.12,600,30)]:z1+=amp*np.array(gaussian_bounds(lo,hi,c,w))
 z0[0]+=.10;z1[0]+=.12;z=b*(o*z0+(1-o)*z1);return np.array([.10+m*mmlo,.035+z[0]]),np.array([m*mprime,z[1]]),np.array([m*msecond,z[2]])
def derivative_bound(S,M,lo,hi,p,B=4):
 # Exact real arithmetic upper bound on |d²/dlambda²| of the finite positive MIS spectral sum.
 L=M['L'];K=M['K'];power=np.array(S.power);ss0=scatter_coeff(S,hi);ss1=scatter_coeff(S,lo)
 opt=np.divide(K,L,out=np.zeros_like(L),where=L>1e-30);opt=np.clip(opt,ss0,ss1)
 al,ap,app=abs_bounds(lo,hi,p)
 logmax=np.sum(K*np.log(opt)-L*opt-L*al,axis=1)-M['denom']
 vmax=(1-M['F0'])/M['N']*np.exp(logmax)
 d1=(np.maximum(abs(K-L*ss0),abs(K-L*ss1))*power/lo+L*ap).sum(1)
 d2=(np.maximum(abs(K-(power+1)*L*ss0),abs(K-(power+1)*L*ss1))*power/lo**2+L*app).sum(1)
 ub=vmax*(d1*d1+d2);ids=np.minimum(B-1,np.floor(-M['d'][:,2]*B).astype(int));return np.bincount(ids,ub,minlength=B)
def run_bound():
 S=Skin();M=make_mis(S,.7,18000);B=4;params=[(.3,.5,.8),(2.,1.3,.6),(6.,2.2,.25)];out={}
 for step in [20,10,5]:
  stats=np.zeros(4,int);errors=[]
  for p in params:
   for lo in np.arange(400.,700.,step):
    hi=lo+step;R0=estimate(S,M,lo,p,B)[0];R1=estimate(S,M,hi,p,B)[0];v=derivative_bound(S,M,lo,hi,p,B)
    for t in [.25,.5,.75]:
     l=lo+t*step;E=estimate(S,M,l,p,B)[0];P=(1-t)*R0+t*R1;bound=v/2*(l-lo)*(hi-l)
     accept=bound<=.02/1.02*P
     stats+=np.array([np.sum(abs(P-E)>bound+1e-12),accept.sum(),np.sum(accept&(abs(P-E)>.02*E)),B])
     errors.append([np.max(abs(P-E)/E),np.max(bound/E),np.mean(bound/E)])
  print('spectral curvature',step,'violations, admitted, false, total',stats,'mean/max of error/bound summaries',np.mean(errors,0),np.max(errors,0),flush=True)
if __name__=='__main__':run_bound()

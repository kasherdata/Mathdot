import numpy as np,json,time
import study
from study import *
from oct import diag_camera
K=2**-40
def term(h,L,U,A,B):
 p=h[:,None,:];M=abs(p)*np.maximum(abs(L),abs(U))+F*np.maximum(abs(A),abs(B))+1.;E=K*M
 return np.minimum(p*L,p*U)-F*B-E,np.maximum(p*L,p*U)-F*A+E
def support(box,lo,hi):
 valid=np.isfinite(lo).all((1,2,3))&np.isfinite(hi).all((1,2,3))&(np.max(abs(lo),axis=(1,2,3))<2**20)&(np.max(abs(hi),axis=(1,2,3))<2**20)&(lo<=hi).all((1,2,3))
 for upper in (False,True):
  h=box[:,int(upper),:]-[W/2,H/2]
  valid &= (np.abs(h)<2**30).all(1)
  A,B=term(h,lo[:,:,0,2,None],hi[:,:,0,2,None],lo[:,:,0,:2],hi[:,:,0,:2]);C,D=term(h,lo[:,:,1,2,None],hi[:,:,1,2,None],lo[:,:,1,:2],hi[:,:,1,:2]);E,G=term(h,lo[:,:,2,2,None],hi[:,:,2,2,None],lo[:,:,2,:2],hi[:,:,2,:2])
  r=A if upper else -B;rhs=(1+K)*(absmax(C,D)**2+absmax(E,G)**2)+K
  valid &= ((r>=0)&(r*r>=rhs)).all((1,2))
 return valid
def run():
 slow=study.support_check
 for fr,t in enumerate(np.linspace(0,1,25)):
  P=scene(t);B,T=camera(t);mid,lo,hi=transform(P,B,T);dm,dl,dh=diag_camera(mid,lo,hi)
  for label,m,a,b in [('axis',mid,lo,hi),('diagonal',dm,dl,dh)]:
   study.support_check=slow;S,st,sg,_=calc_bounds(m,a,b);study.support_check=support;X,xt,xg,_=calc_bounds(m,a,b)
   for k in ['conic','parallelogram','axis_interval','sphere']:
    neq=int(np.count_nonzero(np.any(S[k]!=X[k],axis=(1,2))))
    assert not neq
    print(json.dumps(dict(frame=fr,coord=label,method=k,boxes=len(m),different=neq,slow_seconds=st[k],fast_seconds=xt[k],slow_guard=sg[k],fast_guard=xg[k])))
if __name__=='__main__':run()

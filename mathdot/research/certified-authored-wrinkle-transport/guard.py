import numpy as np,json
from scipy.ndimage import map_coordinates
from study import *
def maxabs(a):return float(np.max(abs(a)))
def dmax(C):return maxabs(np.diff(C,axis=0))*(len(C)-1),maxabs(np.roll(C,-1,axis=1)-C)*C.shape[1]/(2*PI)
def oracle(C,s,v):
 # independent scipy backend evaluates supplied spline coefficients, no prefilter.
 D=np.pad(C,((3,3),(3,3)),mode='wrap');D[:3]=D[3];D[-3:]=D[-4]
 return map_coordinates(D,np.array([s*(len(C)-1)+3,(v%(2*PI))*C.shape[1]/(2*PI)+3]),order=3,prefilter=False,mode='nearest')
def deriv_basis(f):return np.stack((-.5*(1-f)**2,1.5*f*f-2*f,-1.5*f*f+f+.5,.5*f*f),-1)
def evaluate(C,s,v,t,k):
 u,us,uv,A=chart(s,v,t,k);x=u*(len(C)-1);y=v*C.shape[1]/(2*PI);i=np.floor(x).astype(int);j=np.floor(y).astype(int);B=basis(x-i);D=basis(y-j);E=deriv_basis(x-i)*(len(C)-1);G=deriv_basis(y-j)*C.shape[1]/(2*PI)
 F=np.zeros_like(s);FU=F.copy();FV=F.copy()
 for m in range(4):
  for n in range(4):
   z=C[np.clip(i+m-1,0,len(C)-1),(j+n-1)%C.shape[1]]
   F+=B[...,m]*D[...,n]*z;FU+=E[...,m]*D[...,n]*z;FV+=B[...,m]*G[...,n]*z
 As=(.25+.75*t)*PI*np.sin(2*PI*s)*(.65+.35*np.cos(v-.45)**2)
 Av=-(.25+.75*t)*np.sin(PI*s)**2*.35*np.sin(2*(v-.45))
 return A*F,As*F+A*FU*us,Av*F+A*(FU*uv+FV)
def analytic(C,s,v,t,k):
 b,tw,_=params(t,k);c,M=frame(s,b,tw);z,zs,zv=evaluate(C,s,v,t,k)
 X=M[...,0]*np.cos(v)[...,None]+M[...,1]*np.sin(v)[...,None];Y=-M[...,0]*np.sin(v)[...,None]+M[...,1]*np.cos(v)[...,None];T=M[...,2]
 # X_s tangent term from bend and in-plane spin.
 Xs=-b*np.cos(v+tw*s)[...,None]*T+tw*Y
 P=c+(R+z)[...,None]*X;Ps=L*T+zs[...,None]*X+(R+z)[...,None]*Xs;Pv=zv[...,None]*X+(R+z)[...,None]*Y
 return P,unit(np.cross(Pv,Ps)),Ps,Pv
def guard(C,Q):
 M=maxabs(C);M2=max(maxabs(Q),M);eu,ev=dmax(Q-C);e0=maxabs(Q-C);du,dv=dmax(C)
 umax=1+.19*PI;uv=.28*.19
 # amplitude derivatives at most pi and .35.
 hs=PI*M+du*umax;hv=.35*M+du*uv+dv
 es=PI*e0+eu*umax+(2+.9)*e0;evv=.35*e0+eu*uv+ev+e0
 # triangle inequality: source tangent/cross norms, curved tube continuous map.
 Ls=L+hs+(R+M)*(2+.9);Lv=hv+R+M
 lower=(R-M2)*(L-2*(R+M2))
 E=Ls*evv+Lv*es+es*evv
 return dict(pos_bound=e0,normal_bound_deg=float(np.degrees(np.arcsin(E/lower))) if E<lower else None,deriv_s_bound=es,deriv_v_bound=evv,lower_cross=lower,body_clearance=R-M2-BODY,arc_margin=L-2*(R+M2),warp_margin=1-.19*PI)
if __name__=='__main__':
 rng=np.random.default_rng(122);s=rng.uniform(0,1,32768);v=rng.uniform(0,2*PI,32768)
 for k in ('bend','cross','twist','static'):
  C=coeff(k);Q=C.astype(np.float16).astype(float);g=guard(C,Q);nmax=0;pmax=0;crossmin=1e10;ref_parity=0;deriv_parity=0
  for t in np.linspace(0,1,9):
   u,_,_,A=chart(s,v,t,k);ref_parity=max(ref_parity,maxabs(A*oracle(C,u,v)-reference(C,s,v,t,k)))
   P,N,Ps,Pv=analytic(C,s,v,t,k);P2,N2,Ps2,Pv2=analytic(Q,s,v,t,k)
   P3,N3=sample(s,v,t,k,lambda x,y,t:reference(C,x,y,t,k))
   deriv_parity=max(deriv_parity,maxabs(N-N3));e=maxabs(np.linalg.norm(P-P2,axis=-1));a=maxabs(np.degrees(np.arccos(np.clip(np.sum(N*N2,axis=-1),-1,1))))
   pmax=max(pmax,e);nmax=max(nmax,a);crossmin=min(crossmin,float(np.linalg.norm(np.cross(Ps,Pv),axis=-1).min()))
   assert e<=g['pos_bound']+1e-12 and a<=g['normal_bound_deg']+1e-8
   assert maxabs(np.linalg.norm(Ps-Ps2,axis=-1))<=g['deriv_s_bound']+1e-12
   assert maxabs(np.linalg.norm(Pv-Pv2,axis=-1))<=g['deriv_v_bound']+1e-12
  print(json.dumps(dict(k=k,queries=9*len(s),**g,pos_observed=pmax,normal_observed=nmax,cross_observed=crossmin,independent_scipy_error=ref_parity,analytic_vs_fd_normal_vector=deriv_parity)))
 # Explicit controls: collapsed chart, contact with underlying cylinder, birth/addition, wrap angle, arbitrary self collision not eligible.
 for label,a,b,m,extra in [('accepted',.19,2,.007,False),('chart_fold',.34,2,.005,False),('body_contact',.19,2,.012,False),('arc_overlap',.19,6.4,.005,False),('new_wrinkles',.19,2,.005,True)]:
  eligible=1-abs(a)*PI>0 and R-m>BODY and L-abs(b)*(R+m)>0 and abs(b)<2*PI and not extra
  print(json.dumps(dict(control=label,eligible=eligible)))
